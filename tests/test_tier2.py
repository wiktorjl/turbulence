"""Tests for Tier 2 statistical models."""

import numpy as np
import pandas as pd
import pytest

from hmmlearn.hmm import GaussianHMM

from turbulence.tier2 import (
    _filtered_state_probabilities,
    fit_gaussian_hmm,
    fit_gjr_garch,
    fit_hamilton_regime_switching,
    rolling_garch_volatility,
    rolling_regime_probabilities,
)


@pytest.fixture(scope='module')
def fitted_hmm():
    """Fitted model, returned probabilities and feature matrix."""
    rng = np.random.default_rng(1)
    vol = np.tile(np.repeat([0.5, 1.2], 20), 3)
    returns = pd.Series(rng.normal(0, vol))
    high_low = pd.Series(np.abs(rng.normal(vol, 0.4)))
    model, probs = fit_gaussian_hmm(returns, high_low)
    return model, probs, np.column_stack([returns, high_low])


class TestGaussianHMM:
    def test_probabilities_use_no_future_observations(self, fitted_hmm):
        """Row t must equal the posterior computed from x_1..x_t only."""
        model, probs, X = fitted_hmm
        expected = np.array([model.predict_proba(X[:t + 1])[-1] for t in range(len(X))])
        np.testing.assert_allclose(probs.values, expected, atol=1e-8)
        # Guard: smoothed posteriors differ on this sample
        assert np.abs(model.predict_proba(X) - expected).max() > 0.05

    def test_last_row_matches_smoothed(self, fitted_hmm):
        """rolling_hmm_probabilities uses only the last row, which is unchanged."""
        model, probs, X = fitted_hmm
        np.testing.assert_allclose(probs.iloc[-1], model.predict_proba(X)[-1], atol=1e-8)
        np.testing.assert_allclose(probs.sum(axis=1), 1.0)

    def test_nearly_empty_state(self):
        """hmmlearn accepts the ill-conditioned covariance of an empty state."""
        model = GaussianHMM(n_components=2, covariance_type='full')
        model.n_features = 2
        model.startprob_ = np.array([1.0, 0.0])
        model.transmat_ = np.array([[0.99, 0.01], [0.99, 0.01]])
        model.means_ = np.zeros((2, 2))
        model.covars_ = np.array([1e-4 * np.eye(2), 1e7 * np.ones((2, 2)) + 5e-5 * np.eye(2)])
        X = np.random.default_rng(0).normal(0, 0.01, (30, 2))
        filtered = _filtered_state_probabilities(model, X)
        np.testing.assert_allclose(filtered[-1], model.predict_proba(X)[-1], atol=1e-8)


class TestHamiltonRegimeOrder:
    """On this sample statsmodels puts the high-variance regime first."""

    @pytest.fixture
    def sample(self):
        rng = np.random.default_rng(0)
        low_variance = np.tile(np.repeat([False, True], [20, 10]), 4)
        values = np.where(low_variance, rng.normal(-0.04, 0.003, 120), rng.normal(0.002, 0.012, 120))
        returns = pd.Series(values, index=pd.date_range('2020-01-01', periods=120, freq='B'))
        return returns, low_variance

    def test_regime_zero_is_low_variance(self, sample):
        returns, low_variance = sample
        result, probs = fit_hamilton_regime_switching(returns)
        assert result.params['sigma2[0]'] > result.params['sigma2[1]']
        for kind in ('filtered', 'smoothed'):
            assert probs.loc[low_variance, f'regime_0_{kind}'].mean() > 0.9
            assert probs.loc[~low_variance, f'regime_1_{kind}'].mean() > 0.9

    def test_rolling_inherits_order(self, sample):
        returns, _ = sample
        result = rolling_regime_probabilities(returns, window=120, min_periods=118)
        # The sample ends in the low-variance regime
        assert (result['regime_0_prob'].iloc[-3:] > 0.9).all()


class TestGJRGarch:
    def test_fit_basic(self):
        """Test that GARCH fits on synthetic returns."""
        np.random.seed(42)
        returns = pd.Series(np.random.randn(500) * 0.01)
        result, cond_vol = fit_gjr_garch(returns)
        assert len(cond_vol) > 0
        assert (cond_vol.dropna() > 0).all()

    def test_conditional_vol_scale(self):
        """Test that conditional vol is in reasonable range for daily returns."""
        np.random.seed(42)
        returns = pd.Series(np.random.randn(500) * 0.01)
        _, cond_vol = fit_gjr_garch(returns)
        valid = cond_vol.dropna()
        # Daily vol should be roughly in 0.001-0.1 range
        assert valid.median() < 0.1
        assert valid.median() > 0.0001


class TestRollingGarchVolatility:
    def test_basic(self):
        """Test rolling GARCH on synthetic data with small window."""
        np.random.seed(42)
        returns = pd.Series(
            np.random.randn(300) * 0.01,
            index=pd.date_range('2020-01-01', periods=300, freq='B'),
        )
        result = rolling_garch_volatility(returns, window=100, min_periods=100)
        # First 99 should be NaN
        assert result.iloc[:99].isna().all()
        # Should have some valid values
        assert result.dropna().shape[0] > 0
