# =====================================================================
# ADD THIS AS THE VERY LAST CELL IN YOUR KAGGLE NOTEBOOK, THEN RUN IT.
# It saves your best model (xgb1) + the scaler numbers into 2 small files.
# Afterwards download them from the "Output" panel on the right side.
# =====================================================================
import json
import os

import xgboost

os.makedirs("/kaggle/working/model", exist_ok=True)

# 1) The trained model
xgb1.save_model("/kaggle/working/model/fraud_model.json")

# 2) Everything the website needs to prepare new data the same way
info = {
    "feature_order": list(X.columns),                 # column order used in training
    "scaler_mean": scaler.mean_.tolist(),             # from StandardScaler
    "scaler_scale": scaler.scale_.tolist(),           # from StandardScaler
    "type_mapping": {str(c): int(i) for i, c in enumerate(le.classes_)},  # from LabelEncoder
    "xgboost_version": xgboost.__version__,
}
with open("/kaggle/working/model/preprocess.json", "w") as f:
    json.dump(info, f, indent=2)

print("Saved! Feature order:", info["feature_order"])
print("Type mapping:", info["type_mapping"])
print("Files:", os.listdir("/kaggle/working/model"))
