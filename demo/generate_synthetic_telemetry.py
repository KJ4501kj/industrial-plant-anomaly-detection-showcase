"""
Synthetic Industrial Telemetry Generator (.s3db / SQLite).

Creates a realistic 24-hour, 1-minute resolution plant trend archive containing
simulated steam temperature, exhaust temperature, pressure, and valve channels,
complete with a standby zero-output period and injected anomaly clusters.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd


def generate_synthetic_s3db(output_path: str | Path, seed: int = 42) -> None:
    rng = np.random.default_rng(seed)
    timestamps = pd.date_range("2025-06-30 00:00:00", periods=24 * 60, freq="1min")
    t = np.linspace(0, 4 * np.pi, len(timestamps))

    # Simulated sensor signals with realistic operating baselines
    steam_outlet_temp = 150.0 + 6.0 * np.sin(t) + rng.normal(0, 1.8, len(timestamps))
    exhaust_inlet_temp = 355.0 + 10.0 * np.cos(t) + rng.normal(0, 3.0, len(timestamps))
    steam_pressure = 5.4 + 0.25 * np.sin(t) + rng.normal(0, 0.08, len(timestamps))
    valve_position = 50.0 + 3.0 * np.sin(t / 2) + rng.normal(0, 1.0, len(timestamps))

    # Inject two distinct anomaly clusters (>2 hours apart)
    steam_outlet_temp[180:230] += 85.0       # Morning thermal spike (03:00 - 03:50)
    steam_outlet_temp[900:960] -= 65.0       # Afternoon thermal drop (15:00 - 16:00)
    exhaust_inlet_temp[900:960] += 130.0     # Correlated exhaust surge
    steam_pressure[180:230] += 3.2           # Correlated pressure spike

    # Simulate a 30-minute planned standby period (exact zeros)
    steam_outlet_temp[600:630] = 0.0
    steam_pressure[600:630] = 0.0

    df = pd.DataFrame(
        {
            "DateTime": timestamps.strftime("%Y-%m-%d %H:%M:%S"),
            "S01_SteamOutletTemp": np.round(steam_outlet_temp, 2),
            "S02_ExhaustInletTemp": np.round(exhaust_inlet_temp, 2),
            "S03_SteamPressure": np.round(steam_pressure, 3),
            "S04_ValvePosition": np.round(valve_position, 2),
        }
    )

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    if out_file.exists():
        out_file.unlink()

    with sqlite3.connect(out_file) as conn:
        df.to_sql("IWArchiv", conn, index=False)

    print(f"Generated synthetic telemetry database: '{out_file}' ({len(df)} rows)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a synthetic .s3db industrial telemetry archive for demo purposes."
    )
    parser.add_argument(
        "--output",
        default="demo/sample_plant_trend.s3db",
        help="Output path for the synthetic .s3db file",
    )
    args = parser.parse_args()
    generate_synthetic_s3db(args.output)


if __name__ == "__main__":
    main()
