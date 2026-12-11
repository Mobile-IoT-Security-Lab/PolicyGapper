"""Rebuild the appendix matrices and summarize the logged experimental outcomes."""
import csv
from collections import Counter
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
MODES = ("sharing", "collection")


def read(name):
    with (HERE / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def summarize_candidates():
    slots = {r["slot"]: r for r in read("sampling_slots.csv")}
    rows = read("candidate_rows.csv")
    app_categories = sorted({r["app_category"] for r in slots.values()})
    occupied = {r["slot"] for r in rows}
    keys = {r["package_key"] for r in slots.values()}
    print(f"Entries with candidates: {len(occupied)}/{len(slots)}")
    print(f"Distinct packages with candidates: {len({slots[s]['package_key'] for s in occupied})}/{len(keys)}")
    for mode in MODES:
        counts = Counter((r["data_category"], slots[r["slot"]]["app_category"])
                         for r in rows if r["activity"] == mode)
        groups = sorted({k for k, _ in counts}, key=lambda k: (k == "Unassigned", k))
        path = HERE.parent / "Heatmaps" / f"{mode}.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            table = csv.writer(file, lineterminator="\n")
            table.writerow(["Data Safety category", *app_categories])
            for group in groups:
                table.writerow([group, *(counts[group, c] for c in app_categories)])
        print(mode, sum(counts.values()), {g: sum(counts[g, c] for c in app_categories) for g in groups})
    types = Counter(r["data_type"] for r in rows if r["data_type"])
    print("Top ten data types:", sorted(types.items(), key=lambda pair: (-pair[1], pair[0]))[:10])
    print("Candidates without a specific type:", len(rows) - sum(types.values()))


def metrics(counts):
    tp, fp, tn, fn = np.moveaxis(counts, -1, 0)
    return np.stack((tp / (tp + fp), (tp + tn) / (tp + tn + fp + fn),
                     tp / (tp + fn), 2 * tp / (2 * tp + fp + fn)), axis=-1)


def summarize_validation():
    rows = read("validation_counts.csv")
    keys = sorted({int(r["package_key"]) for r in rows})
    counts = np.zeros((len(keys), len(MODES), 3, 4), dtype=int)
    historical = set()
    for r in rows:
        key = int(r["package_key"])
        counts[keys.index(key), MODES.index(r["activity"]), int(r["run"]) - 1] = [
            int(r[k]) for k in ("TP", "FP", "TN", "FN")]
        if r["in_historical_33"] == "1":
            historical.add(key)
    for name, mask in (("Scored cohort", keys), ("Historical list", sorted(historical))):
        runs = counts[[keys.index(k) for k in mask]].sum(axis=(0, 1))
        print(name, len(mask), "TP/FP/TN/FN", runs.tolist(),
              "means and sample SDs", runs.mean(axis=0), runs.std(axis=0, ddof=1))
        scores = metrics(runs)
        print("Precision, logged accuracy, recall, F1:", scores,
              "means and sample SDs", scores.mean(axis=0), scores.std(axis=0, ddof=1))
    # Resample whole packages, preserving both activities and all three runs.
    draws = np.random.default_rng(2026).integers(len(keys), size=(10000, len(keys)))
    for name, values in ((MODES[0], counts[:, 0]), (MODES[1], counts[:, 1]),
                         ("Both", counts.sum(axis=1))):
        estimates = metrics(values.sum(axis=0)).mean(axis=0)
        replicates = metrics(values[draws].sum(axis=1)).mean(axis=1)
        intervals = np.quantile(replicates, [0.025, 0.975], axis=0)
        print(name, "precision and recall (mean, bootstrap 95% CI)",
              [(estimates[i], *intervals[:, i]) for i in (0, 2)])


if __name__ == "__main__":
    for pilot in read("pilot_counts.csv"):
        counts = np.array([int(pilot[k]) for k in ("TP", "FP", "TN", "FN")])
        print(pilot["model_input"], pilot["prompts"], np.round(metrics(counts), 2))
    summarize_candidates()
    summarize_validation()
