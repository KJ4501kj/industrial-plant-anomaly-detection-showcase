# Sample Code (Sanitized Excerpts)

This directory contains **sanitized, self-contained excerpts** representing the core engineering components of the Industrial Plant Anomaly Detection Platform. Full proprietary source code, company-specific assets, and production plant databases are omitted for confidentiality.

## Included Modules

| File | Description |
| :--- | :--- |
| [`s3db_to_excel.py`](./s3db_to_excel.py) | Standalone utility that inspects an `.s3db` / SQLite industrial telemetry database and exports all tables into a multi-sheet Excel (`.xlsx`) workbook. |
| [`anomaly_detection_engine.py`](./anomaly_detection_engine.py) | Core detection algorithm featuring positive-only baseline mean calculation, symmetric percentage thresholding (with zero/idle-state exclusion), 2-hour temporal anomaly clustering, and headless Matplotlib (`Agg`) main + zoomed plot rendering. |
| [`dual_axis_comparison.py`](./dual_axis_comparison.py) | Multi-sensor overlay utility demonstrating deterministic sensor color mapping and memoized secondary Y-axis (`twinx`) routing for comparing sensors with disparate physical scales (e.g., °C vs. bar). |

## Quick Test with Synthetic Data

You can run these modules end-to-end using the synthetic telemetry generator in [`../demo/generate_synthetic_telemetry.py`](../demo/generate_synthetic_telemetry.py):

```bash
# 1. Generate a synthetic SQLite (.s3db) plant telemetry file
python demo/generate_synthetic_telemetry.py --output demo/sample_plant_trend.s3db

# 2. Convert the .s3db archive into an Excel workbook
python sample-code/s3db_to_excel.py demo/sample_plant_trend.s3db demo/sample_plant_trend.xlsx

# 3. Run the anomaly detection engine and save overview + cluster zoom plots
python sample-code/anomaly_detection_engine.py demo/sample_plant_trend.s3db --output-dir demo/output_plots

# 4. Generate a dual Y-axis multi-sensor comparison plot
python sample-code/dual_axis_comparison.py demo/sample_plant_trend.s3db --sensors S01 S02 S03 --output demo/comparison.png
```
