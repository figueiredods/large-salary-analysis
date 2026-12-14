import numpy as np
import pandas as pd
import pytest

from config import CLEAN_CSV
from extract_stats import (
    calculate_education_premiums,
    calculate_experience_curve,
    calculate_experience_stats,
    fit_models,
)


@pytest.fixture(scope='module')
def synthetic():
    """Synthetic data with known effects: +10% per education step, concave experience curve."""
    rng = np.random.default_rng(0)
    n = 2000
    exp = rng.integers(0, 30, n)
    edu_idx = rng.integers(0, 4, n)
    gender = rng.choice(['Female', 'Male', 'Other'], n, p=[0.48, 0.48, 0.04])
    log_salary = 10.5 + 0.10 * edu_idx + 0.08 * exp - 0.002 * exp**2 + rng.normal(0, 0.05, n)
    return pd.DataFrame({
        'Years of Experience': exp,
        'Education Level': np.array(["High School", "Bachelor's", "Master's", "PhD"])[edu_idx],
        'Gender': gender,
        'Salary': np.exp(log_salary),
    })


def test_simple_regression_ci_contains_slope(synthetic):
    stats = calculate_experience_stats(synthetic)
    assert stats['slope_ci_low'] < stats['slope'] < stats['slope_ci_high']
    assert 0 <= stats['r_squared'] <= 1


def test_log_model_recovers_known_effects(synthetic):
    models = fit_models(synthetic)
    premiums = calculate_education_premiums(synthetic, models)
    assert premiums.loc['PhD', 'adj_pct'] == pytest.approx(np.expm1(0.30) * 100, abs=1.5)
    curve = calculate_experience_curve(models)
    assert curve['peak_year'] == pytest.approx(20, abs=1)


def test_clean_dataset_has_no_duplicates():
    df = pd.read_csv(CLEAN_CSV)
    assert not df.duplicated().any()
    assert set(df['Education Level']) <= {"High School", "Bachelor's", "Master's", "PhD"}
