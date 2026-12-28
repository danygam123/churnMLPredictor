"""Verify the locally held C.R.A.M. research CSVs without training or downloading.

This check establishes byte integrity and internal data/schema consistency only.
It does not authenticate the files' upstream source or establish reuse rights.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_COLUMNS = [
    "State",
    "Account length",
    "Area code",
    "International plan",
    "Voice mail plan",
    "Number vmail messages",
    "Total day minutes",
    "Total day calls",
    "Total day charge",
    "Total eve minutes",
    "Total eve calls",
    "Total eve charge",
    "Total night minutes",
    "Total night calls",
    "Total night charge",
    "Total intl minutes",
    "Total intl calls",
    "Total intl charge",
    "Customer service calls",
    "Churn",
]
EXPECTED_FILES = {
    "churn-80.csv": {
        "bytes": 223_998,
        "sha256": "b8bbd0099748ba3b0f337538cfa5997b5255bdc23c35144ffabba3cafb192550",
        "rows": 2_666,
        "churn": 388,
        "not_churn": 2_278,
    },
    "churn-20.csv": {
        "bytes": 56_329,
        "sha256": "c73bb8e7a47c8fced62ddef54741bbbc4005243fb40a65996360337844fd17f7",
        "rows": 667,
        "churn": 95,
        "not_churn": 572,
    },
}
EXPECTED_INPUT_FEATURES = [
    "Account length",
    "International plan",
    "Voice mail plan",
    "Number vmail messages",
    "Total day minutes",
    "Total day calls",
    "Total eve minutes",
    "Total eve calls",
    "Total night minutes",
    "Total night calls",
    "Total intl minutes",
    "Total intl calls",
    "Customer service calls",
]
EXPECTED_FEATURES = [
    "Account length",
    "International plan",
    "Voice mail plan",
    "Number vmail messages",
    "Total day minutes",
    "Total day calls",
    "Total day charge",
    "Total eve minutes",
    "Total eve calls",
    "Total eve charge",
    "Total night minutes",
    "Total night calls",
    "Total night charge",
    "Total intl minutes",
    "Total intl calls",
    "Total intl charge",
    "Customer service calls",
]
EXPECTED_CHARGE_RATES = {
    "Total day charge": ("Total day minutes", 0.17),
    "Total eve charge": ("Total eve minutes", 0.085),
    "Total night charge": ("Total night minutes", 0.045),
    "Total intl charge": ("Total intl minutes", 0.27),
}
# The retained raw CSVs contain these known one-cent positive differences from
# the serving feature builder's two-decimal rate calculations. Treat the
# counts/direction as an invariant so a source or transformation change is
# visible; do not silently rewrite the source files.
EXPECTED_RAW_CHARGE_CENT_DIFFERENCES = {
    "Total day charge": 84,
    "Total eve charge": 62,
    "Total night charge": 58,
    "Total intl charge": 13,
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalized_churn_counts(frame: pd.DataFrame, filename: str) -> tuple[int, int]:
    values = frame["Churn"].map(
        lambda value: value if isinstance(value, bool) else str(value).strip().lower()
    )
    valid = values.isin([True, False, "true", "false", "1", "0"])
    require(bool(valid.all()), f"{filename}: Churn contains values outside boolean/0/1")
    positive = values.map(lambda value: value is True or value in ("true", "1"))
    churn = int(positive.sum())
    return churn, int(len(values) - churn)


def load_feature_definitions() -> tuple[list[str], list[str], dict[str, tuple[str, float]]]:
    app_root = str(REPO_ROOT / "vercel-app")
    if app_root not in sys.path:
        sys.path.insert(0, app_root)
    from model_features import CHARGE_RATES, FEATURES, INPUT_FEATURES  # noqa: PLC0415

    return list(INPUT_FEATURES), list(FEATURES), dict(CHARGE_RATES)


def verify(data_dir: Path, metadata_path: Path) -> None:
    require(metadata_path.is_file(), f"missing model metadata: {metadata_path}")
    metadata: dict[str, Any] = json.loads(metadata_path.read_text(encoding="utf-8"))
    dataset_metadata = metadata.get("dataset")
    require(isinstance(dataset_metadata, dict), "model metadata has no dataset object")
    recorded_hashes = dataset_metadata.get("files")
    require(isinstance(recorded_hashes, dict), "model metadata has no dataset file hashes")

    input_features, features, charge_rates = load_feature_definitions()
    require(input_features == EXPECTED_INPUT_FEATURES, "model input feature order changed")
    require(features == EXPECTED_FEATURES, "model feature order changed")
    require(charge_rates == EXPECTED_CHARGE_RATES, "model charge derivation rates changed")
    require(metadata.get("input_features") == EXPECTED_INPUT_FEATURES, "metadata input features differ from serving code")
    require(metadata.get("features") == EXPECTED_FEATURES, "metadata features differ from serving code")

    frames: list[pd.DataFrame] = []
    charge_cent_differences = {name: 0 for name in EXPECTED_CHARGE_RATES}
    total_churn = 0
    for filename, expected in EXPECTED_FILES.items():
        path = data_dir / filename
        require(path.is_file(), f"missing local file: {path}")
        actual_bytes = path.stat().st_size
        actual_hash = sha256(path)
        require(actual_bytes == expected["bytes"], f"{filename}: byte length mismatch ({actual_bytes})")
        require(actual_hash == expected["sha256"], f"{filename}: SHA-256 mismatch ({actual_hash})")
        require(recorded_hashes.get(filename) == actual_hash, f"{filename}: hash differs from model metadata")

        frame = pd.read_csv(path)
        require(list(frame.columns) == RAW_COLUMNS, f"{filename}: raw schema or column order mismatch")
        require(len(frame) == expected["rows"], f"{filename}: row count mismatch ({len(frame)})")
        require(int(frame.isna().sum().sum()) == 0, f"{filename}: null values found")
        require(int(frame.duplicated().sum()) == 0, f"{filename}: duplicate rows found")
        churn, not_churn = normalized_churn_counts(frame, filename)
        require(churn == expected["churn"], f"{filename}: churn count mismatch ({churn})")
        require(not_churn == expected["not_churn"], f"{filename}: non-churn count mismatch ({not_churn})")

        for charge, (minutes, rate) in EXPECTED_CHARGE_RATES.items():
            derived = (pd.to_numeric(frame[minutes]) * rate).round(2)
            actual = pd.to_numeric(frame[charge]).round(2)
            delta = (actual - derived).round(2)
            require(bool(delta.isin([0.0, 0.01]).all()), f"{filename}: unexpected {charge} difference from {minutes} × {rate}")
            charge_cent_differences[charge] += int((delta == 0.01).sum())

        frames.append(frame)
        total_churn += churn
        print(f"PASS {filename}: bytes={actual_bytes} rows={len(frame)} sha256={actual_hash}")

    combined = pd.concat(frames, ignore_index=True)
    total_rows = sum(item["rows"] for item in EXPECTED_FILES.values())
    require(len(combined) == total_rows, f"combined row count mismatch ({len(combined)})")
    require(total_rows == dataset_metadata.get("total_rows"), "combined row count differs from model metadata")
    require(total_churn == dataset_metadata.get("churn_rows"), "combined churn count differs from model metadata")
    require(dataset_metadata.get("feature_count") == len(EXPECTED_FEATURES), "metadata feature count mismatch")
    require(dataset_metadata.get("input_feature_count") == len(EXPECTED_INPUT_FEATURES), "metadata input feature count mismatch")
    recorded_rate = dataset_metadata.get("churn_rate")
    expected_rate = total_churn / total_rows
    require(isinstance(recorded_rate, (int, float)) and abs(recorded_rate - expected_rate) < 1e-12, "metadata churn rate mismatch")
    require(charge_cent_differences == EXPECTED_RAW_CHARGE_CENT_DIFFERENCES, "raw-to-serving charge difference counts changed")

    print(
        f"PASS combined: rows={total_rows} churn={total_churn} "
        f"churn_rate={expected_rate:.8f} schema_columns={len(RAW_COLUMNS)} "
        f"model_inputs={len(EXPECTED_INPUT_FEATURES)} model_features={len(EXPECTED_FEATURES)}"
    )
    print(
        "KNOWN FEATURE LIMITATION: raw charge columns are $0.01 above the "
        "serving formula in "
        + ", ".join(f"{name}={count}" for name, count in charge_cent_differences.items())
        + " rows; source CSVs remain unmodified."
    )
    print("RIGHTS UNRESOLVED: Kaggle metadata reports Unknown; integrity checks do not grant dataset or model-use rights.")
    print("NO DOWNLOAD OR TRAINING WAS PERFORMED.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    parser.add_argument("--metadata", type=Path, default=REPO_ROOT / "vercel-app" / "models" / "model_metadata.json")
    args = parser.parse_args()
    try:
        verify(args.data_dir.resolve(), args.metadata.resolve())
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL dataset verification: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
