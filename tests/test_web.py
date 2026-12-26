"""Tests for the web page."""

import pandas as pd
import pytest

pytest.importorskip('flask')

from turbulence import storage  # noqa: E402
from turbulence.composite import classify_regime_simple  # noqa: E402
from turbulence.web import (  # noqa: E402
    build_reading, create_app, level_for, to_points,
)


def make_scores(values, end='2026-03-06', regimes=None):
    values = pd.Series(values, dtype=float)
    return pd.DataFrame({
        'date': pd.bdate_range(end=end, periods=len(values)),
        'composite_score': values,
        'regime_label': regimes or classify_regime_simple(values),
    })


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('TURBULENCE_DATA_DIR', str(tmp_path))
    return create_app().test_client()


class TestLevels:
    def test_float_noise_does_not_lose_a_point(self):
        assert [to_points(i / 100) for i in range(101)] == list(range(101))

    def test_shown_points_always_match_the_regime_of_the_score(self):
        scores = pd.Series([i / 1000 for i in range(1001)])
        shown = [level_for(to_points(s))['regime'] for s in scores]
        assert shown == classify_regime_simple(scores).tolist()


class TestBuildReading:
    def test_latest_reading_and_comparisons(self):
        reading = build_reading(
            make_scores([0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.62]),
            pd.Timestamp('2026-03-06'),
        )
        assert reading['points'] == 62
        assert reading['level']['name'] == 'Elevated'
        assert reading['date'] == 'Friday, March 6'
        assert reading['is_today']
        assert [c['points'] for c in reading['comparisons']] == [60, 20, 39]

    def test_single_day_has_no_comparisons(self):
        reading = build_reading(make_scores([0.3]), pd.Timestamp('2026-03-06'))
        assert reading['comparisons'] == []
        assert len(reading['history']) == 1

    def test_history_is_limited_to_a_year(self):
        reading = build_reading(
            make_scores([0.3] * 600), pd.Timestamp('2026-03-06')
        )
        assert reading['history'][0]['date'] > '2025-03-06'
        assert reading['history'][-1]['date'] == '2026-03-06'

    @pytest.mark.parametrize('today, stale', [
        ('2026-03-09', False),  # Monday, before the close
        ('2026-03-10', False),  # Tuesday after a Monday holiday
        ('2026-03-11', True),
    ])
    def test_stale_after_missed_updates(self, today, stale):
        reading = build_reading(make_scores([0.3, 0.3]), pd.Timestamp(today))
        assert reading['is_stale'] is stale
        assert not reading['is_today']


class TestPage:
    def test_without_data(self, client):
        response = client.get('/')
        assert response.status_code == 503
        assert 'No reading yet' in response.text
        assert client.get('/healthz').status_code == 200

    def test_shows_latest_reading(self, client):
        storage.save_composite_scores(make_scores([0.40, 0.81]))
        response = client.get('/')
        assert response.status_code == 200
        assert 'Markets are under heavy stress' in response.text
        assert '<strong>81</strong>' in response.text

    def test_explains_when_confirmed_level_lags(self, client):
        storage.save_composite_scores(
            make_scores([0.40, 0.81], regimes=['normal', 'normal'])
        )
        assert 'confirmed level is still <strong>Normal' in client.get('/').text

    def test_has_no_absolute_urls_that_break_behind_a_prefix(self, client):
        storage.save_composite_scores(make_scores([0.40, 0.81]))
        text = client.get('/').text
        assert 'href="/' not in text
        assert 'src=' not in text
