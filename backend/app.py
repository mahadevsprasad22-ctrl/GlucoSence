"""Production-oriented Flask REST API for diabetes risk prediction."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import joblib
import pandas as pd
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / os.getenv("MODEL_FILE", "diabetes_model.pkl")
IMPUTATION_PATH = BASE_DIR / "preprocessing_metadata.json"
METADATA_PATH = BASE_DIR / "model_metadata.json"
FEATURES = ["Pregnancies", "Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI", "DiabetesPedigreeFunction", "Age"]
ZERO_AS_MISSING = ("Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI")
NUMERIC_RANGES = {
    "Pregnancies": (0, 20), "Glucose": (1, 400), "BloodPressure": (1, 250),
    "SkinThickness": (0, 100), "Insulin": (0, 900), "BMI": (1, 80),
    "DiabetesPedigreeFunction": (0, 3), "Age": (1, 120),
}

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(), format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("diabetes.api")
app = Flask(__name__)
allowed_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",")]
CORS(app, resources={r"/*": {"origins": allowed_origins}})
model = None
imputation_medians = None
model_metadata = None


def error_response(status: int, code: str, message: str):
    return jsonify(error={"code": code, "message": message}, request_id=g.get("request_id")), status


@app.before_request
def start_request():
    g.request_id = request.headers.get("X-Request-ID", str(uuid4()))
    g.started_at = perf_counter()


@app.after_request
def log_request(response):
    elapsed_ms = round((perf_counter() - g.get("started_at", perf_counter())) * 1000, 2)
    response.headers["X-Request-ID"] = g.request_id
    response.headers["X-Response-Time-Ms"] = str(elapsed_ms)
    logger.info("request_completed request_id=%s method=%s path=%s status=%s duration_ms=%s", g.request_id, request.method, request.path, response.status_code, elapsed_ms)
    return response


@app.errorhandler(HTTPException)
def handle_http_exception(error: HTTPException):
    return error_response(error.code or 500, "http_error", error.description)


@app.errorhandler(Exception)
def handle_exception(error: Exception):
    logger.exception("unhandled_error request_id=%s", g.get("request_id"))
    return error_response(500, "internal_error", "Prediction service encountered an unexpected error.")


def load_json(path: Path, artifact_name: str) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"{artifact_name} is missing. Run train_model.py before starting the API.")
    return json.loads(path.read_text(encoding="utf-8"))


def get_model():
    global model
    if model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError("Model artifact is missing. Run train_model.py before starting the API.")
        model = joblib.load(MODEL_PATH)
        logger.info("model_loaded path=%s", MODEL_PATH)
    return model


def get_imputation_medians() -> dict[str, float]:
    global imputation_medians
    if imputation_medians is None:
        imputation_medians = load_json(IMPUTATION_PATH, "Preprocessing artifact")
    return imputation_medians


def get_metadata() -> dict:
    global model_metadata
    if model_metadata is None:
        model_metadata = load_json(METADATA_PATH, "Model metadata artifact")
    return model_metadata


def validate_payload(payload: object) -> dict[str, float]:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    missing = [feature for feature in FEATURES if feature not in payload]
    if missing:
        raise ValueError("Missing required fields: " + ", ".join(missing))
    values = {}
    for feature in FEATURES:
        if isinstance(payload[feature], bool):
            raise ValueError(f"{feature} must be a number.")
        try:
            value = float(payload[feature])
        except (TypeError, ValueError):
            raise ValueError(f"{feature} must be a number.") from None
        lower, upper = NUMERIC_RANGES[feature]
        if not lower <= value <= upper:
            raise ValueError(f"{feature} must be between {lower} and {upper}.")
        values[feature] = value
    return values


@app.get("/")
def status():
    return jsonify(status="running")


@app.get("/health")
def health():
    try:
        metadata = get_metadata()
        return jsonify(status="healthy", model_version=metadata["version"], model=metadata["selected_model"])
    except FileNotFoundError as error:
        return error_response(503, "model_unavailable", str(error))


@app.post("/predict")
def predict():
    try:
        values = validate_payload(request.get_json(silent=True))
        medians = get_imputation_medians()
        for feature in ZERO_AS_MISSING:
            if values[feature] == 0:
                values[feature] = medians[feature]
        frame = pd.DataFrame([values], columns=FEATURES)
        probability = float(get_model().predict_proba(frame)[0][1])
        return jsonify(prediction="Positive" if probability >= 0.5 else "Negative", probability=round(probability, 4))
    except ValueError as error:
        return error_response(400, "validation_error", str(error))
    except FileNotFoundError as error:
        return error_response(503, "model_unavailable", str(error))


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "").lower() == "true")
