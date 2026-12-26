"""Tests for the walk-forward backtest module."""

import numpy as np
import pandas as pd
import pytest

from turbulence import backtest
from turbulence.backtest import run_walk_forward, summarize_backtest
from turbulence.tier3 import RegimeClustering


@pytest.fixture
def backtest_data():
    """Create synthetic data suitable for backtesting."""
    np.random.seed(42)
    dates = pd.date_range('2018-01-01', periods=1200, freq='B')
    n = len(dates)

    close = 300 + np.cumsum(np.random.randn(n) * 2)
    high = close + np.abs(np.random.randn(n)) * 3
    low = close - np.abs(np.random.randn(n)) * 3
    open_ = close + np.random.randn(n) * 1.5

    vix = 18 + np.cumsum(np.random.randn(n) * 0.3)
    vix = np.clip(vix, 10, 60)
    vix3m = 19 + np.cumsum(np.random.randn(n) * 0.2)
    vix3m = np.clip(vix3m, 11, 55)

    price_data = pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': np.random.randint(50_000_000, 200_000_000, n),
        'vix': vix,
        'vix3m': vix3m,
    }, index=dates)

    # Multi-asset returns
    assets = {}
    for name in ['SPY', 'TLT', 'GLD', 'UUP', 'HYG']:
        p = 100 + np.cumsum(np.random.randn(n) * 1)
        assets[name] = pd.Series(p, index=dates).pct_change()
    returns_data = pd.DataFrame(assets).dropna()

    return price_data, returns_data


class TestRunWalkForward:
    def test_insufficient_data_raises(self, backtest_data):
        price_data, returns_data = backtest_data
        with pytest.raises(ValueError, match="Insufficient data"):
            run_walk_forward(
                price_data.iloc[:100],
                returns_data.iloc[:100],
                start_date=pd.Timestamp('2018-01-01'),
                end_date=pd.Timestamp('2018-06-01'),
                train_window=756,
                test_window=126,
            )

    def test_returns_dataframe(self, backtest_data):
        price_data, returns_data = backtest_data
        results = run_walk_forward(
            price_data,
            returns_data,
            start_date=pd.Timestamp('2018-01-01'),
            end_date=price_data.index[499 + 2 * 63],  # two iterations, GARCH fits are slow
            train_window=500,
            test_window=63,
            step_size=63,
        )
        assert list(results['iteration']) == [1, 2]
        assert results['mean_composite_score'].notna().all()
        assert 'num_regime_transitions' in results.columns

    def test_returns_window_matches_price_dates(self, backtest_data, monkeypatch):
        """Prices and returns must cover the same dates when returns has fewer rows."""
        price_data, returns_data = backtest_data
        returns_data = returns_data.drop(returns_data.index[50:90])
        windows = []
        monkeypatch.setattr(
            backtest, '_run_pipeline_on_window',
            lambda prices, returns: windows.append((prices, returns)),
        )
        run_walk_forward(
            price_data, returns_data,
            start_date=price_data.index[0], end_date=price_data.index[-1],
            train_window=500, test_window=63, step_size=63,
        )
        assert len(windows) > 1
        for prices, returns in windows:
            expected = returns_data.index.intersection(prices.index)
            assert returns.index.equals(expected)

    def test_pipeline_skips_unused_clustering(self, backtest_data, monkeypatch):
        price_data, returns_data = backtest_data
        fits = []
        monkeypatch.setattr(RegimeClustering, 'fit', lambda self, r: fits.append(1))
        monkeypatch.setattr(RegimeClustering, '_create_features', lambda self, r: fits.append(1))
        monkeypatch.setattr(
            backtest, 'rolling_garch_volatility',
            lambda returns, window, min_periods: returns.rolling(window, min_periods=min_periods).std(),
        )
        result = backtest._run_pipeline_on_window(price_data.iloc[:450], returns_data.iloc[:449])
        assert result['composite_score'].notna().any()
        assert fits == []


class TestSummarizeBacktest:
    def test_empty_results(self):
        result = summarize_backtest(pd.DataFrame())
        assert "No backtest results" in result

    def test_with_data(self):
        df = pd.DataFrame({
            'iteration': [1, 2],
            'train_start': ['2020-01-01', '2020-04-01'],
            'train_end': ['2022-01-01', '2022-04-01'],
            'test_start': ['2022-01-02', '2022-04-02'],
            'test_end': ['2022-07-01', '2022-10-01'],
            'test_days': [126, 126],
            'mean_composite_score': [0.35, 0.45],
            'std_composite_score': [0.10, 0.12],
            'regime_low_pct': [0.3, 0.2],
            'regime_normal_pct': [0.5, 0.4],
            'regime_elevated_pct': [0.15, 0.3],
            'regime_extreme_pct': [0.05, 0.1],
            'num_regime_transitions': [3, 5],
        })
        result = summarize_backtest(df)
        assert "Walk-Forward Backtest Summary" in result
        assert "Total iterations: 2" in result
