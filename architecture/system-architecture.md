# System Architecture

This document outlines the software architecture, data processing pipeline, concurrency model, and key engineering design decisions behind the **Industrial Plant Anomaly Detection Platform** (Abwärmenutzung / Waste Heat Recovery Telemetry Suite).

---

## 1. High-Level Component Architecture

The application is structured as a modular, multithreaded desktop analytics platform designed for high-frequency industrial sensor telemetry (40+ channels per plant unit, 50,000+ rows per daily log).

```mermaid
flowchart TB
    subgraph Sources["Data Sources"]
        S1["SQLite / S3DB Plant Logs (.s3db, .sqlite)"]
        S2["SQL Dumps (.sql)"]
        S3["Tabular Exports (.csv, .xlsx, .xls)"]
        S4["Monitored Network / Local Folders"]
    end

    subgraph Ingestion["Ingestion & Normalization Layer"]
        FW["Folder Watcher Thread"]
        LP["Locale-Resilient Parser (DE/EN decimals, DateTime indexing)"]
        CL["Channel Cleaner (Zero & Null Column Pruning)"]
    end

    subgraph Core["Analytics & Detection Engine"]
        MC["Positive-Only Mean Calculator"]
        AD1["Mode 1: Relative Percentage Thresholding"]
        AD2["Mode 2: Batch Low/High Absolute Thresholding"]
        TC["Temporal Anomaly Clustering (2h Gap Heuristic)"]
        DA["Interactive Dual-Axis Multi-Sensor Overlay"]
    end

    subgraph Rendering["Headless Rendering & Export"]
        MP["Matplotlib Agg Worker (Main + Zoom Plots)"]
        PDF["ReportLab Landscape A4 PDF Builder"]
        XLS["OpenPyXL Chunked Multi-Sheet Excel Builder"]
    end

    subgraph UI["Tkinter / TTK Desktop Interface"]
        NAV["Plant File Sidebar & Search"]
        CFG["Persistent JSON Config Manager"]
        I18N["Runtime Localization (DE / EN)"]
        VIEW["Scrollable Plot Gallery & Cache"]
    end

    S1 & S2 & S3 --> LP
    S4 --> FW --> LP
    LP --> CL --> Core
    Core --> MP --> VIEW
    MP --> PDF
    AD2 --> XLS
    UI <--> Core
    CFG <--> AD1 & AD2 & FW
    I18N --> UI
```

---

## 2. Data Ingestion & Normalization Pipeline

Industrial telemetry exports frequently vary in file format, decimal formatting, and timestamp structure depending on the PLC or SCADA system version. The ingestion pipeline normalizes all inputs into a uniform, time-indexed `pandas.DataFrame`:

1. **Multi-Format Readers**:
   - **SQLite / S3DB**: Connects directly via `sqlite3`, inspects `sqlite_master`, and prioritizes the `IWArchiv` archive table (falling back to the primary table).
   - **SQL Scripts**: Executes DDL/DML scripts inside an ephemeral `:memory:` SQLite instance and extracts the resulting table.
   - **Excel & CSV**: Automatically detects European/German number formatting (`,` decimal separator, `.` thousands separator) and falls back cleanly when standard parsing produces object columns.
2. **Timestamp Indexing**:
   - Automatically detects `DateTime`, `Timestamp`, or `Zeitstempel` columns, or merges split `Date` + `Time` columns into a sorted `pd.DatetimeIndex`.
3. **Signal Pruning**:
   - Drops completely null or permanently zeroed sensor channels to reduce memory footprint and eliminate visual noise during analysis.

---

## 3. Concurrency & UI Responsiveness Model

Rendering dozens of high-resolution Matplotlib figures across 50,000+ timestamped points on the UI thread would freeze a desktop application. The platform decouples heavy computation and rendering from the Tkinter event loop:

```mermaid
sequenceDiagram
    participant User
    participant MainUI as Tkinter Main Thread
    participant Worker as Background Worker Thread
    participant MPL as Matplotlib (Agg Backend)

    User->>MainUI: Click "Apply & Start Detection"
    MainUI->>MainUI: Lock action controls & initialize progress bar
    MainUI->>Worker: Spawn daemon thread (screen_w, active DataFrame)
    Worker->>Worker: Compute positive-only means & threshold masks
    Worker->>Worker: Group anomalies into 2-hour temporal clusters
    loop For each sensor channel
        Worker->>MPL: Render main overview figure to io.BytesIO
        loop For each anomaly cluster
            Worker->>MPL: Render ±1h zoomed cluster figure to io.BytesIO
        end
        Worker->>MPL: Explicitly close figures (prevent memory leaks)
        Worker->>MainUI: self.after(0, update_progress)
    end
    Worker->>MainUI: self.after(0, display_plot_images, buffers)
    MainUI->>MainUI: Cache plots per file & unlock UI controls
```

### Key Concurrency Safeguards
- **Thread-Safe Backend Switching**: Worker threads switch Matplotlib to the headless `Agg` backend and serialize plots directly into in-memory `io.BytesIO` PNG buffers.
- **Main-Thread UI Marshaling**: All widget updates, status bar messages, progress bar increments, and dialog prompts are marshaled back to the Tkinter event loop via `self.after(0, ...)`.
- **Graceful Shutdown**: Background folder monitoring uses a `threading.Event` flag (`monitoring_active`) coordinated with the `WM_DELETE_WINDOW` protocol handler.

---

## 4. Dual-Mode Anomaly Detection Engine

### Mode 1: Relative Percentage Deviation (Single-Plant Deep Dive)
Designed to handle industrial units that cycle on and off without letting idle periods skew the baseline:
1. **Positive-Only Baseline Mean**: Calculates the per-sensor mean using strictly positive readings (`value > 0`), preventing plant shutdowns or standby `0.0` states from dragging down the normal operating baseline.
2. **Symmetric Bounds**: Computes `upper = mean + |mean * pct|` and `lower = mean - |mean * pct|` using user-configured per-sensor thresholds (defaulting to `25.0%`, persisted in JSON).
3. **Non-Zero Anomaly Masking**: Flags points outside `[lower, upper]` **only when `value != 0`**, eliminating false positives during planned stops.
4. **Temporal Clustering & Auto-Zoom**:
   - Sorts anomalous timestamps and merges consecutive anomalies separated by `≤ 2 hours` into a single **Anomaly Cluster**.
   - Generates a dedicated zoomed subplot for each cluster with a `±1 hour` contextual margin around the cluster start and end.

### Mode 2: Absolute Low/High Thresholding (Multi-Plant Batch Audit)
Designed for fleet-wide compliance checks across all loaded plant files simultaneously:
- Evaluates every sensor against explicit `[Low, High]` physical operating limits.
- Aggregates violations into an in-memory multi-sheet Excel workbook (`openpyxl`):
  - **Per-Machine Log Sheets**: Lists timestamp, sensor ID, anomalous value, and breached bound. Automatically chunks datasets exceeding Excel's `1,048,575`-row sheet limit into numbered sheets (`Machine (1)`, `Machine (2)`).
  - **Executive Summary Sheet**: Separates anomalous units from normal operating units with total exceedance counts.

---

## 5. Interactive Comparative Analysis (Dual Y-Axis)

To investigate cross-sensor root causes (e.g., comparing high-magnitude exhaust temperatures in `°C` against low-magnitude oil pressure in `bar` or valve positions), the interactive analysis window implements:
- **Deterministic Color Registry**: Maps sensor IDs (`IW1`–`IW42`) to a fixed 42-color palette so a given sensor retains its visual identity across sessions and charts.
- **Memoized Y2-Axis Routing**: Evaluates each selected sensor's maximum value against a user-adjustable `Y2 Axis Max Value` threshold (default `40.0`). Sensors below the cutoff automatically bind to the secondary Y-axis (`ax.twinx()`), preserving readability across wildly different physical units.

---

## 6. Report Generation

- **PDF Export (`ReportLab`)**: Compiles the cached in-memory `PIL` / `BytesIO` main and cluster-zoom images into a structured **Landscape A4** PDF report, automatically allocating 40% of page height to the overview chart and arranging zoomed clusters in a responsive 2-column grid with automatic page breaks.
- **Excel Export (`OpenPyXL`)**: Builds the entire workbook in an `io.BytesIO` buffer in a background thread before prompting the user for a save location, ensuring zero partial files on cancellation.
