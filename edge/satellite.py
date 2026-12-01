"""Before/after change detection for aligned, north-up images with known bounds.

Usage: python -m edge.satellite before.png after.png --bounds N S E W
"""

import argparse
import csv
from pathlib import Path

GRID = 10
PIXEL_THRESHOLD = 40
MIN_FRACTION = 0.2


def main() -> None:
    """Write grid cells whose brightness changed to out/satellite_changes.csv."""
    import cv2

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--bounds", nargs=4, type=float, required=True)
    args = parser.parse_args()
    before = cv2.imread(args.before, cv2.IMREAD_GRAYSCALE)
    after = cv2.imread(args.after, cv2.IMREAD_GRAYSCALE)
    if before is None or after is None:
        raise SystemExit("Cannot read image")
    height, width = before.shape
    after = cv2.resize(after, (width, height))
    changed = (
        cv2.absdiff(cv2.GaussianBlur(before, (5, 5), 0), cv2.GaussianBlur(after, (5, 5), 0))
        > PIXEL_THRESHOLD
    )
    north, south, east, west = args.bounds
    Path("out").mkdir(exist_ok=True)
    with open("out/satellite_changes.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["lat", "lon", "changed"])
        for row in range(GRID):
            for col in range(GRID):
                cell = changed[
                    row * height // GRID : (row + 1) * height // GRID,
                    col * width // GRID : (col + 1) * width // GRID,
                ]
                fraction = float(cell.mean())
                if fraction > MIN_FRACTION:
                    writer.writerow(
                        [
                            north - (row + 0.5) / GRID * (north - south),
                            west + (col + 0.5) / GRID * (east - west),
                            round(fraction, 2),
                        ]
                    )


if __name__ == "__main__":
    main()
