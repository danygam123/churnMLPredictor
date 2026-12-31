"""Rebuild the registered models in a temporary directory and compare results."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
from pathlib import Path

import numpy as np

import train_v4_industry_models as training


def main() -> int:
    registered = training.MODELS
    with tempfile.TemporaryDirectory(prefix="cram-v4-rebuild-") as temporary:
        training.MODELS = Path(temporary)
        with contextlib.redirect_stdout(io.StringIO()):
            training.main()
        summary = json.loads((training.MODELS / "training_summary.json").read_text(encoding="utf-8"))
        failures = []
        for model_id in summary["trained_models"]:
            original = json.loads((registered / f"{model_id}.json").read_text(encoding="utf-8"))
            rebuilt = json.loads((training.MODELS / f"{model_id}.json").read_text(encoding="utf-8"))
            metric_keys = [key for key, value in original["test_metrics"].items() if isinstance(value, (float, int))]
            same_metrics = all(np.isclose(original["test_metrics"][key], rebuilt["test_metrics"][key], rtol=1e-9, atol=1e-9) for key in metric_keys)
            same_selection = original["selected_candidate"] == rebuilt["selected_candidate"]
            same_hash = original["artifact_sha256"] == rebuilt["artifact_sha256"]
            print(f"{model_id}: metrics={same_metrics}, selection={same_selection}, artifact_hash={same_hash}")
            if not same_metrics or not same_selection:
                failures.append(model_id)
        return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
