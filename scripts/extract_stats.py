# ============================================
# IMPORTS, PATHS & CONSTANTS
# ============================================
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

from config import CLEAN_CSV, EDUCATION_ORDER, GENDER_ORDER

CI_LEVEL = 0.95

# Short column names for model formulas
MODEL_COLUMNS = {'Years of Experience': 'exp', 'Education Level': 'edu', 'Gender': 'gender', 'Salary': 'salary'}
MODEL_FORMULAS = {
    'simple_linear': 'salary ~ exp',
    'multiple_linear': 'salary ~ exp + C(edu) + C(gender)',
    'multiple_log_quadratic': 'np.log(salary) ~ exp + I(exp**2) + C(edu) + C(gender)',
}

# ============================================
# DESCRIPTIVE STATS
# ============================================
def calculate_overall_stats(df: pd.DataFrame) -> dict[str, float]:
    """Mean, median, std, min, max and skewness of Salary."""
    return df['Salary'].agg(['mean', 'median', 'std', 'min', 'max', 'skew']).to_dict()

def calculate_education_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Salary count/mean/median/std by Education Level, in career order."""
    return (df.groupby('Education Level')['Salary']
              .agg(['count', 'mean', 'median', 'std'])
              .reindex(EDUCATION_ORDER))

# ============================================
# SIMPLE REGRESSION (EXPERIENCE ONLY)
# ============================================
def calculate_experience_stats(df: pd.DataFrame) -> dict[str, float]:
    """Pearson r and simple linear regression Salary ~ Years of Experience, with a 95% CI for the slope."""
    x, y = df['Years of Experience'], df['Salary']
    res = stats.linregress(x, y)
    t_crit = stats.t.ppf((1 + CI_LEVEL) / 2, df=len(df) - 2)
    return {
        'n': len(df),
        'corr': res.rvalue,
        'r_squared': res.rvalue ** 2,
        'slope': res.slope,
        'slope_ci_low': res.slope - t_crit * res.stderr,
        'slope_ci_high': res.slope + t_crit * res.stderr,
        'intercept': res.intercept,
    }

# ============================================
# MULTIPLE REGRESSION (CONTROLLING FOR CONFOUNDERS)
# ============================================
def _model_frame(df: pd.DataFrame) -> pd.DataFrame:
    data = df.rename(columns=MODEL_COLUMNS)[list(MODEL_COLUMNS.values())].copy()
    # Fix reference categories: High School for education, Female for gender
    data['edu'] = pd.Categorical(data['edu'], categories=EDUCATION_ORDER)
    data['gender'] = pd.Categorical(data['gender'], categories=GENDER_ORDER)
    return data

def fit_models(df: pd.DataFrame) -> dict:
    """
    Fits the three OLS models in MODEL_FORMULAS with heteroscedasticity-robust (HC3) standard errors.
    Age is left out on purpose: it is ~0.94 correlated with experience (multicollinearity).
    """
    data = _model_frame(df)
    return {name: smf.ols(formula, data=data).fit(cov_type='HC3') for name, formula in MODEL_FORMULAS.items()}

def compare_models(models: dict) -> pd.DataFrame:
    """Adjusted R² and number of observations for each fitted model."""
    rows = []
    for name, model in models.items():
        rows.append({'Model': name, 'Formula': MODEL_FORMULAS[name],
                     'Adj. R²': model.rsquared_adj, 'n': int(model.nobs)})
    return pd.DataFrame(rows)

def calculate_education_premiums(df: pd.DataFrame, models: dict) -> pd.DataFrame:
    """
    Salary premium of each education level vs High School:
      - raw: difference in mean salary (no controls)
      - adjusted $: coefficient of the multiple linear model (holding experience & gender fixed)
      - adjusted %: exp(coef) - 1 from the log-quadratic model, with 95% CI
    """
    raw_means = df.groupby('Education Level')['Salary'].mean()
    lin, log = models['multiple_linear'], models['multiple_log_quadratic']
    lin_ci, log_ci = lin.conf_int(alpha=1 - CI_LEVEL), log.conf_int(alpha=1 - CI_LEVEL)

    rows = []
    for level in EDUCATION_ORDER[1:]:
        term = f'C(edu)[T.{level}]'
        rows.append({
            'Education Level': level,
            'raw_diff': raw_means[level] - raw_means['High School'],
            'adj_diff': lin.params[term],
            'adj_diff_ci_low': lin_ci.loc[term, 0],
            'adj_diff_ci_high': lin_ci.loc[term, 1],
            'adj_pct': np.expm1(log.params[term]) * 100,
            'adj_pct_ci_low': np.expm1(log_ci.loc[term, 0]) * 100,
            'adj_pct_ci_high': np.expm1(log_ci.loc[term, 1]) * 100,
        })
    return pd.DataFrame(rows).set_index('Education Level')

def calculate_gender_gaps(df: pd.DataFrame, models: dict) -> pd.DataFrame:
    """Raw and adjusted (log model, %) salary gap of each gender vs Female, with group sizes."""
    raw_means = df.groupby('Gender')['Salary'].mean()
    counts = df['Gender'].value_counts()
    log = models['multiple_log_quadratic']
    ci = log.conf_int(alpha=1 - CI_LEVEL)

    rows = []
    for gender in GENDER_ORDER[1:]:
        term = f'C(gender)[T.{gender}]'
        rows.append({
            'Gender': gender,
            'n': int(counts.get(gender, 0)),
            'raw_pct': (raw_means[gender] / raw_means['Female'] - 1) * 100,
            'adj_pct': np.expm1(log.params[term]) * 100,
            'adj_pct_ci_low': np.expm1(ci.loc[term, 0]) * 100,
            'adj_pct_ci_high': np.expm1(ci.loc[term, 1]) * 100,
        })
    return pd.DataFrame(rows).set_index('Gender')

def calculate_experience_curve(models: dict, years: tuple[int, ...] = (0, 5, 10, 20)) -> dict:
    """
    From the log-quadratic model: marginal % salary growth per extra year at given experience levels,
    and the experience level where predicted salary peaks (-b1 / 2·b2).
    """
    log = models['multiple_log_quadratic']
    b1, b2 = log.params['exp'], log.params['I(exp ** 2)']
    growth = {year: np.expm1(b1 + 2 * b2 * year) * 100 for year in years}
    peak = -b1 / (2 * b2) if b2 < 0 else float('nan')
    return {'growth_by_year': growth, 'peak_year': peak}

# ============================================
# MAIN
# ============================================
def main():
    df = pd.read_csv(CLEAN_CSV)

    overall_stats = calculate_overall_stats(df)
    print("\n=== OVERALL SALARY STATS ===")
    print(f"Mean: ${overall_stats['mean']:,.2f}")
    print(f"Median: ${overall_stats['median']:,.2f}")
    print(f"Standard Deviation: ${overall_stats['std']:,.2f}")
    print(f"Min & Max: ${overall_stats['min']:,.2f} | ${overall_stats['max']:,.2f}")
    print(f"Skewness: {overall_stats['skew']:.2f}")

    print("\n=== SALARY STATS BY EDUCATION LEVEL ===")
    print(calculate_education_stats(df))

    exp_stats = calculate_experience_stats(df)
    print("\n=== EXPERIENCE VS SALARY (SIMPLE REGRESSION) ===")
    print(f"Correlation (r): {exp_stats['corr']:.4f}")
    print(f"Explanatory Power (R²): {exp_stats['r_squared']:.4f}")
    print(f"Annual Gain (Slope): +${exp_stats['slope']:,.2f} per year "
          f"(95% CI ${exp_stats['slope_ci_low']:,.0f} – ${exp_stats['slope_ci_high']:,.0f})")
    print(f"Base Salary (Intercept): ${exp_stats['intercept']:,.2f}")

    models = fit_models(df)
    print("\n=== MODEL COMPARISON ===")
    print(compare_models(models).to_string(index=False))
    print("\n=== EDUCATION PREMIUMS VS HIGH SCHOOL ===")
    print(calculate_education_premiums(df, models).round(1))
    print("\n=== GENDER GAPS VS FEMALE ===")
    print(calculate_gender_gaps(df, models).round(1))
    curve = calculate_experience_curve(models)
    print("\n=== EXPERIENCE CURVE (LOG-QUADRATIC MODEL) ===")
    for year, pct in curve['growth_by_year'].items():
        print(f"Growth from year {year} to {year + 1}: {pct:+.1f}%")
    print(f"Predicted salary peaks at ~{curve['peak_year']:.0f} years of experience")

# ============================================
# MAIN EXECUTION
# ============================================
if __name__ == '__main__':
    main()
