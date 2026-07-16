"""Train and persist the best diabetes classifier from the Pima dataset."""
from __future__ import annotations

from datetime import UTC, datetime
import json
import logging
import os
from pathlib import Path

import joblib
import pandas as pd
from sklearn import __version__ as sklearn_version
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

BASE_DIR = Path(__file__).resolve().parent
DATASET = BASE_DIR / os.getenv("DATASET_FILE", "diabetes.csv")
MODEL_PATH = BASE_DIR / os.getenv("MODEL_FILE", "diabetes_model.pkl")
SCALER_PATH = BASE_DIR / os.getenv("SCALER_FILE", "scaler.pkl")
METRICS_PATH = BASE_DIR / "model_metrics.json"
IMPUTATION_PATH = BASE_DIR / "preprocessing_metadata.json"
MODEL_METADATA_PATH = BASE_DIR / "model_metadata.json"
MODEL_VERSION = os.getenv("MODEL_VERSION", "1.0.0")
RANDOM_STATE = int(os.getenv("RANDOM_STATE", "42"))
TEST_SIZE = float(os.getenv("TEST_SIZE", "0.2"))
COLUMNS = ["Pregnancies", "Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI", "DiabetesPedigreeFunction", "Age", "Outcome"]
ZERO_AS_MISSING = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("diabetes.training")


def load_data() -> tuple[pd.DataFrame, pd.Series, dict[str, float]]:
    if not DATASET.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET}")
    data = pd.read_csv(DATASET, header=None, names=COLUMNS)
    if data.shape[1] != len(COLUMNS) or data.empty:
        raise ValueError("diabetes.csv must contain non-empty rows with eight features and an Outcome column.")
    data[ZERO_AS_MISSING] = data[ZERO_AS_MISSING].replace(0, pd.NA)
    medians = {name: float(value) for name, value in data[ZERO_AS_MISSING].median().items()}
    data[ZERO_AS_MISSING] = data[ZERO_AS_MISSING].fillna(medians)
    logger.info("dataset_loaded rows=%d columns=%d", len(data), len(data.columns))
    return data.drop(columns="Outcome"), data["Outcome"], medians


def evaluate(y_true: pd.Series, predicted: object) -> dict[str, float]:
    return {
        "accuracy": round(accuracy_score(y_true, predicted), 4),
        "precision": round(precision_score(y_true, predicted, zero_division=0), 4),
        "recall": round(recall_score(y_true, predicted, zero_division=0), 4),
        "f1": round(f1_score(y_true, predicted, zero_division=0), 4),
    }


def main() -> None:
    features, target, medians = load_data()
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=target
    )
    candidates = {
        "logistic_regression": LogisticRegression(max_iter=2000, random_state=RANDOM_STATE),
        "random_forest": RandomForestClassifier(n_estimators=400, random_state=RANDOM_STATE, class_weight="balanced"),
        "decision_tree": DecisionTreeClassifier(random_state=RANDOM_STATE, class_weight="balanced"),
        "svm": SVC(probability=True, random_state=RANDOM_STATE, class_weight="balanced"),
        "knn": KNeighborsClassifier(n_neighbors=15),
    }

    results, best_name, best_pipeline, best_f1 = {}, None, None, -1.0
    for name, classifier in candidates.items():
        pipeline = Pipeline([("scaler", StandardScaler()), ("classifier", classifier)])
        pipeline.fit(x_train, y_train)
        metrics = evaluate(y_test, pipeline.predict(x_test))
        results[name] = metrics
        logger.info("model_evaluated model=%s accuracy=%.4f precision=%.4f recall=%.4f f1=%.4f", name, metrics["accuracy"], metrics["precision"], metrics["recall"], metrics["f1"])
        if metrics["f1"] > best_f1:
            best_name, best_pipeline, best_f1 = name, pipeline, metrics["f1"]

    assert best_pipeline is not None and best_name is not None
    best_pipeline.fit(features, target)
    generated_at = datetime.now(UTC).isoformat()
    joblib.dump(best_pipeline, MODEL_PATH)
    joblib.dump(best_pipeline.named_steps["scaler"], SCALER_PATH)
    METRICS_PATH.write_text(json.dumps({"selected_model": best_name, "results": results}, indent=2), encoding="utf-8")
    IMPUTATION_PATH.write_text(json.dumps(medians, indent=2), encoding="utf-8")
    metadata = {"version": MODEL_VERSION, "selected_model": best_name, "trained_at": generated_at, "dataset_rows": len(features), "features": COLUMNS[:-1], "scikit_learn_version": sklearn_version, "metrics": results[best_name]}
    MODEL_METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("training_completed model=%s version=%s model_path=%s", best_name, MODEL_VERSION, MODEL_PATH)
    print(json.dumps({"selected_model": best_name, "results": results}, indent=2))


if __name__ == "__main__":
    main()
