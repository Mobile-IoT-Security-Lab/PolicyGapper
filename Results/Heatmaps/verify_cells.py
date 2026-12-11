"""Verify the recovered CSV counts against the two original annotated PNGs."""

import argparse
import csv
import hashlib
from pathlib import Path

from matplotlib import colormaps
import numpy as np
from PIL import Image


ORIGINALS = [
    ("Figure4.png", "sharing.csv", 12, 17,
     "b6859a672d7c35e8aee5da9695a9746704a55a0f294c0a81a40087e80f57d344"),
    ("Figure5.png", "collection.csv", 15, 26,
     "f86b6d8c4d7ac3ff9b626d5106e20fa5735f2dc88928a2cf4f6c86e2c646ebc9"),
]


def verify(image_dir, filename, csv_name, nrows, maximum, checksum):
    source = image_dir / filename
    if hashlib.sha256(source.read_bytes()).hexdigest() != checksum:
        raise ValueError(f"{filename} differs from the original manuscript image")
    with Image.open(source) as image:
        pixels = np.array(image.convert("RGB"))
    with (Path(__file__).parent / "original" / csv_name).open(newline="") as stream:
        rows = list(csv.reader(stream))
    columns = rows[0][1:]
    counts = np.array([[int(v) for v in row[1:]] for row in rows[1:]])
    if counts.shape != (nrows, 33) or len(columns) != 33:
        raise ValueError(f"Unexpected dimensions in {csv_name}")
    if (counts < 0).any() or (counts > maximum).any():
        raise ValueError(f"Count outside the source colour scale in {csv_name}")

    palette = np.rint(colormaps["YlGnBu"](np.arange(maximum + 1) / maximum)[:, :3] * 255)
    # Pixel bounds of the grid in both 1837 x 1485 originals.
    # Sample two points away from the central digits and grid lines.
    for offset in (0.25, 0.75):
        x = (238 + (np.arange(33) + offset) * 1390 / 33).astype(int)
        y = (57 + (np.arange(nrows) + offset) * 1241 / nrows).astype(int)
        matches = (pixels[y[:, None], x] == palette[counts]).all(axis=-1)
        if not matches.all():
            r, c = np.argwhere(~matches)[0]
            raise ValueError(f"{csv_name}: check {rows[r + 1][0]} / {columns[c]}")
    print(f"{filename}: {counts.size} cells match, sum = {counts.sum()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image_directory", type=Path, help="directory containing the original PNGs")
    args = parser.parse_args()
    for original in ORIGINALS:
        verify(args.image_directory, *original)
