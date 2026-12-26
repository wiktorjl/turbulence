"""Web page that shows the latest turbulence score in plain language.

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
from turbulence.composite import REGIME_THRESHOLDS

MARKET_TZ = 'America/New_York'

# Weekends and a market holiday can leave a gap of two business days.
STALE_AFTER_BUSINESS_DAYS = 3


def to_points(score: float) -> int:
    """Convert a 0-1 score to whole points out of 100.

    Rounds down so the number shown never lands in a higher level than the
    score itself (0.4996 is "normal", so it must not be displayed as 50).
    The inner round() removes float noise such as 0.29 * 100 = 28.999999999999996.
    """
    return math.floor(round(score * 100, 6))


# Plain-language wording for each regime, lowest first. The score is an average, so
# the text describes stress overall: a single part of it, such as how much prices
# are swinging, can be high while the score is normal.
LEVELS = [
    {
        'regime': 'low',
        'name': 'Calm',
        'start': 0,
        'headline': 'Markets are calm',
        'summary': 'Overall, there are fewer signs of stress than usual.',
    },
    {
        'regime': 'normal',
        'name': 'Normal',
        'start': to_points(REGIME_THRESHOLDS['low_to_normal']),
        'headline': 'Markets look normal',
        'summary': 'Overall, signs of stress are around their usual level.',
    },
    {
        'regime': 'elevated',
        'name': 'Elevated',
        'start': to_points(REGIME_THRESHOLDS['normal_to_elevated']),
        'headline': 'Markets are unsettled',
        'summary': 'Overall, there are more signs of stress than usual.',
    },
    {
        'regime': 'extreme',
        'name': 'Extreme',
        'start': to_points(REGIME_THRESHOLDS['elevated_to_extreme']),
        'headline': 'Markets are under heavy stress',
        'summary': 'Overall, signs of stress are far above their usual level.',
    },
]
for _level, _next in zip(LEVELS, LEVELS[1:] + [None]):
    _level['end'] = _next['start'] if _next else 100


def level_for(points: int) -> dict:
    """Return the level that a 0-100 score falls in."""
    return next(lv for lv in reversed(LEVELS) if points >= lv['start'])


def _long_date(day: pd.Timestamp) -> str:
    return f'{day:%A, %B} {day.day}'


def build_reading(scores: pd.DataFrame, today: pd.Timestamp) -> dict:
    """Turn stored composite scores into everything the page displays.

    Parameters
    ----------
    scores : pd.DataFrame
        Non-empty output of storage.load_composite_scores().
    today : pd.Timestamp
        Current calendar date in the market's time zone (naive, midnight).
    """
    scores = scores.sort_values('date')
    points = scores.set_index('date')['composite_score'].map(to_points)

    latest_day = points.index[-1]
    latest = int(points.iloc[-1])
    level = level_for(latest)
    past_year = points[points.index > latest_day - pd.DateOffset(years=1)]

    comparisons = []
    if len(points) > 1:
        comparisons = [
            ('Trading day before', int(points.iloc[-2])),
            ('One week earlier', points.asof(latest_day - pd.Timedelta(days=7))),
            ('Past-year average', past_year.mean()),
        ]

    # The stored regime lags the score on purpose (persistence filter).
    confirmed = next(
        (lv for lv in LEVELS if lv['regime'] == scores['regime_label'].iloc[-1]),
        level,
    )

    business_days_old = np.busday_count(latest_day.date(), today.date())

    return {
        'points': latest,
        'level': level,
        'confirmed_level': confirmed,
        'date': _long_date(latest_day),
        'is_today': latest_day.date() == today.date(),
        'is_stale': bool(business_days_old >= STALE_AFTER_BUSINESS_DAYS),
        'comparisons': [
            {'label': label, 'points': round(value)}
            for label, value in comparisons if not pd.isna(value)
        ],
        'history': [
            {'date': f'{day:%Y-%m-%d}', 'points': int(value)}
            for day, value in past_year.items()
        ],
    }


def create_app() -> Flask:
    """Create the Flask application."""
    app = Flask(__name__)

    @app.get('/')
    def index():
        scores = storage.load_composite_scores()
        today = pd.Timestamp.now(tz=MARKET_TZ).tz_localize(None).normalize()
        reading = build_reading(scores, today) if not scores.empty else None

        nonce = secrets.token_urlsafe(16)
        body = render_template(
            'index.html', reading=reading, levels=LEVELS, nonce=nonce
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
