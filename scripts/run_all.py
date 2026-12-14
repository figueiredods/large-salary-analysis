"""Runs the full pipeline in order: clean -> pure-Python summary -> charts -> stats & README."""
import eda_visualizations
import generate_readme
import main as pure_python_pipeline
import pandas_pipeline


def run_all() -> None:
    pandas_pipeline.main()
    pure_python_pipeline.main()
    eda_visualizations.main()
    generate_readme.generate_readme()


if __name__ == '__main__':
    run_all()
