"""Web page that shows the latest turbulence score and documents the model.

Read-only: it renders whatever `fetch-data` and `compute` last wrote to the
data directory. The page has no external assets and makes no follow-up requests,
so it works unchanged at any URL prefix behind a reverse proxy.
"""

import math
import secrets

import numpy as np
import pandas as pd
from flask import Flask, render_template

from turbulence import storage
from turbulence.composite import (
    DEFAULT_WEIGHTS, REGIME_THRESHOLDS, classify_regime_simple,
)

MARKET_TZ = 'America/New_York'

# Weekends and a market holiday can leave a gap of two business days.
STALE_AFTER_BUSINESS_DAYS = 3

SPARK_DAYS = 63
REGIME_CHANGES_SHOWN = 6


def to_points(score: float) -> float:
    """Convert a 0-1 score to points out of 100, with one decimal.

    Rounds down so the number shown never lands in a higher level than the
    score itself (0.4996 is "normal", so it must not be displayed as 50.0).
    The inner round() removes float noise such as 0.29 * 100 = 28.999999999999996.
    """
    return math.floor(round(score * 1000, 6)) / 10


# Regimes, lowest first. The score is an average, so the text describes stress
# overall: a single component can be high while the score is normal.
LEVELS = [
    {
        'regime': 'low',
        'name': 'Low',
        'start': 0,
        'summary': 'Fewer signs of stress than usual for the past year.',
    },
    {
        'regime': 'normal',
        'name': 'Normal',
        'start': round(REGIME_THRESHOLDS['low_to_normal'] * 100),
        'summary': 'Signs of stress are around their usual level for the past year.',
    },
    {
        'regime': 'elevated',
        'name': 'Elevated',
        'start': round(REGIME_THRESHOLDS['normal_to_elevated'] * 100),
        'summary': 'More signs of stress than usual for the past year.',
    },
    {
        'regime': 'extreme',
        'name': 'Extreme',
        'start': round(REGIME_THRESHOLDS['elevated_to_extreme'] * 100),
        'summary': 'Signs of stress are far above their usual level for the past year.',
    },
]
for _level, _next in zip(LEVELS, LEVELS[1:] + [None]):
    _level['end'] = _next['start'] if _next else 100

# Column in the stored scores -> how the page shows it. Heaviest weight first.
COMPONENTS = [
    {'column': 'vix_component', 'key': 'vix_percentile',
     'name': 'VIX level', 'short': 'VIX rank', 'scale': '1Y rank'},
    {'column': 'turbulence_component', 'key': 'turbulence_percentile',
     'name': 'Cross-asset turbulence', 'short': 'Turb', 'scale': '1Y rank'},
    {'column': 'realized_vol_component', 'key': 'realized_vol_percentile',
     'name': 'SPY realized vol', 'short': 'RVol', 'scale': '1Y rank'},
    {'column': 'vix_term_component', 'key': 'vix_term_structure',
     'name': 'VIX term structure', 'short': 'Term', 'scale': 'Linear'},
    {'column': 'garch_component', 'key': 'garch_vol_percentile',
     'name': 'SPY GARCH vol', 'short': 'GARCH', 'scale': '1Y rank'},
]
for _component in COMPONENTS:
    _component['weight'] = round(DEFAULT_WEIGHTS[_component['key']] * 100)

# Prices the model reads, and the components each one feeds.
INPUTS = [
    {'ticker': 'SPY', 'name': 'S&P 500', 'feeds': 'Turb, RVol, GARCH'},
    {'ticker': 'TLT', 'name': '20Y+ Treasuries', 'feeds': 'Turb'},
    {'ticker': 'GLD', 'name': 'Gold', 'feeds': 'Turb'},
    {'ticker': 'UUP', 'name': 'US dollar', 'feeds': 'Turb'},
    {'ticker': 'HYG', 'name': 'HY credit', 'feeds': 'Turb'},
    {'ticker': '^VIX', 'name': '30D implied vol', 'feeds': 'VIX rank, Term'},
    {'ticker': '^VIX3M', 'name': '3M implied vol', 'feeds': 'Term'},
]


def level_for(points: float) -> dict:
    """Return the level that a 0-100 score falls in."""
    return next(lv for lv in reversed(LEVELS) if points >= lv['start'])


def _sparkline(values: pd.Series) -> str:
    """SVG polyline points for 0-1 values, in a 100 x 20 box."""
    step = 100 / max(1, len(values) - 1)
    return ' '.join(
        f'{i * step:.1f},{19 - value * 18:.1f}' for i, value in enumerate(values)
    )


def _build_components(scores: pd.DataFrame) -> list:
    """Split the latest score into what each component adds to it."""
    if not {c['column'] for c in COMPONENTS} <= set(scores.columns):
        return []

    rows = []
    for component in COMPONENTS:
        values = scores[component['column']]
        contribution = values * component['weight']
        rows.append({
            **component,
            'value': values.iloc[-1] * 100,
            'contribution': contribution.iloc[-1],
            # Adding 0.0 turns a rounded -0.0 into 0.0
            'change': round(contribution.diff().iloc[-1], 1) + 0.0
            if len(values) > 1 else None,
            'spark': _sparkline(values.iloc[-SPARK_DAYS:]),
        })
    return rows


def _build_inputs(prices: dict, day: pd.Timestamp) -> list:
    """Last price and percentage changes of each model input, as of a day."""
    rows = []
    for item in INPUTS:
        df = prices.get(item['ticker'])
        if df is None or df.empty:
            continue
        close = df.set_index('date')['close'].loc[:day].dropna()
        if close.empty:
            continue
        rows.append({
            **item,
            'ticker': item['ticker'].lstrip('^'),
            'last': close.iloc[-1],
            'changes': [
                (close.iloc[-1] / close.iloc[-1 - days] - 1) * 100
                if len(close) > days else None
                for days in (1, 5, 21)
            ],
        })
    return rows


def _build_regimes(points: pd.Series, confirmed: pd.Series) -> dict:
    """Time spent in each confirmed regime, and its latest changes.

    Both series cover the past year and share an index.
    """
    changed = confirmed != confirmed.shift()
    changed.iloc[0] = False
    changes = [
        {'date': f'{day:%Y-%m-%d}', 'from': before, 'to': after, 'points': score}
        for day, before, after, score in zip(
            points.index[changed], confirmed.shift()[changed],
            confirmed[changed], points[changed],
        )
    ]
    return {
        'time': [
            {
                'level': level,
                'days': int((confirmed == level['regime']).sum()),
                'share': (confirmed == level['regime']).mean() * 100,
                'mean': points[confirmed == level['regime']].mean(),
            }
            for level in LEVELS
        ],
        'changes': changes[::-1][:REGIME_CHANGES_SHOWN],
        'change_count': len(changes),
    }


def build_reading(
    scores: pd.DataFrame, today: pd.Timestamp, prices: dict = None
) -> dict:
    """Turn stored composite scores into everything the page displays.

    Parameters
    ----------
    scores : pd.DataFrame
        Non-empty output of storage.load_composite_scores().
    today : pd.Timestamp
        Current calendar date in the market's time zone (naive, midnight).
    prices : dict, optional
        Ticker -> output of storage.load_prices(), for the inputs table.
    """
    prices = prices or {}
    scores = scores.sort_values('date').set_index('date')
    points = scores['composite_score'].map(to_points)
    raw = classify_regime_simple(scores['composite_score'])
    # The stored regime lags the score on purpose (persistence filter).
    known = scores['regime_label'].isin([lv['regime'] for lv in LEVELS])
    confirmed = scores['regime_label'].where(known, raw)

    latest_day = points.index[-1]
    latest = float(points.iloc[-1])
    in_past_year = points.index > latest_day - pd.DateOffset(years=1)
    past_year = points[in_past_year]

    changes = [
        {'label': label, 'points': round(latest - float(points.iloc[-1 - days]), 1)}
        for label, days in (('1D', 1), ('5D', 5), ('21D', 21)) if len(points) > days
    ]

    components = _build_components(scores)
    vix = prices.get('^VIX')
    if vix is not None and not vix.empty:
        vix = vix.set_index('date')['close'].reindex(past_year.index)
    else:
        vix = pd.Series(np.nan, index=past_year.index)

    history = pd.DataFrame({
        'points': past_year,
        'raw': raw[in_past_year],
        'confirmed': confirmed[in_past_year],
        'vix': vix,
    })
    component_values = [
        [int(value * 100) for value in scores.loc[in_past_year, c['column']]]
        for c in components
    ]

    business_days_old = np.busday_count(latest_day.date(), today.date())

    return {
        'points': latest,
        'level': level_for(latest),
        'confirmed_level': next(
            lv for lv in LEVELS if lv['regime'] == confirmed.iloc[-1]
        ),
        'date': f'{latest_day:%a} {latest_day.day} {latest_day:%b %Y}',
        'is_stale': bool(business_days_old >= STALE_AFTER_BUSINESS_DAYS),
        'changes': changes,
        'year': {
            'high': past_year.max(),
            'high_date': f'{past_year.idxmax():%Y-%m-%d}',
            'low': past_year.min(),
            'low_date': f'{past_year.idxmin():%Y-%m-%d}',
            'mean': past_year.mean(),
            'days': len(past_year),
        },
        'components': components,
        'inputs': _build_inputs(prices, latest_day),
        'regimes': _build_regimes(past_year, confirmed[in_past_year]),
        'history': [
            {
                'date': f'{row.Index:%Y-%m-%d}',
                'points': row.points,
                'raw': row.raw,
                'confirmed': row.confirmed,
                'vix': None if pd.isna(row.vix) else round(row.vix, 2),
                'components': [values[i] for values in component_values],
            }
            for i, row in enumerate(history.itertuples())
        ],
    }


def create_app() -> Flask:
    """Create the Flask application."""
    app = Flask(__name__)

    @app.get('/')
    def index():
        scores = storage.load_composite_scores()
        today = pd.Timestamp.now(tz=MARKET_TZ).tz_localize(None).normalize()
        reading = None
        if not scores.empty:
            prices = {i['ticker']: storage.load_prices(i['ticker']) for i in INPUTS}
            reading = build_reading(scores, today, prices)

        nonce = secrets.token_urlsafe(16)
        body = render_template(
            'index.html', reading=reading, levels=LEVELS,
            components=COMPONENTS, nonce=nonce
        )
        headers = {
            'Cache-Control': 'no-cache',
            'Content-Security-Policy': (
                "default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
                f"script-src 'nonce-{nonce}'; base-uri 'none'; form-action 'none'"
            ),
            'Referrer-Policy': 'no-referrer',
            'X-Content-Type-Options': 'nosniff',
        }
        return body, 200 if reading else 503, headers

    @app.get('/healthz')
    def healthz():
        return 'ok\n', 200, {'Content-Type': 'text/plain; charset=utf-8'}

    return app


def serve(host: str, port: int) -> None:
    """Serve the page until interrupted."""
    from waitress import serve as waitress_serve

    waitress_serve(create_app(), host=host, port=port, ident=None)
