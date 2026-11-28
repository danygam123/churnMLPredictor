"""Explicit MLflow alias management for local model governance.

Aliases track intended candidates. The Vercel deployment serves the committed
joblib artifact and changes only through an reviewed code deployment.
"""

from __future__ import annotations

import argparse
from typing import Any, Optional

from ml.experiment_tracking import REGISTERED_MODEL_NAME


def set_model_alias(version: int | str, *, alias: str = "champion", client: Optional[Any] = None) -> None:
    if alias not in {"champion", "candidate", "rollback"}:
        raise ValueError("Alias must be champion, candidate, or rollback.")
    try:
        if client is None:
            from mlflow.tracking import MlflowClient

            client = MlflowClient()
    except ImportError as error:
        raise RuntimeError("Install requirements-mlops.txt to manage MLflow model versions.") from error
    try:
        registered = client.get_model_version(REGISTERED_MODEL_NAME, str(version))
    except Exception as error:
        raise ValueError(f"Model version {version!r} is not registered.") from error
    status = getattr(registered.status, "name", registered.status)
    if status not in {"READY", 3}:
        raise ValueError(f"Model version {version!r} is not ready for alias assignment.")
    tags = getattr(registered, "tags", {}) or {}
    if alias == "champion" and tags.get("release_approved") != "true":
        raise ValueError("Champion promotion requires a release_approved=true model-version tag after review.")
    client.set_registered_model_alias(REGISTERED_MODEL_NAME, alias, str(version))


def approve_model_version(version: int | str, *, client: Optional[Any] = None) -> None:
    if client is None:
        try:
            from mlflow.tracking import MlflowClient

            client = MlflowClient()
        except ImportError as error:
            raise RuntimeError("Install requirements-mlops.txt to manage MLflow model versions.") from error
    try:
        registered = client.get_model_version(REGISTERED_MODEL_NAME, str(version))
    except Exception as error:
        raise ValueError(f"Model version {version!r} is not registered.") from error
    status = getattr(registered.status, "name", registered.status)
    if status not in {"READY", 3}:
        raise ValueError(f"Model version {version!r} is not ready for approval.")
    if getattr(registered, "tags", {}).get("candidate_only") != "true":
        raise ValueError("Only an MLflow candidate with held-out evaluation can be approved.")
    client.set_model_version_tag(REGISTERED_MODEL_NAME, str(version), "release_approved", "true")


def get_model_alias(alias: str = "champion", *, client: Optional[Any] = None) -> Optional[str]:
    if client is None:
        from mlflow.tracking import MlflowClient

        client = MlflowClient()
    try:
        model = client.get_registered_model(REGISTERED_MODEL_NAME)
    except Exception:
        return None
    return str(model.aliases[alias]) if alias in model.aliases else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage C.R.A.M. model aliases in MLflow.")
    parser.add_argument("--version", required=True, help="Registered model version number.")
    parser.add_argument("--alias", choices=("candidate", "champion", "rollback"), default="candidate")
    parser.add_argument(
        "--approve", action="store_true",
        help="Record manual release approval before assigning the champion alias.",
    )
    args = parser.parse_args()
    if args.approve:
        approve_model_version(args.version)
    set_model_alias(args.version, alias=args.alias)
    print(f"{REGISTERED_MODEL_NAME} version {args.version} now has alias {args.alias!r}.")


if __name__ == "__main__":
    main()
