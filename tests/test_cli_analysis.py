"""Tests for the status and backtest CLI commands."""

import json

import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

from turbulence import storage
from turbulence.cli_analysis import MIN_BACKTEST_WINDOW, backtest, status


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv('TURBULENCE_DATA_DIR', str(tmp_path))


def _save_composite(score=0.4, label='normal'):
    storage.save_composite_scores(pd.DataFrame({
        'date': pd.to_datetime(['2024-01-02', '2024-01-03']),
        'composite_score': [0.3, score],
        'regime_label': ['normal', label],
        'vix_component': [0.1, np.nan],
    }))


def _save_regime():
    storage.save_regime_classifications(pd.DataFrame({
        'date': pd.to_datetime(['2024-01-03']),
        'vix_level': [15.0],
        'vix_regime': ['normal'],
    }))


def _status_json(*args):
    def reject_constant(name):
        raise AssertionError(f'{name} is not valid JSON')

    result = CliRunner().invoke(status, ['--format', 'json', *args])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout, parse_constant=reject_constant)


class TestStatusJson:
    @pytest.mark.parametrize('args', [[], ['--detailed'], ['--date', '2024-01-03']])
    def test_stdout_is_one_json_document(self, args):
        _save_composite()
        parsed = _status_json(*args)
        assert parsed['composite_score'] == 0.4
        assert parsed['regime'] == 'normal'
        assert parsed['components']['vix'] is None

    @pytest.mark.parametrize('label', [None, np.nan])
    def test_null_label(self, label):
        _save_composite(score=np.nan, label=label)
        parsed = _status_json()
        assert parsed['regime'] is None
        assert parsed['composite_score'] is None

    def test_only_regime_row(self):
        _save_regime()
        parsed = _status_json()
        assert parsed['regime'] is None
        assert parsed['date'] is None


class TestStatusTable:
    def test_heading_kept(self):
        _save_composite()
        result = CliRunner().invoke(status, [])
        assert result.stdout.startswith('Market Regime Status as of latest available\n=====')

    def test_zero_score_is_shown(self):
        _save_composite(score=0.0, label='low')
        result = CliRunner().invoke(status, [])
        assert 'Composite Turbulence Score: 0.000' in result.stdout
        assert 'Current Regime: LOW' in result.stdout

    @pytest.mark.parametrize('label', [None, np.nan])
    def test_null_score_and_label(self, label):
        _save_composite(score=np.nan, label=label)
        result = CliRunner().invoke(status, [])
        assert result.exit_code == 0, result.output
        assert 'Composite Turbulence Score: --' in result.stdout
        assert 'Current Regime: --' in result.stdout


class TestBacktestCommand:
    @staticmethod
    def _save_prices(n):
        dates = pd.bdate_range('2020-01-01', periods=n)
        close = 100 + np.arange(n) * 0.1
        for ticker in ['SPY', 'TLT', '^VIX', '^VIX3M']:
            storage.save_prices(ticker, pd.DataFrame({
                'ticker': ticker, 'date': dates, 'open': close, 'high': close,
                'low': close, 'close': close, 'volume': 1,
            }))

    @staticmethod
    def _run(train, test, step=50):
        return CliRunner().invoke(backtest, [
            '--start-date', '2020-01-01', '--end-date', '2023-12-31',
            '--train-window', str(train), '--test-window', str(test), '--step-size', str(step),
        ])

    def test_estimate_matches_walk_forward(self, monkeypatch):
        """The estimate counts trading days, as run_walk_forward does."""
        totals = []

        def fake_pipeline(prices, returns):
            return None

        def progress_bar(length, label):
            totals.append(length)
            return real_progressbar(length=length, label=label)

        import click
        real_progressbar = click.progressbar
        monkeypatch.setattr('turbulence.backtest._run_pipeline_on_window', fake_pipeline)
        monkeypatch.setattr('turbulence.cli_analysis.click.progressbar', progress_bar)

        self._save_prices(500)
        result = self._run(300, 60)
        assert result.exit_code == 0, result.output
        # (500 - 300 - 60) // 50 + 1
        assert 'Estimated iterations: 3\n' in result.output
        assert totals == [3]

    def test_too_few_trading_days(self):
        self._save_prices(359)
        result = self._run(300, 60)
        assert result.exit_code == 1
        assert 'Only 359 days of data, need at least 360' in result.stderr

    def test_window_shorter_than_warm_up_rejected_before_loading(self, monkeypatch):
        def fail(*args, **kwargs):
            raise AssertionError('price data was loaded')

        monkeypatch.setattr(storage, 'load_all_prices', fail)
        result = self._run(MIN_BACKTEST_WINDOW - 61, 60)
        assert result.exit_code == 1
        assert f'need at least {MIN_BACKTEST_WINDOW}' in result.stderr

    def test_minimum_window_accepted(self, monkeypatch):
        monkeypatch.setattr('turbulence.backtest._run_pipeline_on_window', lambda *a: None)
        self._save_prices(400)
        result = self._run(MIN_BACKTEST_WINDOW - 60, 60)
        assert result.exit_code == 0, result.output
