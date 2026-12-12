# Reproducing the Excel export

Run `python simulation/generate_data.py` to reproduce the **full simulation CSVs** with Python standard library only. The eight analyst-facing CSVs in `data/raw/csv/` are column projections of those source CSVs as defined in `docs/DATA_DICTIONARY.md`. The reference KPI files are calculated from the full simulation events.

`make_workbook.py` is the Excel export helper (requires the separate `artifact_tool` Python package). Run it from anywhere after `data/raw/csv/` exists: `python simulation/reproduction_helpers/make_workbook.py`. The Python simulator itself has no third-party dependency.

`simulation_parameters.json` is a documentation snapshot; edits to it alone do not change generator behavior.
