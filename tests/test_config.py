"""Tests for .env discovery and data directory handling."""

import os
from pathlib import Path
from unittest import mock

import pytest

from turbulence import config, storage


@pytest.fixture(autouse=True)
def project_root(tmp_path, monkeypatch):
    """Isolate from the real .env, environment and config singleton."""
    root = tmp_path / 'project'
    cwd = tmp_path / 'cwd'
    root.mkdir()
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(config, '__file__', str(root / 'src' / 'turbulence' / 'config.py'))
    monkeypatch.setattr(config, '_config_instance', None)
    for name in ('TURBULENCE_DATA_DIR', 'LOG_LEVEL'):
        monkeypatch.delenv(name, raising=False)
    with mock.patch.dict(os.environ):  # load_dotenv writes to os.environ
        yield root


class TestEnvFile:
    def test_falls_back_to_working_directory(self):
        Path('.env').write_text('LOG_LEVEL=DEBUG\n')
        assert config.Config().log_level == 'DEBUG'

    def test_project_root_comes_first(self, project_root):
        (project_root / '.env').write_text('LOG_LEVEL=ERROR\n')
        Path('.env').write_text('LOG_LEVEL=DEBUG\n')
        assert config.Config().log_level == 'ERROR'

    def test_environment_takes_precedence(self, monkeypatch):
        monkeypatch.setenv('LOG_LEVEL', 'WARNING')
        Path('.env').write_text('LOG_LEVEL=DEBUG\n')
        assert config.Config().log_level == 'WARNING'


class TestDataDir:
    def test_tilde_is_expanded(self, monkeypatch):
        monkeypatch.setenv('TURBULENCE_DATA_DIR', '~/.turbulence/data')
        expected = Path.home() / '.turbulence' / 'data'
        assert config.Config().data_dir == expected
        assert storage.get_data_dir() == expected

    def test_storage_uses_env_file(self, tmp_path):
        Path('.env').write_text(f'TURBULENCE_DATA_DIR={tmp_path}/from_env_file\n')
        assert storage.get_data_dir() == tmp_path / 'from_env_file'
