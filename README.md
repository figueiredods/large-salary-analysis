# Compensation & Career Progression Analysis

[![CI](https://github.com/figueiredods/large-salary-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/figueiredods/large-salary-analysis/actions/workflows/ci.yml)

## 📊 Executive Summary
This project analyzes how **years of experience**, **education level** and **gender** relate to annual salary,
using a cleaned dataset of 1,782 unique employment records.

Main takeaways:
- **73% of the raw rows are exact duplicates.** They are removed before any statistic is computed; keeping them would inflate the sample size and bias every group average.
- **Experience is the strongest driver**, but its effect is **concave**: predicted salary grows +12.6% in the first year, +6.7% around year 10, and flattens out near year 22.
- **Raw education gaps overstate the effect of a degree.** PhD holders earn $115,978 more than High School graduates on average, but only $53,954 more once experience and gender are held constant — because PhDs also tend to have more years of experience.
- Holding experience and gender constant, **Master's (+70.9%) and PhD (+73.5%) premiums are statistically very similar** (overlapping 95% confidence intervals).
- Men earn 9.9% more than women in raw terms and **5.8% more after controlling for experience and education**.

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
| Metric                          | Value             |
|:--------------------------------|:------------------|
| Raw rows                        | 6,704             |
| Missing values removed          | 6 (0.1%)          |
| Salary below $10,000 removed    | 4 (0.1%)          |
| **Exact duplicates removed**    | **4,912 (73.3%)** |
| Clean rows used in the analysis | 1,782             |

Duplicates are detected **after** normalization (e.g. `Bachelor's Degree` → `Bachelor's`), so records that differ only in spelling are also caught.

## 📈 Key Statistical Findings
### Overall Salary Metrics
| Metric             | Value    |
|:-------------------|:---------|
| Mean Salary        | $113,473 |
| Median Salary      | $110,354 |
| Standard Deviation | $51,370  |
| Minimum Salary     | $25,000  |
| Maximum Salary     | $250,000 |
| Skewness           | 0.09     |

### Education Level Breakdown (unadjusted)
| Education Level   |   count | mean     | median   | std     |
|:------------------|--------:|:---------|:---------|:--------|
| High School       |     110 | $45,436  | $35,000  | $29,785 |
| Bachelor's        |     764 | $91,555  | $80,000  | $43,637 |
| Master's          |     568 | $127,433 | $127,131 | $40,476 |
| PhD               |     340 | $161,414 | $170,000 | $36,553 |

### Simple Regression: Salary ~ Years of Experience
| Metric                  | Value            |
|:------------------------|:-----------------|
| Observations (n)        | 1,782            |
| Correlation (r)         | 0.8189           |
| Explanatory Power (R²)  | 0.6706           |
| Annual Gain (Slope)     | +$6,146 / year   |
| Slope 95% CI            | [$5,946, $6,347] |
| Base Salary (Intercept) | $57,079          |

The residual plot below shows a clear curved pattern: the straight line **underestimates** salaries in mid-career and **overestimates** them for very senior profiles. The multiple models below address this.

### Multiple Regression Models
All models use OLS with HC3 robust standard errors. *Age* is excluded because it is highly collinear with experience (r ≈ 0.94).

| Model                  | Formula                                                 |   Adj. R² |    n |
|:-----------------------|:--------------------------------------------------------|----------:|-----:|
| simple_linear          | `salary ~ exp`                                          |     0.67  | 1782 |
| multiple_linear        | `salary ~ exp + C(edu) + C(gender)`                     |     0.728 | 1782 |
| multiple_log_quadratic | `np.log(salary) ~ exp + I(exp**2) + C(edu) + C(gender)` |     0.784 | 1782 |

> Model 3 is fitted on `log(salary)`, so its R² is on the log scale and is not directly comparable with models 1–2. It is used because its coefficients read as **percentage effects** and it captures the concave experience curve.

### Education Premium vs High School
| Education Level   | Raw gap (no controls)   | Adjusted gap ($, model 2)   | Adjusted premium (%, model 3)   |
|:------------------|:------------------------|:----------------------------|:--------------------------------|
| Bachelor's        | +$46,120                | +$28,064 [$25,172, $30,956] | +50.9% [43.4%, 58.8%]           |
| Master's          | +$81,997                | +$44,858 [$41,317, $48,399] | +70.9% [61.5%, 80.8%]           |
| PhD               | +$115,978               | +$53,954 [$49,342, $58,565] | +73.5% [62.8%, 84.8%]           |

*Raw gap* = difference in mean salary. *Adjusted* = same comparison holding experience (and gender) constant. 95% confidence intervals in brackets.

### Gender Gap vs Female
| Gender (vs Female)   |   n | Raw gap   | Adjusted gap (model 3)   |
|:---------------------|----:|:----------|:-------------------------|
| Male                 | 964 | +9.9%     | +5.8% [3.3%, 8.4%]       |
| Other                |   7 | +16.9%    | +60.9% [34.3%, 92.7%]    |

⚠️ The "Other" group has only **7 records**, so its estimate is unreliable and should not be interpreted.

### Experience Curve (model 3)
| Experience            | Predicted salary growth   |
|:----------------------|:--------------------------|
| Year 0 → 1            | +12.6%                    |
| Year 5 → 6            | +9.6%                     |
| Year 10 → 11          | +6.7%                     |
| Year 20 → 21          | +1.1%                     |
| Predicted salary peak | ~22 years of experience   |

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
