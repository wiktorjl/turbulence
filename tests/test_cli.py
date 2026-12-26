"""Tests for the main CLI group and fetch-data."""

import os
import subprocess
import sys

import pytest
from click.testing import CliRunner

from turbulence import config, data_fetcher
from turbulence.cli import main


def test_env_file_is_loaded_and_logs_go_to_stderr(tmp_path):
    """Run in a subprocess so that logging and os.environ start clean."""
    (tmp_path / '.env').write_text('TURBULENCE_DATA_DIR=~/prices_here\nLOG_LEVEL=INFO\n')
    code = (
        'import sys, turbulence.config as config\n'
        'config.__file__ = sys.argv[1]\n'  # hide the developer's own .env
        'from turbulence.cli import main\n'
        "main(['init'])\n"
    )
    env = {k: v for k, v in os.environ.items()
           if k not in ('TURBULENCE_DATA_DIR', 'LOG_LEVEL', 'LOG_FORMAT')}
    env['HOME'] = str(tmp_path / 'home')
    result = subprocess.run(
        [sys.executable, '-c', code, str(tmp_path / 'none' / 'src' / 'turbulence' / 'config.py')],
        cwd=tmp_path, env=env, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (tmp_path / 'home' / 'prices_here' / 'prices').is_dir()
    assert not (tmp_path / '~').exists()
    assert 'INFO' in result.stderr
    assert 'INFO' not in result.stdout


class TestFetchData:
    @pytest.fixture
    def fetch(self, tmp_path, monkeypatch):
        """Run fetch-data; `rows` maps ticker to a row count or an exception."""
        monkeypatch.setenv('TURBULENCE_DATA_DIR', str(tmp_path))
        # Ready-made config, so the developer's .env is never loaded
        monkeypatch.setattr(config, '_config_instance', config.Config(env_file=os.devnull))
        attempted = []

        def run(rows):
            def fetch_and_store(self, ticker, start_date, end_date=None):
                attempted.append(ticker)
                if isinstance(rows[ticker], Exception):
                    raise rows[ticker]
                return rows[ticker]

            monkeypatch.setattr(data_fetcher.DataFetcher, 'fetch_and_store', fetch_and_store)
            result = CliRunner().invoke(main, ['fetch-data', '--tickers', ','.join(rows)])
            assert attempted == list(rows)
            return result

        return run

    def test_success_exits_zero(self, fetch):
        result = fetch({'SPY': 10, '^VIX': 5})
        assert result.exit_code == 0
        assert 'Total rows stored: 15' in result.stdout

    @pytest.mark.parametrize('failure', [0, OSError('disk full')])
    def test_failures_are_listed_and_exit_one(self, fetch, failure):
        result = fetch({'SPY': failure, 'TLT': 10, '^VIX': 0})
        assert result.exit_code == 1
        assert 'Failed tickers: SPY, ^VIX' in result.stderr
        assert 'Total rows stored: 10' in result.stdout
