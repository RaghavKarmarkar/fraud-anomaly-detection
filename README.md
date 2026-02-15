# Fraud / Transaction Anomaly Detection (CSV)

A small, shareable Python project that flags unusual customer transactions from a CSV using **unsupervised anomaly detection** (Isolation Forest).

## What you get

- **CLI** to run anomaly detection on a CSV and write results to a new CSV
- **Streamlit app** for easy file upload + download of flagged output
- A simple preprocessing pipeline (numeric scaling + categorical one-hot encoding)

## Installation

## Prerequisites (software)

Install these first:

- **Python 3.11+**
  - macOS: install from https://www.python.org/downloads/ (or use Homebrew)
  - Windows: install from python.org and ensure “Add python to PATH” is checked
- **pip** (comes with Python)
- (Optional) **git** if you plan to clone/share via GitHub

Verify you have Python:

```bash
python3 --version
python3 -m pip --version
```

## Setup (step-by-step)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
```

If you are on Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

## Project layout

```text
fraud-simple-anomaly-detection/
  app_streamlit.py
  fraud_anomaly/
    __init__.py
    __main__.py
    pipeline.py
  sample_data/
    transactions_sample.csv
  requirements.txt
  README.md
  README.pdf
  render_readme_pdf.py
```

- **`app_streamlit.py`**: Streamlit UI. Upload a CSV, run detection, view flagged transactions, download results.
- **`fraud_anomaly/pipeline.py`**: Core anomaly detection logic.
  - Reads a DataFrame
  - Adds timestamp-derived features (`tx_hour`, `tx_dayofweek`, `tx_is_weekend`)
  - Preprocesses features (imputation, scaling, one-hot encoding)
  - Fits `IsolationForest` and outputs `anomaly_score` + `is_anomaly`
- **`fraud_anomaly/__main__.py`**: CLI entrypoint (`python -m fraud_anomaly detect ...`).
- **`fraud_anomaly/__init__.py`**: Package exports.
- **`sample_data/transactions_sample.csv`**: Example input matching the expected schema.
- **`requirements.txt`**: Python dependencies.
- **`render_readme_pdf.py`**: Generates `README.pdf` from `README.md`.

## Input CSV

Your CSV can contain any columns. A common fraud dataset schema is:

`transaction_id,timestamp,customer_id,amount,card_id,ip_address,geo_location,merchant_category,entry_mode,dist_from_home,is_fraud`

Notes:

- `is_fraud` is treated as an optional label column and is **automatically excluded** from features (this project is unsupervised by default).
- `timestamp` is converted into derived features (`tx_hour`, `tx_dayofweek`, `tx_is_weekend`) and the raw `timestamp` column is excluded from the model features.

The detector will:

- Use all **non-ID columns** as features by default
- One-hot encode categorical columns
- Scale numeric columns
- Impute missing values (median for numeric, most-frequent for categorical)

## Run via CLI

This runs the detector on a CSV and writes a new CSV with `anomaly_score` and `is_anomaly`.

```bash
python -m fraud_anomaly detect \
  --input sample_data/transactions_sample.csv \
  --output outputs/flagged.csv \
  --contamination 0.02
```

## Run the Streamlit app

This opens a UI to upload a CSV and view/download flagged transactions.

```bash
streamlit run app_streamlit.py
```

Then open the URL printed in your terminal (typically `http://localhost:8501`).

To stop the server, press `Ctrl+C` in the terminal where Streamlit is running.

## Output columns

The output CSV contains your original columns plus:

- `anomaly_score` (higher means more anomalous)
- `is_anomaly` (true/false)

## Notes

- `contamination` is the expected anomaly rate (e.g. `0.01` = ~1% flagged)
- This is meant as a starter project; you can extend it with per-customer baselines, time-window features, or rules.

## Troubleshooting

- If you see `ModuleNotFoundError: No module named 'sklearn'` (or `pandas`, etc.), you are not using the project virtual environment.
  - Make sure you ran `source .venv/bin/activate` (or Windows activation) before `streamlit run ...`.
- If `python` is not found on macOS/Linux, use `python3`.
