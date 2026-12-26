"""Tests for the compute and report CLI commands."""

import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

from turbulence import storage
from turbulence.cli_compute import _build_composite_df, compute, report

N_DAYS = 420
DATES = pd.date_range('2020-01-01', periods=N_DAYS, freq='B')


def _save_prices(ticker, close, dates=DATES):
    storage.save_prices(ticker, pd.DataFrame({
        'ticker': ticker,
        'date': dates,
        'open': close * 0.999,
        'high': close * 1.01,
        'low': close * 0.99,
        'close': close,
        'volume': 1000,
    }))


@pytest.fixture
def price_store(tmp_path, monkeypatch):
    """Temporary data directory with synthetic prices for all tickers."""
    monkeypatch.setenv('TURBULENCE_DATA_DIR', str(tmp_path))
    # Real GARCH fits are slow; a rolling std has the same warm-up
    monkeypatch.setattr(
        'turbulence.tier2.rolling_garch_volatility',
        lambda returns, window, min_periods: returns.rolling(window, min_periods=min_periods).std(),
    )
    rng = np.random.default_rng(42)
    for ticker in ['SPY', 'TLT', 'GLD', 'UUP', 'HYG']:
        _save_prices(ticker, 100 * np.exp(np.cumsum(rng.normal(0, 0.01, N_DAYS))))
    vix = np.clip(18 + np.cumsum(rng.normal(0, 0.8, N_DAYS)), 10, 60)
    _save_prices('^VIX', vix)
    _save_prices('^VIX3M', vix * 0.6 + 8)
    return tmp_path


def _run(*args):
    return CliRunner().invoke(compute, list(args))


class TestCompute:
    def test_stores_labelled_scores(self, price_store):
        result = _run()
        assert result.exit_code == 0, result.output
        scores = storage.load_composite_scores()
        assert len(scores) > 0
        # Every scored day has a label, including the first ones
        assert scores['regime_label'].isin(['low', 'normal', 'elevated', 'extreme']).all()
        assert f'Stored {len(scores)} composite score records' in result.output
        assert f'Stored {N_DAYS} VIX regime records' in result.output

    def test_start_date_matches_full_compute(self, price_store):
        assert _run().exit_code == 0
        full_scores = storage.load_composite_scores()
        full_regimes = storage.load_regime_classifications()
        for name in ['composite_scores', 'regime_classifications']:
            (price_store / f'{name}.parquet').unlink()

        start = DATES[-30]
        result = _run('--start-date', str(start.date()))
        assert result.exit_code == 0, result.output
        for full, partial in [
            (full_scores, storage.load_composite_scores()),
            (full_regimes, storage.load_regime_classifications()),
        ]:
            assert len(partial) == 30
            expected = full[full['date'] >= start].reset_index(drop=True)
            pd.testing.assert_frame_equal(partial, expected)

    def test_start_date_after_last_price(self, price_store):
        result = _run('--start-date', '2024-01-01')
        assert result.exit_code == 1
        assert 'No SPY data found in the requested date range' in result.stderr

    def test_missing_vix_day_only_affects_itself(self, price_store):
        _run()
        full = storage.load_composite_scores()
        (price_store / 'composite_scores.parquet').unlink()

        path = price_store / 'prices' / 'VIX.parquet'
        vix = pd.read_parquet(path)
        vix.drop(index=380).to_parquet(path, index=False)
        assert _run().exit_code == 0
        scores = storage.load_composite_scores()
        assert set(full['date']) - set(scores['date']) == {DATES[380]}

    def test_does_not_run_unused_clustering(self, price_store, monkeypatch):
        def fail(*args, **kwargs):
            raise AssertionError('unused Tier 3 indicators computed')

        monkeypatch.setattr('turbulence.tier3.calculate_tier3_indicators', fail)
        result = _run()
        assert result.exit_code == 0, result.output

    @pytest.mark.parametrize('removed, message, regimes_stored', [
        (['VIX3M'], '^VIX3M prices', True),
        (['VIX'], '^VIX prices', False),
        (['TLT', 'GLD', 'UUP'], 'turbulence index', True),
    ])
    def test_missing_input_fails(self, price_store, removed, message, regimes_stored):
        for name in removed:
            (price_store / 'prices' / f'{name}.parquet').unlink()
        result = _run()
        assert result.exit_code == 1
        assert message in result.stderr
        assert 'Computation complete' not in result.output
        assert storage.load_composite_scores().empty
        assert len(storage.load_regime_classifications()) == (N_DAYS if regimes_stored else 0)

    def test_too_little_history_fails(self, price_store):
        result = _run('--end-date', str(DATES[300].date()))
        assert result.exit_code == 1
        assert 'enough history' in result.stderr
        assert len(storage.load_regime_classifications()) == 301

    @pytest.mark.parametrize('tier', ['tier2', 'tier3'])
    def test_single_tier_says_nothing_stored(self, price_store, tier):
        result = _run('--indicators', tier)
        assert result.exit_code == 0, result.output
        assert 'Nothing was stored' in result.output
        assert not list(price_store.glob('*.parquet'))


def test_build_composite_df_keeps_null_labels():
    result = _build_composite_df(pd.DataFrame({
        'date': DATES[:2],
        'composite_score': [0.1, 0.2],
        'regime': pd.Series([None, 'low'], dtype=object),
    }))
    assert pd.isna(result['regime_label'].iloc[0])
    assert result['regime_label'].iloc[1] == 'low'


@pytest.mark.parametrize('args, expected', [
    ([], True),
    (['--include-charts'], True),
    (['--no-include-charts'], False),
])
def test_report_include_charts_option(monkeypatch, args, expected):
    received = {}

    def fake_report(**kwargs):
        received.update(kwargs)
        return kwargs['output_path']

    monkeypatch.setattr('turbulence.report.generate_report', fake_report)
    result = CliRunner().invoke(report, ['--output', 'unused.html', *args])
    assert result.exit_code == 0, result.output
    assert received['include_charts'] is expected
