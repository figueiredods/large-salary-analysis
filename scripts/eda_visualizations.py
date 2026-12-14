# ============================================
# IMPORTS & PATH SETUP
# ============================================
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.ticker import StrMethodFormatter

from config import CLEAN_CSV, OUTPUT_DIR, EDUCATION_ORDER

DOLLAR_FORMAT = StrMethodFormatter('${x:,.0f}')


# ============================================
# CONSTANTS & CATEGORY ORDER
# ============================================

# ============================================
# LOAD & AUDIT
# ============================================
def load_and_audit(data_path: Path | str) -> pd.DataFrame:
    df_clean = pd.read_csv(data_path)
    df_clean.info()

    print("\n--- Education Level Categories ---")
    print(df_clean['Education Level'].value_counts())
    print("\n--- Gender Categories ---")
    print(df_clean['Gender'].value_counts())
    return df_clean

# ============================================
# PLOTS & CHARTS
# ============================================
def plot_salary_distribution(data: pd.DataFrame) -> None:
    mean_val, median_val = data['Salary'].agg(['mean', 'median'])

    plt.figure(figsize=(10, 6))
    sns.histplot(data['Salary'], kde=True)

    plt.axvline(mean_val, color='red', linestyle='--', label=f'Mean: ${mean_val:,.2f}')
    plt.axvline(median_val, color='green', linestyle='-', label=f'Median: ${median_val:,.2f}')
    plt.title(f"Salary Distribution & Central Tendency (n = {len(data):,})")
    plt.xlabel("Annual Salary ($USD)")
    plt.gca().xaxis.set_major_formatter(DOLLAR_FORMAT)
    plt.ylabel("Employee Frequency")
    plt.legend()
    plt.grid(axis='y', linestyle='-.', alpha=0.5)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'salary_distribution.png', dpi=300)
    plt.close()

def plot_education_vs_salary(data: pd.DataFrame) -> None:
    counts = data['Education Level'].value_counts()

    plt.figure(figsize=(10, 6))
    ax = sns.boxplot(data=data, x='Education Level', y='Salary', order=EDUCATION_ORDER,
                     palette='Blues', hue='Education Level', hue_order=EDUCATION_ORDER, legend=False)
    # Show group size under each category
    ax.set_xticks(range(len(EDUCATION_ORDER)))
    ax.set_xticklabels([f"{level}\n(n = {counts.get(level, 0):,})" for level in EDUCATION_ORDER])

    plt.title("Compensation Progression by Academic Credentials (unadjusted)")
    plt.xlabel("Education Level")
    plt.ylabel("Annual Salary ($USD)")
    ax.yaxis.set_major_formatter(DOLLAR_FORMAT)
    plt.grid(axis='y', linestyle='-.', alpha=0.5)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'education_vs_salary.png', dpi=300)
    plt.close()

def plot_experience_vs_salary(data: pd.DataFrame) -> None:
    """Scatter with a linear fit and a quadratic fit, to make the concave salary curve visible."""
    plt.figure(figsize=(10, 6))
    sns.regplot(data=data, x='Years of Experience', y='Salary', scatter_kws={'alpha': 0.25},
                line_kws={'color': 'red', 'alpha': 0.7})
    sns.regplot(data=data, x='Years of Experience', y='Salary', order=2, scatter=False,
                line_kws={'color': 'black', 'linestyle': '--'})

    plt.title("Compensation Progression over Years of Experience")
    plt.xlabel("Years of Experience")
    plt.ylabel("Annual Salary ($USD)")
    plt.gca().yaxis.set_major_formatter(DOLLAR_FORMAT)
    plt.legend(handles=[Line2D([], [], color='red', label='Linear fit'),
                        Line2D([], [], color='black', linestyle='--', label='Quadratic fit')])
    plt.grid(linestyle='-.', alpha=0.5)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'experience_vs_salary.png', dpi=300)
    plt.close()

def plot_linear_residuals(data: pd.DataFrame) -> None:
    """Residuals of Salary ~ Experience: a curved LOWESS line and a widening spread reveal the linear model's limits."""
    plt.figure(figsize=(10, 6))
    sns.residplot(data=data, x='Years of Experience', y='Salary', lowess=True,
                  scatter_kws={'alpha': 0.25}, line_kws={'color': 'red', 'label': 'LOWESS trend'})
    plt.axhline(0, color='black', linewidth=0.8)

    plt.title("Residuals of the Simple Linear Model (Salary ~ Experience)")
    plt.xlabel("Years of Experience")
    plt.ylabel("Residual ($USD)")
    plt.gca().yaxis.set_major_formatter(DOLLAR_FORMAT)
    plt.legend()
    plt.grid(linestyle='-.', alpha=0.5)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'linear_model_residuals.png', dpi=300)
    plt.close()

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df_clean = load_and_audit(CLEAN_CSV)
    plot_salary_distribution(df_clean)
    plot_education_vs_salary(df_clean)
    plot_experience_vs_salary(df_clean)
    plot_linear_residuals(df_clean)

# ============================================
# MAIN EXECUTION
# ============================================
if __name__ == '__main__':
    main()
