"""Verify local MLflow server tracking, filesystem artifacts, and model registry.

All tracking data is created under an isolated temporary directory and removed
after the local server exits gracefully. No project data or network service is
used. Requires requirements-mlops.txt and the repository's scikit-learn stack.
"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import uuid


def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def stop_gracefully(process: subprocess.Popen, timeout: float = 20) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        process.send_signal(signal.CTRL_BREAK_EVENT)
    else:
        process.send_signal(signal.SIGINT)
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(
            f"Local MLflow server PID {process.pid} did not stop gracefully; "
            "the isolated verification directory was retained."
        ) from error


def remove_temporary_data(data_root: Path, attempts: int = 12) -> None:
    last_error = None
    for _ in range(attempts):
        try:
            shutil.rmtree(data_root)
            return
        except PermissionError as error:
            last_error = error
            time.sleep(0.25)
    raise RuntimeError(f"Could not remove isolated MLflow test data at {data_root}: {last_error}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        import mlflow
        import mlflow.sklearn
        import requests
        from mlflow.tracking import MlflowClient
        from sklearn.dummy import DummyClassifier
    except ImportError as error:
        raise SystemExit(
            "Install local MLflow verification dependencies with: "
            "python -m pip install -r requirements-mlops.txt"
        ) from error

    data_root = Path(tempfile.mkdtemp(prefix="cram-local-mlflow-"))
    artifacts_root = data_root / "artifacts"
    artifacts_root.mkdir()
    database = data_root / "tracking.db"
    uri = f"sqlite:///{database.resolve().as_posix()}"
    artifact_uri = artifacts_root.resolve().as_uri()
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    command = [
        sys.executable,
        "-m", "mlflow", "server",
        "--backend-store-uri", uri,
        "--default-artifact-root", artifact_uri,
        "--no-serve-artifacts",
        "--host", "127.0.0.1",
        "--port", str(port),
        "--workers", "1",
    ]
    server_env = os.environ.copy()
    for name in ("MLFLOW_TRACKING_TOKEN", "MLFLOW_TRACKING_USERNAME", "MLFLOW_TRACKING_PASSWORD"):
        server_env.pop(name, None)
    server_env["PYTHONUNBUFFERED"] = "1"
    log_path = data_root / "server.log"
    server_log = log_path.open("w", encoding="utf-8")
    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    server = subprocess.Popen(
        command,
        cwd=Path(__file__).resolve().parents[1],
        env=server_env,
        stdin=subprocess.DEVNULL,
        stdout=server_log,
        stderr=subprocess.STDOUT,
        creationflags=creationflags,
        start_new_session=os.name != "nt",
    )
    stopped = False
    try:
        deadline = time.monotonic() + 90
        last_status = "not ready"
        while time.monotonic() < deadline:
            if server.poll() is not None:
                server_log.flush()
                raise RuntimeError(f"Local MLflow server exited early; see isolated log at {log_path}.")
            try:
                response = requests.get(f"{base_url}/health", timeout=2)
                if response.status_code == 200:
                    break
                last_status = f"HTTP {response.status_code}"
            except requests.RequestException as error:
                last_status = str(error)
            time.sleep(0.5)
        else:
            raise RuntimeError(f"Local MLflow server was not ready: {last_status}; see {log_path}.")

        mlflow.set_tracking_uri(base_url)
        client = MlflowClient(tracking_uri=base_url)
        suffix = uuid.uuid4().hex[:12]
        experiment_name = f"cram-local-verification-{suffix}"
        model_name = f"CRAMLocalVerification{suffix}"
        experiment = client.create_experiment(experiment_name)
        model_version = None
        try:
            model = DummyClassifier(strategy="most_frequent").fit([[0], [1]], [0, 1])
            artifact_file = data_root / "verification.txt"
            artifact_file.write_text("synthetic local MLflow artifact\n", encoding="utf-8")
            with mlflow.start_run(experiment_id=experiment, run_name="local-zero-cost-verification") as run:
                mlflow.log_param("verification", "synthetic-only")
                mlflow.log_metric("verification_score", 1.0)
                mlflow.log_artifact(str(artifact_file), artifact_path="verification")
                info = mlflow.sklearn.log_model(
                    sk_model=model,
                    name="dummy_candidate",
                    registered_model_name=model_name,
                )
                run_id = run.info.run_id

            stored = client.get_run(run_id)
            assert stored.data.params["verification"] == "synthetic-only"
            assert stored.data.metrics["verification_score"] == 1.0
            downloaded = Path(client.download_artifacts(run_id, "verification/verification.txt"))
            assert downloaded.read_text(encoding="utf-8") == artifact_file.read_text(encoding="utf-8")

            model_version = getattr(info, "registered_model_version", None)
            if model_version is None:
                versions = client.search_model_versions(f"name='{model_name}'")
                model_version = next(item.version for item in versions if item.run_id == run_id)
            registered = client.get_model_version(model_name, str(model_version))
            assert registered.run_id == run_id
            status = getattr(registered.status, "name", registered.status)
            assert status in {"READY", 1, 3}

            client.set_registered_model_alias(model_name, "candidate", str(model_version))
            alias = client.get_model_version_by_alias(model_name, "candidate")
            assert str(alias.version) == str(model_version)
            print("Local MLflow verified: experiment, run params/metrics, local artifact retrieval, model registration/version, and candidate alias.")
        finally:
            try:
                try:
                    client.delete_registered_model_alias(model_name, "candidate")
                except Exception:
                    pass
                for version in client.search_model_versions(f"name='{model_name}'"):
                    client.delete_model_version(model_name, version.version)
                try:
                    client.delete_registered_model(model_name)
                except Exception:
                    pass
                client.delete_experiment(experiment)
            except Exception as cleanup_error:
                print(f"MLflow test-record cleanup warning: {cleanup_error}", file=sys.stderr)
    finally:
        try:
            stop_gracefully(server)
            stopped = True
        finally:
            server_log.close()
            if stopped:
                remove_temporary_data(data_root)
            else:
                print(f"Retained isolated MLflow test data at {data_root}", file=sys.stderr)
    print("Local MLflow server stopped cleanly and isolated test data was removed.")


if __name__ == "__main__":
    main()
