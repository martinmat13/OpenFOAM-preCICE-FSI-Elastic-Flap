#!/usr/bin/env python3

"""
Plot the flap-tip displacement produced by the solid preCICE watchpoint.

This script only reads a successful coupled-run log. It does not create or
substitute synthetic FSI results.
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


DEFAULT_WATCHPOINT = Path(
    "cases/reference_perpendicular_flap/solid-calculix/"
    "precice-Solid-watchpoint-Flap-Tip.log"
)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "watchpoint",
    nargs="?",
    type=Path,
    default=DEFAULT_WATCHPOINT,
    help="watchpoint log to plot (default: %(default)s)",
)
parser.add_argument(
    "--output-directory",
    type=Path,
    default=Path("."),
    help="directory for the CSV and PNG outputs (default: current directory)",
)
args = parser.parse_args()
watchpoint = args.watchpoint

# A missing watchpoint means the coupled run did not produce an output.
if not watchpoint.is_file():
    raise SystemExit(
        f"Flap-tip watchpoint not found: {watchpoint}. "
        "Run both coupled participants first."
    )

time = []
x_displacement = []

for line in watchpoint.read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    fields = line.split()
    try:
        # preCICE log columns are time, coordinates, and displacement components.
        # Column index 3 is the x displacement of the watchpoint.
        time.append(float(fields[0]))
        x_displacement.append(float(fields[3]))
    except (ValueError, IndexError):
        continue

if not time:
    raise SystemExit("The watchpoint file contains no numeric rows.")

args.output_directory.mkdir(parents=True, exist_ok=True)
figure_path = args.output_directory / "flap-tip-displacement.png"
figure, axis = plt.subplots(figsize=(8, 5))
axis.plot(time, x_displacement, color="tab:blue", linewidth=1.5)
axis.set_xlabel("Time [s]")
axis.set_ylabel("Flap-tip x-displacement [m]")
axis.set_title("Perpendicular Flap FSI")
axis.grid(True)
figure.tight_layout()
figure.savefig(figure_path, dpi=180)

csv_path = args.output_directory / "flap-tip-displacement.csv"
pd.DataFrame({
    "time_s": time,
    "tip_displacement_x_m": x_displacement,
}).to_csv(csv_path, index=False)

print(f"Plotted {len(time)} samples.")
print(f"Saved: {figure_path}")
print(f"Saved: {csv_path}")
