"""Read and merge the three analyzer response groups for one activity."""
import argparse
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1] / "AnalysisResults"
GROUPS = ("DeviceData", "PersonalInfo", "UserGeneratedData")
FENCE = re.compile(
    r"[ \t\r\n]*`{3}[ \t]*(?:json)?[ \t]*\r?\n"
    r"(?P<body>.*?\n)[ \t]*`{3}[ \t\r\n]*",
    re.IGNORECASE | re.DOTALL,
)


def merge_omitted_declarations(results):
    """Keep the first occurrence of each type, policy excerpt and language."""
    unique = {}
    for result in results:
        if not isinstance(result, dict) or not isinstance(result.get("omitted_declarations"), list):
            raise ValueError("expected an object with an omitted_declarations list")
        for entry in result["omitted_declarations"]:
            # Some models return a placeholder instead of an empty list.
            if not isinstance(entry, dict) or not any(entry.values()):
                continue
            key = (entry.get("data_type", "unknown"), entry.get("policy_reference") or "",
                   entry.get("lang", "unknown"))
            if any(isinstance(value, (list, dict)) for value in key):
                raise ValueError("declaration fields must be scalar values")
            unique.setdefault(key, entry)
    return {"omitted_declarations": list(unique.values())}


def _invalid_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def _read(path):
    text = path.read_bytes().decode("utf-8")
    fence = FENCE.fullmatch(text)
    body = fence["body"] if fence else text
    try:
        report = json.loads(body, parse_constant=_invalid_constant)
    except ValueError as error:
        raise ValueError(f"{path.name}: {error}") from error
    return report, body if fence else None


def _replace(path, content):
    # Stage on the same volume so a failed write leaves the original intact.
    with TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / path.name
        temporary.write_bytes(content.encode("utf-8"))
        temporary.replace(path)


def remove_first_last_lines(file_path):
    """Unwrap a fenced JSON response only after checking its contents."""
    path = Path(file_path)
    _, body = _read(path)
    if body is not None:
        _replace(path, body)


def _path(activity, name):
    if not name or Path(name).name != name:
        raise ValueError(f"expected a file name, got {name!r}")
    return ROOT / f"AnalysisResults{activity}" / name


def adjust_main(activity):
    parser = argparse.ArgumentParser(description="Validate and unwrap one analyzer response.")
    parser.add_argument("stem")
    args = parser.parse_args()
    try:
        remove_first_last_lines(_path(activity, args.stem + ".json"))
    except (OSError, ValueError) as error:
        parser.error(str(error))


def merge_main(activity):
    parser = argparse.ArgumentParser(description="Merge analyzer responses for one package.")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    if len(args.files) < 2:
        parser.error("provide at least two group files")
    suffixes = {f"{activity}{group}.json" for group in GROUPS}
    package = None
    reports = []
    try:
        for name in args.files:
            prefix, _, suffix = name.rpartition("_")
            if not prefix or suffix not in suffixes:
                raise ValueError(f"unexpected {activity} group file {name}")
            if package is not None and prefix != package:
                raise ValueError("group files must belong to the same package")
            package = prefix
            report, _ = _read(_path(activity, name))
            reports.append(report)
        merged = merge_omitted_declarations(reports)
        output = _path(activity, package + ".json")
        _replace(output, json.dumps(merged, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Saved to {output}")
