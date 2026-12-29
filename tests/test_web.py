"""Tests for the web page."""

import pandas as pd
import pytest

pytest.importorskip('flask')

from turbulence import storage  # noqa: E402
from turbulence.composite import classify_regime_simple  # noqa: E402
from turbulence.web import (  # noqa: E402
    COMPONENTS, INPUTS, build_reading, create_app, level_for, to_points,
)


def make_scores(values, end='2026-03-06', regimes=None, components=True):
    """Scores whose components all equal the score, so they add up to it."""
    values = pd.Series(values, dtype=float)
    columns = {c['column']: values for c in COMPONENTS} if components else {}
    return pd.DataFrame({
        **columns,
        'date': pd.bdate_range(end=end, periods=len(values)),
        'composite_score': values,
        'regime_label': regimes or classify_regime_simple(values),
    })


def make_prices(values, end='2026-03-06'):
    return pd.DataFrame({
        'date': pd.bdate_range(end=end, periods=len(values)),
        'close': pd.Series(values, dtype=float),
    })


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('TURBULENCE_DATA_DIR', str(tmp_path))
    return create_app().test_client()


class TestLevels:
    def test_float_noise_does_not_lose_a_point(self):
        assert [to_points(i / 1000) for i in range(1001)] == [i / 10 for i in range(1001)]

    def test_shown_points_always_match_the_regime_of_the_score(self):
        scores = pd.Series([i / 10000 for i in range(10001)])
        shown = [level_for(to_points(s))['regime'] for s in scores]
        assert shown == classify_regime_simple(scores).tolist()


class TestBuildReading:
    def test_latest_reading_and_changes(self):
        reading = build_reading(
            make_scores([0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.62]),
            pd.Timestamp('2026-03-06'),
        )
        assert reading['points'] == 62
        assert reading['level']['name'] == 'Elevated'
        assert reading['date'] == 'Fri 6 Mar 2026'
        assert reading['changes'] == [
            {'label': '1D', 'points': 2.0}, {'label': '5D', 'points': 42.0},
        ]
        assert (reading['year']['high'], reading['year']['low']) == (62, 10)

    def test_single_day_has_no_changes(self):
        reading = build_reading(make_scores([0.3]), pd.Timestamp('2026-03-06'))
        assert reading['changes'] == []
        assert reading['components'][0]['change'] is None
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

    def test_components_add_up_to_the_score(self):
        reading = build_reading(
            make_scores([0.40, 0.62]), pd.Timestamp('2026-03-06')
        )
        assert sum(c['weight'] for c in reading['components']) == 100
        total = sum(c['contribution'] for c in reading['components'])
        assert total == pytest.approx(reading['points'])

    def test_inputs_stop_at_the_day_of_the_score(self):
        reading = build_reading(
            make_scores([0.3, 0.3]), pd.Timestamp('2026-03-09'),
            {'SPY': make_prices([100, 110, 999], end='2026-03-09')},
        )
        [spy] = reading['inputs']
        assert spy['last'] == 110
        assert spy['changes'] == [pytest.approx(10), None, None]

    def test_vix_gap_is_left_blank(self):
        vix = make_prices([15, 16, 17]).drop(index=1)
        reading = build_reading(
            make_scores([0.3] * 3), pd.Timestamp('2026-03-06'), {'^VIX': vix}
        )
        assert [d['vix'] for d in reading['history']] == [15, None, 17]

    def test_regime_time_and_changes(self):
        reading = build_reading(
            make_scores(
                [0.3, 0.3, 0.6, 0.6],
                regimes=['normal', 'normal', 'normal', 'elevated'],
            ),
            pd.Timestamp('2026-03-06'),
        )
        regimes = reading['regimes']
        assert [r['days'] for r in regimes['time']] == [0, 3, 1, 0]
        assert regimes['changes'] == [{
            'date': '2026-03-06', 'from': 'normal', 'to': 'elevated', 'points': 60,
        }]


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
        assert '<strong>81.0</strong>' in response.text
        assert '<span class="regime extreme">Extreme</span>' in response.text
        assert 'id="components"' in response.text

    def test_shows_inputs(self, client):
        storage.save_composite_scores(make_scores([0.40, 0.81]))
        for item in INPUTS:
            storage.save_prices(item['ticker'], make_prices([20, 25]))
        text = client.get('/').text
        assert text.count('+25.00') == len(INPUTS)

    def test_works_without_stored_components(self, client):
        storage.save_composite_scores(make_scores([0.40, 0.81], components=False))
        response = client.get('/')
        assert response.status_code == 200
        assert 'id="components"' not in response.text

    def test_explains_when_confirmed_level_lags(self, client):
        storage.save_composite_scores(
            make_scores([0.40, 0.81], regimes=['normal', 'normal'])
        )
        assert 'confirmed regime is still Normal' in client.get('/').text

    def test_has_no_absolute_urls_that_break_behind_a_prefix(self, client):
        storage.save_composite_scores(make_scores([0.40, 0.81]))
        text = client.get('/').text
        assert 'href="/' not in text
        assert 'src=' not in text
