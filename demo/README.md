# Interactive Walkthrough & Synthetic Demo

This guide walks through the end-to-end operator workflow of the **Industrial Plant Anomaly Detection Platform** and shows how to run the sanitized sample code locally using synthetic telemetry data.

---

## 1. Visual Workflow Walkthrough

### Step 1 — Multi-Unit Telemetry Ingestion
Operators import one or more plant trend archives (`.s3db`, `.sqlite`, `.sql`, `.csv`, `.xlsx`) manually or via automated folder monitoring. Each imported unit appears in the searchable left sidebar for instant switching.

![Dashboard Overview](../screenshots/01-dashboard-overview.png)

### Step 2 — Positive-Only Sensor Baseline Inspection
Before running anomaly detection, operators can inspect calculated baseline means across all active sensor channels (`IW1`–`IW42`). Zero and negative standby readings are excluded automatically so plant downtime does not distort operating averages.

![Calculated Sensor Means](../screenshots/02-sensor-means-analysis.png)

### Step 3 — Dual-Mode Threshold Configuration
Users configure either:
- **Percentage Thresholds (`Prozentuale Schwellenwerte`)**: Per-sensor symmetric deviation bounds around the positive mean (default `25.0%`), saved persistently to JSON.
- **Low/High Thresholds (`Niedrig/Hoch Schwellenwerte`)**: Absolute physical limits for fleet-wide multi-unit batch audits and Excel reporting.

![Threshold Configuration Dialog](../screenshots/03-threshold-configuration.png)

### Step 4 — Anomaly Detection, Temporal Clustering & Zoom Inspection
Background worker threads compute threshold violations, group consecutive anomalies within a 2-hour window into **Anomaly Clusters**, and render side-by-side overview and `±1h` zoomed plots. From this view, engineers can also select specific channels for dual Y-axis overlay analysis or export a multi-page **Landscape A4 PDF Report**.

![Anomaly Detection and Cluster Zoom Plots](../screenshots/04-anomaly-detection-plots.png)

---

## 2. Running the Local Synthetic Demo

Because production plant logs are confidential, [`generate_synthetic_telemetry.py`](./generate_synthetic_telemetry.py) creates a realistic 24-hour SQLite (`.s3db`) telemetry archive with simulated thermal, pressure, and valve channels plus injected anomaly episodes and a brief standby period.

### Prerequisites
```bash
pip install pandas numpy matplotlib openpyxl
```

### Run the End-to-End Demo Pipeline
```bash
# 1. Generate synthetic 24-hour plant telemetry (.s3db)
python demo/generate_synthetic_telemetry.py --output demo/sample_plant_trend.s3db

# 2. Export all SQLite tables to Excel (.xlsx)
python sample-code/s3db_to_excel.py demo/sample_plant_trend.s3db demo/sample_plant_trend.xlsx

# 3. Run anomaly detection & temporal clustering (outputs PNG overview + zoom plots)
python sample-code/anomaly_detection_engine.py demo/sample_plant_trend.s3db --output-dir demo/output_plots

# 4. Compare high-scale temperature and low-scale pressure on dual Y-axes
python sample-code/dual_axis_comparison.py demo/sample_plant_trend.s3db --sensors S01_SteamOutletTemp S02_ExhaustInletTemp S03_SteamPressure --output demo/dual_axis_comparison.png
```
