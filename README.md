# 🛡️ FraudGuard — Transaction Fraud Checker

A website that uses a machine-learning model (XGBoost) to check if a mobile money
transaction looks like **fraud** or **safe**. Trained on the
[PaySim dataset](https://www.kaggle.com/datasets/ealaxi/paysim1).

**Live demo:**(https://paysim-fraud-detection-tckz.onrender.com)
## Project folders

```
fraud-detector/
├── app.py                 ← the Python server (Flask)
├── requirements.txt       ← list of libraries Render must install
├── render.yaml            ← settings for Render
├── .python-version        ← tells Render to use Python 3.12
├── .gitignore             ← files Git must NOT upload
├── README.md              ← this file
├── model/
│   ├── fraud_model.json   ← your trained XGBoost model (from Kaggle)
│   └── preprocess.json    ← scaler + type codes (from Kaggle)
├── templates/
│   └── index.html         ← the web page
├── static/
│   ├── style.css          ← colors and layout
│   └── script.js          ← makes the page interactive
└── notebook/
    ├── fraud_detection.ipynb   ← your training notebook
    └── export_model_cell.py    ← the cell that creates the model files
```

## Run it on your computer

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac / Linux:
source venv/bin/activate

pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

## How the model works

- **Features (8):** step, type, amount, oldbalanceOrg, newbalanceOrig,
  oldbalanceDest, newbalanceDest, origin_diff
- **origin_diff** = newbalanceOrig − (oldbalanceOrg − amount)
- Inputs are scaled with the StandardScaler values saved from training.
- Model: XGBoost, 500 trees, `scale_pos_weight=30` (because fraud is rare).

## API

`POST /api/predict` with JSON:

```json
{"type": "TRANSFER", "step": 1, "amount": 181, "oldbalanceOrg": 181,
 "newbalanceOrig": 0, "oldbalanceDest": 0, "newbalanceDest": 0}
```

Answer:

```json
{"fraud_probability": 0.98, "is_fraud": true, "threshold": 0.5, "origin_diff": 0.0}
```

_This is a student learning project, not a real banking tool._
