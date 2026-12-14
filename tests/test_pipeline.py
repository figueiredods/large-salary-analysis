import pandas as pd

from main import clean_row, split_records
from pandas_pipeline import clean_salary_data


def raw_frame(rows):
    cols = ['Age', 'Gender', 'Education Level', 'Job Title', 'Years of Experience', 'Salary']
    return pd.DataFrame(rows, columns=cols)


def test_education_is_normalized():
    df = raw_frame([
        [30, 'Male', "Bachelor's Degree", 'Data Analyst', 3, 60000],
        [31, 'Female', 'phD', 'Data Scientist', 4, 90000],
        [32, 'Male', "master's", 'Engineer', 5, 80000],
    ])
    clean, _ = clean_salary_data(df)
    assert list(clean['Education Level']) == ["Bachelor's", 'PhD', "Master's"]


def test_duplicates_are_removed_after_normalization():
    df = raw_frame([
        [30, 'Male', "Bachelor's Degree", 'Data Analyst', 3, 60000],
        [30, 'Male', "Bachelor's", 'Data Analyst', 3, 60000],
        [30, ' male ', "Bachelor's", 'data analyst', 3, 60000],
    ])
    clean, report = clean_salary_data(df)
    assert len(clean) == 1
    assert report['duplicates_removed'] == 2


def test_missing_and_low_salary_rows_are_dropped():
    df = raw_frame([
        [30, 'Male', None, 'Data Analyst', 3, 60000],
        [30, 'Male', 'PhD', 'Data Analyst', 3, 350],
        [30, 'Male', 'PhD', 'Data Analyst', 3, 60000],
    ])
    clean, report = clean_salary_data(df)
    assert len(clean) == 1
    assert report['missing_removed'] == 1
    assert report['low_salary_removed'] == 1
    assert sum(v for k, v in report.items() if k.endswith('_removed')) + report['clean_rows'] == report['raw_rows']


def test_age_is_exported_as_integer():
    df = raw_frame([[30.0, 'Male', 'PhD', 'Data Analyst', 3, 60000]])
    clean, _ = clean_salary_data(df)
    assert pd.api.types.is_integer_dtype(clean['Age'])


def row(**overrides):
    base = {'Age': '30', 'Gender': 'Male', 'Education Level': "Master's Degree",
            'Job Title': 'data scientist', 'Years of Experience': '4', 'Salary': '90000'}
    return {**base, **overrides}


def test_pure_python_clean_row():
    cleaned = clean_row(row())
    assert cleaned['Education Level'] == "Master's"
    assert cleaned['Job Title'] == 'Data Scientist'
    assert clean_row(row(**{'Education Level': ''})) is None
    assert clean_row(row(Salary='500')) is None
    assert clean_row(row(Age='')) is None


def test_pure_python_split_records_counts_duplicates():
    rows = [row(), row(**{'Education Level': "Master's"}), row(Salary='')]
    raw, cleaned, dirt, dupes = split_records(rows)
    assert (len(raw), len(cleaned), len(dirt), len(dupes)) == (3, 1, 1, 1)
