"""
Core Anomaly Detection & Temporal Clustering Engine (Sanitized Excerpt).

Demonstrates the key algorithmic components used in the desktop application:
1. Positive-only baseline mean calculation (excluding <= 0 standby/downtime readings).
2. Symmetric percentage thresholding with zero-value anomaly exclusion.
3. 2-hour gap temporal clustering to isolate distinct anomaly episodes.
4. Thread-safe headless Matplotlib (Agg) rendering into in-memory PNG buffers.
"""

from __future__ import annotations

import argparse
import io
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Headless backend for safe background-thread execution

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ACCENT_COLOR = "#0078d4"
DEFAULT_THRESHOLD_PCT = 25.0
CLUSTER_GAP = pd.Timedelta(hours=2)
ZOOM_PADDING = pd.Timedelta(hours=1)


@dataclass
class SensorAnomalyReport:
    sensor_name: str
    mean_value: float
    lower_bound: float
    upper_bound: float
    threshold_pct: float
    anomaly_count: int
    clusters: list[tuple[pd.Timestamp, pd.Timestamp]] = field(default_factory=list)
    main_plot_png: io.BytesIO | None = None
    zoom_plots_png: list[io.BytesIO] = field(default_factory=list)


def load_telemetry(db_path: str | Path) -> pd.DataFrame:
    """Load time-indexed numeric sensor data from an .s3db / SQLite archive."""
    with sqlite3.connect(db_path) as conn:
        tables = pd.read_sql_query(
            "SELECT name FROM sqlite_master WHERE type='table';", conn
        )
        if tables.empty:
            raise ValueError("No tables found in database.")
        table_name = (
            "IWArchiv"
            if "IWArchiv" in tables["name"].values
            else tables["name"].iloc[0]
        )
        df = pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn)

    for col in ("DateTime", "Timestamp", "Zeitstempel"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
            df = df.set_index(col).sort_index()
            break

    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("Dataset must contain a valid datetime index column.")

    # Drop completely empty or permanently zeroed numeric channels
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    cols_to_drop = [
        c for c in numeric_cols if df[c].isnull().all() or (df[c].fillna(0) == 0).all()
    ]
    return df.drop(columns=cols_to_drop)


def compute_positive_mean(series: pd.Series) -> float:
    """
    Calculate the baseline mean using strictly positive values (> 0).
    Prevents plant shutdown or standby zeros from skewing normal operating levels.
    """
    positive = series[series > 0]
    if positive.empty:
        fallback = series.mean()
        return float(fallback) if not pd.isna(fallback) else 0.0
    return float(positive.mean())


def group_temporal_clusters(
    timestamps: pd.DatetimeIndex,
    max_gap: pd.Timedelta = CLUSTER_GAP,
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Group sorted anomalous timestamps into episodes separated by at most `max_gap`."""
    if timestamps.empty:
        return []

    sorted_ts = timestamps.sort_values()
    clusters: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    start = end = sorted_ts[0]

    for ts in sorted_ts[1:]:
        if ts - end <= max_gap:
            end = ts
        else:
            clusters.append((start, end))
            start = end = ts

    clusters.append((start, end))
    return clusters


def render_sensor_plots(
    series: pd.Series,
    anomaly_mask: pd.Series,
    mean_val: float,
    lower_bound: float,
    upper_bound: float,
    threshold_pct: float,
    clusters: list[tuple[pd.Timestamp, pd.Timestamp]],
    sensor_label: str,
) -> tuple[io.BytesIO, list[io.BytesIO]]:
    """Render overview and per-cluster zoomed Matplotlib charts into BytesIO buffers."""
    idx = series.index
    anomalies = series[anomaly_mask]

    # 1. Overview plot
    fig_main, ax_main = plt.subplots(figsize=(9.5, 4.3), dpi=96)
    try:
        ax_main.plot(idx, series, label="Sensor Data", color="grey", linewidth=0.7)
        ax_main.axhline(
            upper_bound,
            color=ACCENT_COLOR,
            linestyle="--",
            linewidth=1,
            label=f"Bounds (±{threshold_pct:.1f}%)",
        )
        ax_main.axhline(lower_bound, color=ACCENT_COLOR, linestyle="--", linewidth=1)
        ax_main.axhline(
            mean_val, color="orange", linestyle=":", linewidth=0.9, label="Positive Mean"
        )
        if not anomalies.empty:
            ax_main.scatter(
                anomalies.index,
                anomalies.values,
                marker="o",
                s=25,
                facecolors="none",
                edgecolors="red",
                linewidth=1,
                label="Anomaly",
            )
        ax_main.set_title(
            f"Sensor: {sensor_label} ({int(anomaly_mask.sum())} anomalies, Threshold: {threshold_pct:.1f}%)",
            fontsize=10,
        )
        ax_main.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d %H:%M"))
        ax_main.tick_params(axis="x", rotation=15, labelsize=8)
        ax_main.grid(True, linestyle=":", linewidth=0.5)
        ax_main.legend(fontsize=8)
        fig_main.tight_layout()

        main_buf = io.BytesIO()
        fig_main.savefig(main_buf, format="png", bbox_inches="tight")
        main_buf.seek(0)
    finally:
        plt.close(fig_main)

    # 2. Cluster zoom plots (±1h context around each anomaly cluster)
    zoom_buffers: list[io.BytesIO] = []
    for i, (c_start, c_end) in enumerate(clusters, start=1):
        z_start = max(c_start - ZOOM_PADDING, idx.min())
        z_end = min(c_end + ZOOM_PADDING, idx.max())
        if z_start >= z_end:
            continue

        start_pos = idx.searchsorted(z_start, side="left")
        end_pos = idx.searchsorted(z_end, side="right")
        zoom_series = series.iloc[start_pos:end_pos]
        zoom_mask = anomaly_mask.iloc[start_pos:end_pos]
        if zoom_series.empty:
            continue

        fig_zoom, ax_zoom = plt.subplots(figsize=(5.8, 3.2), dpi=96)
        try:
            ax_zoom.plot(
                zoom_series.index, zoom_series.values, color="grey", linewidth=0.9, label="Sensor Data"
            )
            ax_zoom.axhline(upper_bound, color=ACCENT_COLOR, linestyle="--", linewidth=1)
            ax_zoom.axhline(lower_bound, color=ACCENT_COLOR, linestyle="--", linewidth=1)
            ax_zoom.axhline(mean_val, color="orange", linestyle=":", linewidth=0.8)

            zoom_anoms = zoom_series[zoom_mask]
            if not zoom_anoms.empty:
                ax_zoom.scatter(
                    zoom_anoms.index,
                    zoom_anoms.values,
                    marker="o",
                    s=30,
                    facecolors="none",
                    edgecolors="red",
                    linewidth=1.2,
                    label="Anomaly",
                )
            ax_zoom.set_title(f"Zoom: Cluster {i}", fontsize=9)
            ax_zoom.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
            ax_zoom.tick_params(axis="x", rotation=15, labelsize=8)
            ax_zoom.set_xlim(z_start, z_end)
            ax_zoom.grid(True, linestyle=":", linewidth=0.5)
            ax_zoom.legend(fontsize=7)
            fig_zoom.tight_layout()

            z_buf = io.BytesIO()
            fig_zoom.savefig(z_buf, format="png", bbox_inches="tight")
            z_buf.seek(0)
            zoom_buffers.append(z_buf)
        finally:
            plt.close(fig_zoom)

    return main_buf, zoom_buffers


def detect_anomalies(
    df: pd.DataFrame,
    thresholds: dict[str, float] | None = None,
) -> list[SensorAnomalyReport]:
    """Run percentage-based anomaly detection and clustering across all numeric channels."""
    thresholds = thresholds or {}
    df_num = df.select_dtypes(include=[np.number])
    reports: list[SensorAnomalyReport] = []

    for col in df_num.columns:
        series = df_num[col]
        pct = thresholds.get(col, DEFAULT_THRESHOLD_PCT)
        mean_val = compute_positive_mean(series)
        dev = abs(mean_val * (pct / 100.0))
        lower, upper = mean_val - dev, mean_val + dev

        # Exclude exact zeros (planned idle/shutdown state) from anomaly counts
        mask = (((series < lower) | (series > upper)) & (series != 0)).fillna(False)
        anom_count = int(mask.sum())
        clusters = group_temporal_clusters(series.index[mask]) if anom_count > 0 else []

        main_buf, zoom_bufs = render_sensor_plots(
            series=series,
            anomaly_mask=mask,
            mean_val=mean_val,
            lower_bound=lower,
            upper_bound=upper,
            threshold_pct=pct,
            clusters=clusters,
            sensor_label=col,
        )

        reports.append(
            SensorAnomalyReport(
                sensor_name=col,
                mean_value=mean_val,
                lower_bound=lower,
                upper_bound=upper,
                threshold_pct=pct,
                anomaly_count=anom_count,
                clusters=clusters,
                main_plot_png=main_buf,
                zoom_plots_png=zoom_bufs,
            )
        )

    return reports


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run percentage-threshold anomaly detection on an .s3db telemetry file."
    )
    parser.add_argument("input_db", help="Path to .s3db / .sqlite telemetry file")
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD_PCT,
        help="Default percentage threshold (default: 25.0)",
    )
    parser.add_argument(
        "--output-dir",
        default="output_plots",
        help="Directory to write generated PNG plots",
    )
    args = parser.parse_args()

    df = load_telemetry(args.input_db)
    thresholds = {col: args.threshold for col in df.select_dtypes(include=[np.number]).columns}
    reports = detect_anomalies(df, thresholds=thresholds)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for rep in reports:
        print(
            f"{rep.sensor_name}: mean={rep.mean_value:.2f}, "
            f"bounds=[{rep.lower_bound:.2f}, {rep.upper_bound:.2f}], "
            f"anomalies={rep.anomaly_count}, clusters={len(rep.clusters)}"
        )
        if rep.main_plot_png:
            (out_dir / f"{rep.sensor_name}_overview.png").write_bytes(rep.main_plot_png.getvalue())
        for idx, z_buf in enumerate(rep.zoom_plots_png, start=1):
            (out_dir / f"{rep.sensor_name}_cluster_{idx}.png").write_bytes(z_buf.getvalue())

    print(f"Saved plots to '{out_dir}'.")


if __name__ == "__main__":
    main()
