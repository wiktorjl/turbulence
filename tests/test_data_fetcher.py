"""Tests for fetching and storing prices (yfinance is mocked)."""

import os

import numpy as np
import pandas as pd
import pytest

from turbulence import config, data_fetcher, storage, utils
from turbulence.data_fetcher import DataFetcher


class FakeYahoo:
    """Stand-in for yf.download serving business-day prices at a given scale."""

    def __init__(self):
        self.scale = 1.0
        self.calls = []
        self.responses = []  # results or exceptions to serve before real data

    def download(self, ticker, start, end, **kwargs):
        self.calls.append((start, end))
        if self.responses:
            response = self.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response
        dates = pd.bdate_range(start, pd.Timestamp(end) - pd.Timedelta(days=1), name='Date')
        # Deterministic price per date, independent of the requested range
        close = (100 + np.sin(dates.day_of_year.to_numpy())) * self.scale
        return pd.DataFrame(
            {'Open': close, 'High': close, 'Low': close, 'Close': close, 'Volume': 1000},
            index=dates,
        )


@pytest.fixture
def yahoo(tmp_path, monkeypatch):
    monkeypatch.setenv('TURBULENCE_DATA_DIR', str(tmp_path))
    monkeypatch.setenv('API_MAX_RETRIES', '3')
    # Ready-made config, so the developer's .env is never loaded
    monkeypatch.setattr(config, '_config_instance', config.Config(env_file=os.devnull))
    fake = FakeYahoo()
    fake.sleeps = []
    monkeypatch.setattr(utils.time, 'sleep', fake.sleeps.append)
    monkeypatch.setattr(data_fetcher.yf, 'download', fake.download)
    return fake


def max_return():
    return storage.load_prices('SPY')['close'].pct_change().abs().max()


class TestPriceScale:
    def test_rescaled_history_is_refetched(self, yahoo):
        fetcher = DataFetcher()
        fetcher.fetch_and_store('SPY', '2024-01-01', '2024-03-29')
        yahoo.scale = 0.5
        rows = fetcher.fetch_and_store('SPY', '2024-03-25', '2024-04-05')

        assert yahoo.calls[-1] == ('2024-01-01', '2024-04-06')
        loaded = storage.load_prices('SPY')
        assert rows == len(loaded) == len(pd.bdate_range('2024-01-01', '2024-04-05'))
        assert max_return() < 0.05

    def test_no_overlap_is_refetched(self, yahoo):
        fetcher = DataFetcher()
        fetcher.fetch_and_store('SPY', '2024-01-01', '2024-02-29')
        yahoo.scale = 0.5
        fetcher.fetch_and_store('SPY', '2024-03-25', '2024-04-05')
        assert max_return() < 0.05
        assert len(storage.load_prices('SPY')) == len(pd.bdate_range('2024-01-01', '2024-04-05'))

    @pytest.mark.parametrize('start,end', [
        ('2023-11-01', '2024-01-31'),  # overlaps the stored start
        ('2023-11-01', '2023-12-15'),  # entirely before it
        ('2024-02-01', '2024-02-15'),  # inside it
    ])
    def test_backfill_keeps_later_rows_on_same_scale(self, yahoo, start, end):
        fetcher = DataFetcher()
        fetcher.fetch_and_store('SPY', '2024-01-01', '2024-03-29')
        yahoo.scale = 0.5
        fetcher.fetch_and_store('SPY', start, end)
        assert max_return() < 0.05
        assert storage.load_prices('SPY')['date'].max() == pd.Timestamp('2024-03-29')

    def test_matching_scale_needs_no_second_download(self, yahoo):
        fetcher = DataFetcher()
        fetcher.fetch_and_store('SPY', '2024-01-01', '2024-03-29')
        fetcher.fetch_and_store('SPY', '2024-03-25', '2024-04-05')
        assert len(yahoo.calls) == 2
        assert len(storage.load_prices('SPY')) == len(pd.bdate_range('2024-01-01', '2024-04-05'))

    def test_intraday_last_close_needs_no_second_download(self, yahoo):
        fetcher = DataFetcher()
        fetcher.fetch_and_store('SPY', '2024-01-01', '2024-03-29')
        partial = storage.load_prices('SPY').tail(1).assign(close=90.0)
        storage.save_prices('SPY', partial)
        fetcher.fetch_and_store('SPY', '2024-03-25', '2024-04-05')
        assert len(yahoo.calls) == 2

    @pytest.mark.parametrize('truncated', [False, True])
    def test_failed_refetch_saves_nothing(self, yahoo, monkeypatch, caplog, truncated):
        monkeypatch.setenv('API_MAX_RETRIES', '0')
        fetcher = DataFetcher()
        fetcher.fetch_and_store('SPY', '2024-01-01', '2024-03-29')
        before = storage.load_prices('SPY')
        yahoo.scale = 0.5
        yahoo.responses = [
            yahoo.download('SPY', '2024-03-25', '2024-04-06'),
            yahoo.download('SPY', '2024-02-01', '2024-04-06') if truncated else pd.DataFrame(),
        ]
        assert fetcher.fetch_and_store('SPY', '2024-03-25', '2024-04-05') == 0
        pd.testing.assert_frame_equal(storage.load_prices('SPY'), before)
        assert 'nothing saved' in caplog.text


class TestRetry:
    def test_retries_empty_results_and_errors(self, yahoo):
        yahoo.responses = [pd.DataFrame(), ConnectionError('boom')]
        df = DataFetcher().fetch_ticker_data('SPY', '2024-01-01', '2024-01-31')
        assert len(df) == len(pd.bdate_range('2024-01-01', '2024-01-31'))
        assert len(yahoo.calls) == 3
        assert {1.0, 2.0} <= set(yahoo.sleeps)

    def test_returns_none_after_final_failure(self, yahoo, caplog):
        yahoo.responses = [pd.DataFrame()] * 10
        assert DataFetcher().fetch_ticker_data('SPY', '2024-01-01', '2024-01-31') is None
        assert len(yahoo.calls) == 4  # first attempt + API_MAX_RETRIES
        assert 'Failed to fetch SPY' in caplog.text

    def test_downloads_are_rate_limited(self, yahoo, monkeypatch):
        monkeypatch.setenv('API_RATE_LIMIT_DELAY', '50')
        fetcher = DataFetcher()
        fetcher.fetch_ticker_data('SPY', '2024-01-01', '2024-01-31')
        yahoo.sleeps.clear()
        fetcher.fetch_ticker_data('TLT', '2024-01-01', '2024-01-31')
        assert len(yahoo.sleeps) == 1
        assert 40 < yahoo.sleeps[0] <= 50
