from __future__ import annotations

import mlflow


class MLflowRegistryClient:
    def __init__(self, tracking_uri: str) -> None:
        mlflow.set_tracking_uri(tracking_uri)

    def register_artifact(self, name: str, run_id: str, path: str) -> None:
        model_uri = f"runs:/{run_id}/{path}"
        mlflow.register_model(model_uri=model_uri, name=name)
