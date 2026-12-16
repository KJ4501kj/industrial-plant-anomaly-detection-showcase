# Technology Stack & Engineering Decisions

This document details the core technologies, libraries, data formats, and architectural patterns used to build the **Industrial Plant Anomaly Detection Platform**.

---

## Core Runtime & Language

| Technology | Role | Why It Was Chosen |
| :--- | :--- | :--- |
| **Python 3.10+** | Primary language | Rich ecosystem for time-series analytics, native SQLite support, and rapid desktop tooling for engineering teams. |
| **Tkinter / TTK** | Desktop GUI framework | Zero external binary runtime dependencies, native Windows styling (`Segoe UI`), and reliable offline deployment in air-gapped industrial environments. |

---

## Data Ingestion & Time-Series Analytics

| Library | Role | Key Usage |
| :--- | :--- | :--- |
| **Pandas** | Time-series manipulation & ETL | Datetime indexing (`DateTime`, `Timestamp`, `Zeitstempel`), European/German locale parsing (`,` decimal / `.` thousands), empty/zero channel pruning, and positive-only baseline aggregation. |
| **NumPy** | Vectorized numerical computing | Fast boolean masking across 50,000+ rows per file and 40+ sensor channels for threshold evaluation. |
| **SQLite3** *(stdlib)* | Telemetry archive reader | Direct querying of industrial `.s3db` / `.sqlite` trend databases (`IWArchiv` table) and in-memory execution of `.sql` dumps without requiring an external database server. |

---

## Visualization & Interactive Analysis

| Library | Role | Key Usage |
| :--- | :--- | :--- |
| **Matplotlib** | Scientific plotting engine | Headless `Agg` backend for thread-safe PNG rendering of overview + zoomed cluster charts, and `FigureCanvasTkAgg` + `NavigationToolbar2Tk` for interactive pan/zoom dual Y-axis (`twinx`) overlays. |
| **Pillow (PIL)** | Image handling & scaling | Converting in-memory `io.BytesIO` PNG plot buffers to `ImageTk.PhotoImage` for the scrollable UI gallery and high-DPI scaling for PDF embedding. |

---

## Reporting & Export

| Library | Role | Key Usage |
| :--- | :--- | :--- |
| **ReportLab** | Automated PDF generation | Compiles per-sensor main overview charts and 2-up zoomed anomaly cluster grids into formatted **Landscape A4** PDF engineering reports with automatic page breaks. |
| **OpenPyXL** | Multi-sheet Excel export | Generates in-memory `.xlsx` audit workbooks for fleet-wide Low/High threshold checks, including automatic row chunking for sheets exceeding Excel's 1,048,575-row limit and formatted executive summary sheets. |

---

## Concurrency, Configuration & Localization

| Mechanism | Role | Key Usage |
| :--- | :--- | :--- |
| **`threading` + `threading.Event`** | Non-blocking execution | Offloads file parsing, anomaly detection, Matplotlib rendering, Excel workbook generation, and background folder monitoring off the main UI thread. |
| **JSON Persistence** | Local configuration storage | Persists per-sensor percentage thresholds (`user_thresholds.json`), absolute Low/High limits (`user_low_high_thresholds.json`), and monitored auto-load directories (`monitored_folders.json`). |
| **Custom `LanguageManager`** | Runtime internationalization (i18n) | Supports live UI switching (e.g., German / English) across menus, buttons, dialogs, and status indicators without restarting the application. |
| **In-Memory Plot Caching** | UI responsiveness | Caches generated overview and cluster-zoom plot buffers per loaded plant file so switching between units in the sidebar is instantaneous. |
