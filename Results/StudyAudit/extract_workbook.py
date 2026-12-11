"""Export the study counts from a supplied DSS & PPP workbook, without contact details."""
import argparse
import csv
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook


RECORDS = Path(__file__).resolve().parent
OUTCOMES = ("TP", "FP", "TN", "FN")
# Spellings observed in the final worksheet. Category-only entries have no inferred type.
ALIASES = {
    "other info (age)": "other info", "other info (gender,age)": "other info",
    "other info (date of birth)": "other info", "other personal info": "other info",
    "financial payment info": "user payment info", "user id 1": "user ids",
    "user id": "user ids", "browsing history": "web browsing history",
    "device and other ids": "device or other ids", "racial or ethnic data": "race and ethnicity",
    "documents": "files and docs", "other app performance dat": "other app performance data",
    "messages (emails, sms, chats)": "messages",
}


def key(value):
    return " ".join((value or "").strip().lower().replace("-", " ").split())


def write_csv(name, header, rows):
    with (RECORDS / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def extract(workbook, historical_ids):
    taxonomy = {}
    groups = {}
    for category, data_type in workbook["PPP Manual Analysis"].iter_rows(
            min_col=9, max_col=10, min_row=3, max_row=40, values_only=True):
        if category:
            group = category
            groups[key(group)] = group
        taxonomy[key(data_type)] = (group, data_type)

    records, slots = [], []
    packages = {}
    for number, row in enumerate(workbook["MultiPrompt_FinalPrompt_Results"].iter_rows(
            min_row=2, max_col=14, values_only=True), 2):
        if row[4]:
            package = row[4].strip()
            category = row[2]
            package_id = packages.setdefault(package, len(packages) + 1)
            slots.append((len(slots) + 1, package_id, category))
        for mode, value, status in (("sharing", row[8], row[9]), ("collection", row[12], row[13])):
            if not isinstance(status, str) or status.strip().upper() != "TP":
                continue
            label = ALIASES.get(key(value), key(value))
            if label in taxonomy:
                group, data_type = taxonomy[label]
            elif label in groups:
                group, data_type = groups[label], ""
            elif not label:
                group, data_type = "Unassigned", ""
            else:
                raise ValueError(f"Unknown label in row {number}: {value!r}")
            records.append((number, len(slots), mode, status, value or "", group, data_type))
    write_csv("sampling_slots.csv", ["slot", "package_key", "app_category"], slots)
    write_csv("candidate_rows.csv", ["source_row", "slot", "activity", "recorded_status", "recorded_type",
                                      "data_category", "data_type"], records)

    historical_keys = {packages[package] for package in historical_ids}
    counts = Counter()
    seen = set()
    for row in workbook["MultiPrompt_Statistical_Results"].iter_rows(
            min_row=3, max_col=25, values_only=True):
        if row[1] and row[1] != "Package Name":
            package_id = packages[row[1].strip()]
            seen.add(package_id)
        for mode, columns in (("sharing", (7, 10, 13)), ("collection", (18, 21, 24))):
            for run, column in enumerate(columns, 1):
                if row[column] in OUTCOMES:
                    counts[package_id, mode, run, row[column]] += 1
    write_csv("validation_counts.csv", ["package_key", "in_historical_33", "activity", "run", *OUTCOMES], (
        [pid, int(pid in historical_keys), mode, run, *(counts[pid, mode, run, k] for k in OUTCOMES)]
        for pid in sorted(seen) for mode in ("sharing", "collection") for run in (1, 2, 3)))

    reference = []
    for number, row in enumerate(workbook["PPP Manual Analysis"].iter_rows(
            min_row=3, max_col=7, values_only=True), 3):
        if row[1]:
            package_id = packages[row[1].strip()]
        if str(row[2]).strip().upper() == "TOTALE":
            reference.append((package_id, number, row[3], row[5]))
    write_csv("manual_subtotals.csv", ["package_key", "subtotal_row", "sharing", "collection"], reference)

    configurations = [
        ("Gemini PDF", 1, "Sheet47", 18), ("Gemini PDF", 3, "10MultiPrompt_Statistical_Resul", 18),
        ("Gemini PDF", 14, "Sheet48", 18), ("Gemini PDF", 38, "Sheet49", 18),
        ("Qwen text", 3, "Sheet46", 12), ("DeepSeek text", 3, "Sheet45", 12),
        ("Gemini text", 3, "TEXTPrompt_Statistical_ResultsV", 12),
    ]
    pilot = []
    for model, prompts, sheet, column in configurations:
        outcomes = Counter()
        for row in workbook[sheet].iter_rows(min_row=3, max_col=column + 1, values_only=True):
            for value in (row[7], row[column]):
                outcomes[str(value).strip().upper()] += 1
        pilot.append([model, prompts, sheet, *(outcomes[k] for k in OUTCOMES)])
    write_csv("pilot_counts.csv", ["model_input", "prompts", "worksheet", *OUTCOMES], pilot)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("historical_validation_list", type=Path)
    args = parser.parse_args()
    book = load_workbook(args.workbook, read_only=True, data_only=True)
    try:
        extract(book, args.historical_validation_list.read_text().split())
    finally:
        book.close()
