# ============================================
# IMPORTS & PATHS SETUP
# ============================================
import pandas as pd

from extract_stats import (
    calculate_overall_stats,
    calculate_education_stats,
    calculate_experience_stats,
    fit_models,
    compare_models,
    calculate_education_premiums,
    calculate_gender_gaps,
    calculate_experience_curve,
)
from config import RAW_CSV, CLEAN_CSV, README_PATH
from pandas_pipeline import load_raw_data, clean_salary_data

# ============================================
# FORMATTING HELPERS
# ============================================
def usd(value: float) -> str:
    return f"${value:,.0f}"

def signed_usd(value: float) -> str:
    return f"{'+' if value >= 0 else '-'}${abs(value):,.0f}"

def pct(value: float) -> str:
    return f"{value:+.1f}%"

def ci(low: float, high: float, fmt) -> str:
    return f"[{fmt(low)}, {fmt(high)}]"

def metric_table(rows: list[tuple[str, str]]) -> str:
    return pd.DataFrame(rows, columns=['Metric', 'Value']).to_markdown(index=False)

# ============================================
# README SECTIONS
# ============================================
def data_quality_section(report: dict[str, int]) -> str:
    raw = report['raw_rows']
    rows = [
        ('Raw rows', f"{raw:,}"),
        ('Missing values removed', f"{report['missing_removed']:,} ({report['missing_removed'] / raw:.1%})"),
        ('Salary below $10,000 removed', f"{report['low_salary_removed']:,} ({report['low_salary_removed'] / raw:.1%})"),
        ('**Exact duplicates removed**', f"**{report['duplicates_removed']:,} ({report['duplicates_removed'] / raw:.1%})**"),
        ('Clean rows used in the analysis', f"{report['clean_rows']:,}"),
    ]
    return metric_table(rows)

def overall_section(overall: dict) -> str:
    return metric_table([
        ('Mean Salary', usd(overall['mean'])),
        ('Median Salary', usd(overall['median'])),
        ('Standard Deviation', usd(overall['std'])),
        ('Minimum Salary', usd(overall['min'])),
        ('Maximum Salary', usd(overall['max'])),
        ('Skewness', f"{overall['skew']:.2f}"),
    ])

def education_section(edu_stats: pd.DataFrame) -> str:
    display = edu_stats.copy()
    display['count'] = display['count'].astype(int)
    for col in ['mean', 'median', 'std']:
        display[col] = display[col].apply(usd)
    return display.to_markdown()

def experience_section(exp: dict) -> str:
    return metric_table([
        ('Observations (n)', f"{exp['n']:,}"),
        ('Correlation (r)', f"{exp['corr']:.4f}"),
        ('Explanatory Power (R²)', f"{exp['r_squared']:.4f}"),
        ('Annual Gain (Slope)', f"+{usd(exp['slope'])} / year"),
        ('Slope 95% CI', ci(exp['slope_ci_low'], exp['slope_ci_high'], usd)),
        ('Base Salary (Intercept)', usd(exp['intercept'])),
    ])

def model_comparison_section(comparison: pd.DataFrame) -> str:
    display = comparison.copy()
    display['Formula'] = display['Formula'].apply(lambda f: f"`{f}`")
    display['Adj. R²'] = display['Adj. R²'].map(lambda v: f"{v:.3f}")
    return display.to_markdown(index=False)

def education_premium_section(premiums: pd.DataFrame) -> str:
    rows = []
    for level, r in premiums.iterrows():
        rows.append({
            'Education Level': level,
            'Raw gap (no controls)': signed_usd(r['raw_diff']),
            'Adjusted gap ($, model 2)': f"{signed_usd(r['adj_diff'])} {ci(r['adj_diff_ci_low'], r['adj_diff_ci_high'], usd)}",
            'Adjusted premium (%, model 3)': f"{pct(r['adj_pct'])} {ci(r['adj_pct_ci_low'], r['adj_pct_ci_high'], lambda v: f'{v:.1f}%')}",
        })
    return pd.DataFrame(rows).to_markdown(index=False)

def gender_section(gaps: pd.DataFrame) -> str:
    rows = []
    for gender, r in gaps.iterrows():
        rows.append({
            'Gender (vs Female)': gender,
            'n': f"{r['n']:,}",
            'Raw gap': pct(r['raw_pct']),
            'Adjusted gap (model 3)': f"{pct(r['adj_pct'])} {ci(r['adj_pct_ci_low'], r['adj_pct_ci_high'], lambda v: f'{v:.1f}%')}",
        })
    return pd.DataFrame(rows).to_markdown(index=False)

def experience_curve_section(curve: dict) -> str:
    rows = [(f"Year {year} → {year + 1}", pct(value)) for year, value in curve['growth_by_year'].items()]
    rows.append(('Predicted salary peak', f"~{curve['peak_year']:.0f} years of experience"))
    return pd.DataFrame(rows, columns=['Experience', 'Predicted salary growth']).to_markdown(index=False)

# ============================================
# README BUILDER
# ============================================
def generate_readme() -> None:
    # Data quality report is recomputed from the raw file so it always matches the clean CSV
    _, report = clean_salary_data(load_raw_data(RAW_CSV))
    df = pd.read_csv(CLEAN_CSV)

    overall = calculate_overall_stats(df)
    edu_stats = calculate_education_stats(df)
    exp_stats = calculate_experience_stats(df)
    models = fit_models(df)
    comparison = compare_models(models)
    premiums = calculate_education_premiums(df, models)
    gender_gaps = calculate_gender_gaps(df, models)
    curve = calculate_experience_curve(models)

    phd = premiums.loc['PhD']
    masters = premiums.loc["Master's"]
    male = gender_gaps.loc['Male']
    other_n = int(gender_gaps.loc['Other', 'n'])

    readme_content = f"""# Compensation & Career Progression Analysis

[![CI](https://github.com/figueiredods/large-salary-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/figueiredods/large-salary-analysis/actions/workflows/ci.yml)

## 📊 Executive Summary
This project analyzes how **years of experience**, **education level** and **gender** relate to annual salary,
using a cleaned dataset of {report['clean_rows']:,} unique employment records.

Main takeaways:
- **{report['duplicates_removed'] / report['raw_rows']:.0%} of the raw rows are exact duplicates.** They are removed before any statistic is computed; keeping them would inflate the sample size and bias every group average.
- **Experience is the strongest driver**, but its effect is **concave**: predicted salary grows {pct(curve['growth_by_year'][0])} in the first year, {pct(curve['growth_by_year'][10])} around year 10, and flattens out near year {curve['peak_year']:.0f}.
- **Raw education gaps overstate the effect of a degree.** PhD holders earn {usd(phd['raw_diff'])} more than High School graduates on average, but only {usd(phd['adj_diff'])} more once experience and gender are held constant — because PhDs also tend to have more years of experience.
- Holding experience and gender constant, **Master's ({pct(masters['adj_pct'])}) and PhD ({pct(phd['adj_pct'])}) premiums are statistically very similar** (overlapping 95% confidence intervals).
- Men earn {male['raw_pct']:.1f}% more than women in raw terms and **{male['adj_pct']:.1f}% more after controlling for experience and education**.

## ✨ Key Features
- **Data quality pipeline** (`pandas_pipeline.py`): text normalization, education mapping, missing values, salary anomalies and duplicate removal, with a step-by-step report.
- **Statistical modeling** (`extract_stats.py`): descriptive statistics, simple regression with confidence intervals, and multiple OLS regressions with heteroscedasticity-robust (HC3) standard errors.
- **Self-updating README** (`generate_readme.py`): every number below is computed from the data, never typed by hand.
- **Tested & reproducible:** `pytest` suite, `ruff` lint and a GitHub Actions workflow that reruns the whole pipeline and fails if the README is out of date.
- **Tech stack:** Python 3.11+, pandas, NumPy, SciPy, statsmodels, Matplotlib, Seaborn, tabulate, pytest.

## 🗂️ Data Source
[Salary Data](https://www.kaggle.com/datasets/mohithsairamreddy/salary-data) (Kaggle): age, gender, education level, job title, years of experience and annual salary.
See the dataset page for its license and terms of use.

## 📁 Project Architecture
```text
large-salary-analysis/
├── data/
│   ├── Salary_Data.csv            # raw data
│   ├── clean-salary-data.csv      # output of pandas_pipeline.py (used by the analysis)
│   └── cleaned-salary-data.csv    # output of main.py (pure-Python version of the pipeline)
├── scripts/
│   ├── __init__.py
│   ├── config.py                  # shared paths, cleaning rules and category orders
│   ├── run_all.py                 # runs the whole pipeline in order
│   ├── main.py                    # pure-Python cleaning + executive summary (no pandas)
│   ├── pandas_pipeline.py         # vectorized cleaning pipeline
│   ├── extract_stats.py           # descriptive stats and regression models
│   ├── eda_visualizations.py      # charts
│   └── generate_readme.py         # builds this README
├── tests/
│   ├── test_pipeline.py           # cleaning rules (pandas and pure-Python)
│   └── test_stats.py              # regression helpers on synthetic data with known effects
├── visualizations/
│   ├── salary_distribution.png
│   ├── education_vs_salary.png
│   ├── experience_vs_salary.png
│   └── linear_model_residuals.png
├── .github/workflows/ci.yml
├── .gitignore
├── LICENSE
├── Makefile
├── README.md
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## 🧹 Data Quality
{data_quality_section(report)}

Duplicates are detected **after** normalization (e.g. `Bachelor's Degree` → `Bachelor's`), so records that differ only in spelling are also caught.

## 📈 Key Statistical Findings
### Overall Salary Metrics
{overall_section(overall)}

### Education Level Breakdown (unadjusted)
{education_section(edu_stats)}

### Simple Regression: Salary ~ Years of Experience
{experience_section(exp_stats)}

The residual plot below shows a clear curved pattern: the straight line **underestimates** salaries in mid-career and **overestimates** them for very senior profiles. The multiple models below address this.

### Multiple Regression Models
All models use OLS with HC3 robust standard errors. *Age* is excluded because it is highly collinear with experience (r ≈ 0.94).

{model_comparison_section(comparison)}

> Model 3 is fitted on `log(salary)`, so its R² is on the log scale and is not directly comparable with models 1–2. It is used because its coefficients read as **percentage effects** and it captures the concave experience curve.

### Education Premium vs High School
{education_premium_section(premiums)}

*Raw gap* = difference in mean salary. *Adjusted* = same comparison holding experience (and gender) constant. 95% confidence intervals in brackets.

### Gender Gap vs Female
{gender_section(gender_gaps)}

⚠️ The "Other" group has only **{other_n} records**, so its estimate is unreliable and should not be interpreted.

### Experience Curve (model 3)
{experience_curve_section(curve)}

## 🖼️ Visualizations

### 1. Overall Salary Distribution
![Salary Distribution](visualizations/salary_distribution.png)

### 2. Salary by Education Level
![Education VS Salary](visualizations/education_vs_salary.png)

### 3. Salary vs. Years of Experience (linear vs quadratic fit)
![Experience VS Salary](visualizations/experience_vs_salary.png)

### 4. Residuals of the Simple Linear Model
![Linear Model Residuals](visualizations/linear_model_residuals.png)

## ⚠️ Limitations
- **Observational data:** the models describe associations, not causal effects of a degree or of gender.
- **Omitted variables:** job title, industry, company and location are not controlled for and likely explain part of the remaining gaps.
- **Self-reported, cross-sectional data** with no collection date, so inflation and time effects cannot be assessed.

## 🚀 How to Run
1. Clone the repository and install the dependencies:
    ```bash
    make install
    ```
2. Run the whole pipeline (clean → charts → statistics → README → lint → tests):
    ```bash
    make all
    ```

Individual steps are also available: `make clean-data`, `make charts`, `make readme`, `make test` and `make lint`.
Without `make`, run `python scripts/run_all.py` followed by `pytest`.
"""

    README_PATH.write_text(readme_content.strip() + "\n", encoding='utf-8')
    print("\n✅ README.md generated successfully!")

if __name__ == '__main__':
    generate_readme()
