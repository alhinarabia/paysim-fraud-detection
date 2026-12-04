"""
FraudGuard - a small website that uses your trained XGBoost model
to check if a money transaction looks like FRAUD or SAFE.

How it works (simple version):
1. When the website starts, it loads two files from the "model" folder:
     - fraud_model.json  -> the trained XGBoost brain
     - preprocess.json   -> the numbers needed to prepare the input
                            (scaler mean/scale + transaction type codes)
2. The user fills the form on the web page.
3. We build the same 8 features you used in the notebook,
   scale them exactly like StandardScaler did, and ask the model.
4. We send back the fraud probability and show it on the page.
"""

import json
import os

import numpy as np
from flask import Flask, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model", "fraud_model.json")
PREPROCESS_PATH = os.path.join(BASE_DIR, "model", "preprocess.json")

# If the probability is >= this number, we call it FRAUD.
THRESHOLD = float(os.environ.get("FRAUD_THRESHOLD", "0.5"))

app = Flask(__name__)


# ---------------------------------------------------------------------------
# Load the model and the preprocessing information (only once, at start-up)
# ---------------------------------------------------------------------------
def load_artifacts():
    with open(PREPROCESS_PATH, "r") as f:
        info = json.load(f)

    import xgboost as xgb  # imported here so errors are clearer

    booster = xgb.Booster()
    booster.load_model(MODEL_PATH)
    return booster, info


def fraud_probability(row_scaled):
    """Ask the XGBoost model: how likely is this row to be fraud? (0.0 - 1.0)"""
    import xgboost as xgb

    return float(MODEL.predict(xgb.DMatrix(row_scaled))[0])


try:
    MODEL, INFO = load_artifacts()
    LOAD_ERROR = None
except Exception as exc:  # the site still opens and shows a helpful message
    MODEL, INFO = None, None
    LOAD_ERROR = str(exc)
    print("WARNING: model could not be loaded ->", LOAD_ERROR)


TRANSACTION_TYPES = ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
NUMBER_FIELDS = [
    "step",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
]


def build_features(data):
    """Turn the form data into the scaled feature row the model expects."""
    tx_type = str(data.get("type", "")).upper()
    if tx_type not in INFO["type_mapping"]:
        raise ValueError(f"Unknown transaction type: {tx_type}")

    values = {}
    for field in NUMBER_FIELDS:
        raw = data.get(field, "")
        try:
            values[field] = float(raw)
        except (TypeError, ValueError):
            raise ValueError(f"'{field}' must be a number")
        if values[field] < 0:
            raise ValueError(f"'{field}' cannot be negative")

    values["type"] = INFO["type_mapping"][tx_type]

    # Same extra feature you made in the notebook
    values["origin_diff"] = values["newbalanceOrig"] - (
        values["oldbalanceOrg"] - values["amount"]
    )

    row = np.array([[values[col] for col in INFO["feature_order"]]], dtype=float)

    # Same as StandardScaler.transform(): (x - mean) / scale
    mean = np.array(INFO["scaler_mean"], dtype=float)
    scale = np.array(INFO["scaler_scale"], dtype=float)
    row_scaled = (row - mean) / scale
    return row_scaled, values


def predict(data):
    row_scaled, values = build_features(data)
    prob = fraud_probability(row_scaled)
    return {
        "fraud_probability": round(prob, 4),
        "is_fraud": prob >= THRESHOLD,
        "threshold": THRESHOLD,
        "origin_diff": round(values["origin_diff"], 2),
    }


# ---------------------------------------------------------------------------
# Web pages and API
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    return render_template(
        "index.html",
        types=TRANSACTION_TYPES,
        model_ready=MODEL is not None,
        load_error=LOAD_ERROR,
    )


@app.route("/api/predict", methods=["POST"])
def api_predict():
    if MODEL is None:
        return jsonify({"error": "Model is not loaded on the server."}), 503
    data = request.get_json(silent=True) or request.form.to_dict()
    try:
        return jsonify(predict(data))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/health")
def health():
    """Render uses this to check that the website is alive."""
    return jsonify({"status": "ok", "model_loaded": MODEL is not None})


if __name__ == "__main__":
    # Used only when you run "python app.py" on your own computer
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
