"""Centralized paths and constants shared by every script."""
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / 'data'
OUTPUT_DIR = BASE_DIR / 'visualizations'
README_PATH = BASE_DIR / 'README.md'

RAW_CSV = DATA_PATH / 'Salary_Data.csv'
CLEAN_CSV = DATA_PATH / 'clean-salary-data.csv'           # pandas_pipeline.py output (used by the analysis)
PURE_PYTHON_CSV = DATA_PATH / 'cleaned-salary-data.csv'   # main.py output

# Cleaning rules
SALARY_THRESHOLD = 10_000.0
EDUCATION_MAP = {
    "high school": "High School",
    "bachelor's": "Bachelor's",
    "bachelor's degree": "Bachelor's",
    "master's": "Master's",
    "master's degree": "Master's",
    "phd": "PhD",
}

# Display / reference orders
EDUCATION_ORDER = ["High School", "Bachelor's", "Master's", "PhD"]
GENDER_ORDER = ['Female', 'Male', 'Other']
