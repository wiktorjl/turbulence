"""Tests for composite scoring and regime classification."""

import numpy as np
import pandas as pd
import pytest

from turbulence.composite import (
    calculate_percentile_rank,
    normalize_vix_term_structure,
    calculate_composite_score,
    classify_regime_simple,
    apply_persistence_filter,
    CompositeScorer,
    Regime,
    DEFAULT_WEIGHTS,
)


class TestCalculatePercentileRank:
    def test_basic(self):
        np.random.seed(42)
        s = pd.Series(np.random.randn(300))
        result = calculate_percentile_rank(s, window=252)
        valid = result.dropna()
        assert (valid >= 0).all()
        assert (valid <= 1).all()

    def test_missing_day_only_affects_itself(self):
        np.random.seed(42)
        s = pd.Series(np.random.randn(120))
        s.iloc[60] = np.nan
        result = calculate_percentile_rank(s, window=50)
        assert result.iloc[:49].isna().all()
        assert np.isnan(result.iloc[60])
        assert result.iloc[49:].drop(60).notna().all()
        # The window spans the last 50 available observations
        window = s.dropna().loc[:80].tail(50)
        assert result.iloc[80] == (window < s.iloc[80]).sum() / 50

    def test_min_periods(self):
        s = pd.Series([1.0, 2.0, np.nan, 3.0, 0.0])
        result = calculate_percentile_rank(s, window=4, min_periods=2)
        expected = pd.Series([np.nan, 1/2, np.nan, 2/3, 0.0])
        pd.testing.assert_series_equal(result, expected)

    def test_all_nan(self):
        assert calculate_percentile_rank(pd.Series([np.nan] * 5), window=2).isna().all()


class TestNormalizeVixTermStructure:
    def test_boundaries(self):
        ratios = pd.Series([0.8, 0.9, 1.0, 1.1, 1.2])
        result = normalize_vix_term_structure(ratios)
        assert abs(result.iloc[0] - 0.0) < 1e-10  # 0.8 -> clamped to 0
        assert abs(result.iloc[1] - 0.0) < 1e-10  # 0.9 -> 0
        assert abs(result.iloc[2] - 0.5) < 1e-10  # 1.0 -> 0.5
        assert abs(result.iloc[3] - 1.0) < 1e-10  # 1.1 -> 1.0
        assert abs(result.iloc[4] - 1.0) < 1e-10  # 1.2 -> clamped to 1


class TestClassifyRegimeSimple:
    def test_threshold_boundaries(self):
        scores = pd.Series([0.10, 0.30, 0.55, 0.80])
        result = classify_regime_simple(scores)
        assert result.iloc[0] == 'low'
        assert result.iloc[1] == 'normal'
        assert result.iloc[2] == 'elevated'
        assert result.iloc[3] == 'extreme'

    def test_no_path_dependence(self, sample_composite_scores):
        """Same score should always produce same regime regardless of history."""
        result = classify_regime_simple(sample_composite_scores)
        # All 0.60 scores should map to 'elevated'
        mask = sample_composite_scores == 0.60
        regimes_at_060 = result[mask]
        assert len(regimes_at_060.unique()) == 1
        assert regimes_at_060.iloc[0] == 'elevated'

    def test_exact_boundaries(self):
        scores = pd.Series([0.0, 0.25, 0.50, 0.75, 1.0])
        result = classify_regime_simple(scores)
        assert result.iloc[0] == 'low'       # 0.00 < 0.25
        assert result.iloc[1] == 'normal'    # 0.25 >= 0.25
        assert result.iloc[2] == 'elevated'  # 0.50 >= 0.50
        assert result.iloc[3] == 'extreme'   # 0.75 >= 0.75
        assert result.iloc[4] == 'extreme'   # 1.00 >= 0.75

    def test_empty(self):
        result = classify_regime_simple(pd.Series(dtype=float))
        assert len(result) == 0


class TestApplyPersistenceFilter:
    def test_prevents_rapid_switching(self):
        regimes = pd.Series(['low', 'normal', 'low', 'low', 'low'])
        result = apply_persistence_filter(regimes, min_consecutive_days=3)
        # Single 'normal' blip should be filtered out
        assert result.iloc[1] == 'low'

    def test_allows_sustained_transition(self):
        regimes = pd.Series(['low', 'normal', 'normal', 'normal', 'normal'])
        result = apply_persistence_filter(regimes, min_consecutive_days=3)
        # After 3 consecutive 'normal' days, should transition
        assert result.iloc[3] == 'normal'

    def test_empty_series(self):
        result = apply_persistence_filter(pd.Series(dtype=object))
        assert len(result) == 0

    def test_comprehensive(self, sample_composite_scores):
        raw = classify_regime_simple(sample_composite_scores)
        filtered = apply_persistence_filter(raw, min_consecutive_days=3)
        # Filtered should have fewer transitions than raw
        raw_transitions = (raw != raw.shift()).sum()
        filtered_transitions = (filtered != filtered.shift()).sum()
        assert filtered_transitions <= raw_transitions

    @pytest.mark.parametrize('raw, expected', [
        # Confirmed on the third consecutive day, not the second
        ('low normal normal normal', 'low low low normal'),
        ('low normal normal low', 'low low low low'),
        # Days that disagree with each other are not counted together
        ('low low normal extreme', 'low low low low'),
        ('low normal extreme extreme extreme', 'low low low low extreme'),
        # The current regime returning restarts the count
        ('low normal normal low normal normal', 'low low low low low low'),
        # A missing day holds the current regime and restarts the count
        ('low normal normal - normal normal normal', 'low low low low low low normal'),
        # Warm-up stays null and the first scored day gets its own label
        ('- - normal normal low', '- - normal normal normal'),
        ('- -', '- -'),
    ])
    def test_three_consecutive_days(self, raw, expected):
        regimes = pd.Series([None if r == '-' else r for r in raw.split()], dtype=object)
        result = apply_persistence_filter(regimes, min_consecutive_days=3)
        assert ['-' if pd.isna(r) else r for r in result] == expected.split()

    def test_one_day_means_no_filtering(self):
        regimes = pd.Series(['low', 'normal', 'extreme', 'low', 'low', 'elevated'])
        result = apply_persistence_filter(regimes, min_consecutive_days=1)
        assert list(result) == list(regimes)


class TestCompositeScorer:
    def test_weights_validation(self):
        with pytest.raises(ValueError, match="sum to 1.0"):
            CompositeScorer(weights={'vix_percentile': 0.5})

    def test_calculate(self):
        dates = pd.date_range('2020-01-01', periods=300, freq='B')
        np.random.seed(42)
        vix = pd.Series(np.random.uniform(12, 35, 300), index=dates)
        vix_term = pd.Series(np.random.uniform(0.85, 1.15, 300), index=dates)
        rvol = pd.Series(np.random.uniform(0.05, 0.4, 300), index=dates)
        turb = pd.Series(np.random.uniform(0, 20, 300), index=dates)
        garch = pd.Series(np.random.uniform(0.005, 0.05, 300), index=dates)

        scorer = CompositeScorer()
        result = scorer.calculate(vix, vix_term, rvol, turb, garch)

        assert 'composite_score' in result
        assert 'regime' in result
        assert 'regime_raw' in result
        assert 'components' in result

        valid_scores = result['composite_score'].dropna()
        assert (valid_scores >= 0).all()
        assert (valid_scores <= 1).all()
