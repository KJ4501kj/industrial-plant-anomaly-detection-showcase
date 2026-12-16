# Industrial Plant Anomaly Detection Platform (AWN Telemetry Suite)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-Tkinter%20%2F%20TTK-0078D4)](https://docs.python.org/3/library/tkinter.html)
[![Data](https://img.shields.io/badge/Analytics-Pandas%20%7C%20NumPy-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Visualization](https://img.shields.io/badge/Plots-Matplotlib%20%7C%20PIL-11557C)](https://matplotlib.org/)
[![Reports](https://img.shields.io/badge/Exports-ReportLab%20PDF%20%7C%20OpenPyXL-217346)](https://www.reportlab.com/)
[![Database](https://img.shields.io/badge/Storage-SQLite%20%2F%20S3DB-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)

> **Enterprise Project Showcase:** This public repository documents the architecture, user interface, technical design, and sanitized core algorithms of a production desktop analytics tool developed for industrial Waste Heat Recovery (*Abwärmenutzung* / AWN) plant monitoring. Proprietary business logic, internal assets, and live plant datasets are excluded for confidentiality.

---

## Overview

Industrial waste heat recovery units generate high-frequency time-series telemetry across **40+ physical sensors**—tracking exhaust inlet/outlet temperatures, steam pressure, feedwater levels, expander oil pressure, and generator output—often exceeding **50,000 rows per unit per day**.

Manually inspecting raw `.s3db` SQLite logs or spreadsheets to spot thermal spikes, pressure drops, or sensor drift is slow and error-prone. This desktop platform provides plant engineers with an **offline, multithreaded analytics workspace** that ingests raw telemetry, filters out planned standby downtime, isolates anomaly episodes into zoomed time clusters, and exports executive-ready PDF and Excel reports in seconds.

---

## Key Features

- **Multi-Format Telemetry Ingestion**: Reads `.s3db`, `.sqlite`, `.sql` dumps, `.csv`, and `.xlsx`/`.xls` files with automatic European/German locale handling (`,` decimal and `.` thousands separators) and flexible datetime indexing.
- **Automated Folder Monitoring**: Background watcher thread (`threading.Event`) scans configured directories for newly exported plant logs and auto-loads them into the workspace.
- **Positive-Only Baseline Mean Calculation**: Computes normal operating baselines strictly from positive values (`> 0`) so planned shutdowns and standby zeros do not distort sensor averages.
- **Dual-Mode Anomaly Detection**:
  - **Percentage Deviation Mode**: Configurable per-sensor `±X%` bounds around the positive mean (persisted in JSON), ignoring exact-zero standby readings to eliminate false positives.
  - **Fleet-Wide Low/High Audit Mode**: Evaluates absolute physical `[Low, High]` limits across all loaded plant units simultaneously and exports a chunked multi-sheet Excel audit workbook with an executive summary.
- **Temporal Anomaly Clustering & Auto-Zoom**: Groups consecutive anomalies within a **2-hour gap threshold** into discrete episodes and automatically renders `±1 hour` zoomed subplots alongside each sensor's full-day overview.
- **Interactive Dual Y-Axis Comparative Overlay**: Lets engineers overlay multiple sensors with vastly different physical scales (e.g., `°C` vs. `bar`) using memoized Y2-axis routing and a deterministic 42-color sensor palette.
- **One-Click Engineering Reports**: Exports cached overview and 2-up zoomed cluster plots into formatted **Landscape A4 PDF reports** (`ReportLab`) and multi-sheet **Excel workbooks** (`OpenPyXL`).
- **Runtime Localization (i18n)**: Supports live UI language switching (German / English) without restarting.

---

## Application Screenshots

### 1. Multi-Unit Dashboard & File Management
Searchable sidebar displaying imported plant `.s3db` trend archives with one-click switching and cached plot views.

![Dashboard Overview](screenshots/01-dashboard-overview.png)

### 2. Positive-Only Sensor Baseline Means
Inspects calculated operating averages across all active channels (`IW1`–`IW42`) while automatically excluding zero and negative standby values.

![Calculated Sensor Means](screenshots/02-sensor-means-analysis.png)

### 3. Dual-Mode Threshold Configuration
Tabbed dialog for configuring per-sensor **Percentage Thresholds** and absolute **Low/High Limits** with persistent JSON storage and one-click reset.

![Threshold Configuration](screenshots/03-threshold-configuration.png)

### 4. Anomaly Detection & Automated Cluster Zooms
Side-by-side full-day sensor overview (with mean, `±%` bounds, and red anomaly markers) paired with automatically isolated `±1h` zoomed cluster views.

![Anomaly Detection Plots](screenshots/04-anomaly-detection-plots.png)

---

## Architecture Summary

The application decouples heavy data parsing and headless Matplotlib (`Agg`) rendering onto background worker threads, marshaling in-memory PNG buffers (`io.BytesIO`) back to the Tkinter UI thread via `after(0, ...)` to keep the desktop interface responsive.

```mermaid
flowchart LR
    A["Plant Logs (.s3db / .csv / .xlsx)"] --> B["Locale-Resilient ETL & Channel Pruning"]
    B --> C["Background Worker Thread"]
    C --> D["Positive-Only Mean & Threshold Masking"]
    D --> E["2h Temporal Clustering & ±1h Zoom"]
    E --> F["Matplotlib Agg -> BytesIO Buffers"]
    F --> G["Tkinter Scrollable Gallery & Cache"]
    F --> H["ReportLab Landscape A4 PDF"]
    D --> I["OpenPyXL Multi-Sheet Excel Audit"]
```

For full component diagrams, threading sequences, and edge-case handling, see [`architecture/system-architecture.md`](architecture/system-architecture.md).

---

## Repository Structure

```text
.
├── README.md                              # Project overview, features, and screenshots
├── tech-stack.md                          # Detailed technology stack & engineering trade-offs
├── architecture/
│   └── system-architecture.md             # System design, ETL pipeline, and concurrency model
├── demo/
│   ├── README.md                          # Step-by-step UI walkthrough & local demo guide
│   └── generate_synthetic_telemetry.py    # Synthetic .s3db plant telemetry generator
├── sample-code/
│   ├── README.md                          # Guide to sanitized code modules
│   ├── anomaly_detection_engine.py        # Core thresholding, 2h clustering & Agg plot rendering
│   ├── dual_axis_comparison.py            # Memoized dual Y-axis multi-sensor overlay
│   └── s3db_to_excel.py                   # Standalone SQLite/S3DB-to-Excel converter CLI
└── screenshots/
    ├── 01-dashboard-overview.png
    ├── 02-sensor-means-analysis.png
    ├── 03-threshold-configuration.png
    └── 04-anomaly-detection-plots.png
```

---

## Try the Sanitized Sample Code

You can run the core anomaly detection, dual-axis overlay, and `.s3db` converter locally using synthetic plant telemetry:

```bash
pip install pandas numpy matplotlib openpyxl

# 1. Generate a synthetic 24-hour .s3db plant telemetry archive
python demo/generate_synthetic_telemetry.py --output demo/sample_plant_trend.s3db

# 2. Convert the SQLite archive to an Excel workbook
python sample-code/s3db_to_excel.py demo/sample_plant_trend.s3db demo/sample_plant_trend.xlsx

# 3. Run anomaly detection & temporal clustering (generates overview + cluster zoom PNGs)
python sample-code/anomaly_detection_engine.py demo/sample_plant_trend.s3db --output-dir demo/output_plots

# 4. Generate a dual Y-axis multi-sensor comparison plot
python sample-code/dual_axis_comparison.py demo/sample_plant_trend.s3db \
  --sensors S01_SteamOutletTemp S02_ExhaustInletTemp S03_SteamPressure \
  --output demo/dual_axis_comparison.png
```

---

## Technology Stack

- **Language & GUI**: Python 3.10+, Tkinter / TTK
- **Data & Numerics**: Pandas, NumPy, SQLite3
- **Visualization**: Matplotlib (`Agg` & `TkAgg`), Pillow (PIL)
- **Reporting**: ReportLab (PDF), OpenPyXL (Excel)

See [`tech-stack.md`](tech-stack.md) for the full breakdown and rationale behind each choice.
