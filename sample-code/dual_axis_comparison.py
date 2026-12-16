"""
Dual Y-Axis Multi-Sensor Comparative Overlay (Sanitized Excerpt).

Demonstrates how the interactive analysis view compares heterogeneous industrial
sensors (e.g., high-range temperatures in °C alongside low-range pressures in bar)
using deterministic color assignment and memoized Y2-axis routing.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from anomaly_detection_engine import load_telemetry

SENSOR_PALETTE = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b",
    "#e377c2", "#7f7f7f", "#bcbd22", "#17becf", "#0078d4", "#16a085",
]


class DualAxisOverlay:
    """Routes sensors to primary (Y1) or secondary (Y2) axis based on a max-value cutoff."""

    def __init__(self, df: pd.DataFrame, y2_max_limit: float = 40.0) -> None:
        self.df = df
        self.y2_max_limit = y2_max_limit
        self._memoized_y2: dict[str, bool] = {}

    def _use_y2_axis(self, sensor_id: str) -> bool:
        if sensor_id in self._memoized_y2:
            return self._memoized_y2[sensor_id]
        if sensor_id not in self.df.columns:
            self._memoized_y2[sensor_id] = False
            return False

        numeric = pd.to_numeric(self.df[sensor_id], errors="coerce").dropna()
        decision = (not numeric.empty) and (float(numeric.max()) <= self.y2_max_limit)
        self._memoized_y2[sensor_id] = decision
        return decision

    def render(self, sensor_ids: list[str], output_path: str | Path) -> None:
        fig, ax1 = plt.subplots(figsize=(11, 5.5), dpi=100)
        ax2 = ax1.twinx()

        handles = []
        y1_used = False
        y2_used = False

        for i, sensor_id in enumerate(sensor_ids):
            if sensor_id not in self.df.columns:
                continue
            color = SENSOR_PALETTE[i % len(SENSOR_PALETTE)]
            if self._use_y2_axis(sensor_id):
                (line,) = ax2.plot(
                    self.df.index,
                    self.df[sensor_id],
                    label=f"{sensor_id} (Y2)",
                    color=color,
                    linestyle="--",
                    linewidth=1.1,
                )
                y2_used = True
            else:
                (line,) = ax1.plot(
                    self.df.index,
                    self.df[sensor_id],
                    label=f"{sensor_id} (Y1)",
                    color=color,
                    linewidth=1.1,
                )
                y1_used = True
            handles.append(line)

        ax1.set_title("Multi-Sensor Comparative Analysis (Dual Y-Axis)")
        ax1.set_ylabel("Primary Scale (Y1)" if y1_used else "")
        ax2.set_ylabel(f"Secondary Scale (Y2 <= {self.y2_max_limit:g})" if y2_used else "")
        ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d %H:%M"))
        ax1.tick_params(axis="x", rotation=15, labelsize=8)
        ax1.grid(True, linestyle=":", linewidth=0.5)

        if handles:
            labels = [h.get_label() for h in handles]
            ax1.legend(handles, labels, loc="upper left", fontsize=8)

        fig.tight_layout()
        fig.savefig(output_path, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved dual-axis comparison chart to '{output_path}'.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render a dual Y-axis overlay comparing multiple sensors."
    )
    parser.add_argument("input_db", help="Path to .s3db / .sqlite telemetry file")
    parser.add_argument("--sensors", nargs="+", required=True, help="Sensor column names")
    parser.add_argument(
        "--y2-limit",
        type=float,
        default=40.0,
        help="Maximum sensor value threshold for routing to Y2 axis (default: 40.0)",
    )
    parser.add_argument("--output", default="comparison.png", help="Output PNG path")
    args = parser.parse_args()

    df = load_telemetry(args.input_db)
    overlay = DualAxisOverlay(df, y2_max_limit=args.y2_limit)
    overlay.render(args.sensors, args.output)


if __name__ == "__main__":
    main()
