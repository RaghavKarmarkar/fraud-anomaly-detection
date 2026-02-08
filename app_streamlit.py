from pathlib import Path
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fraud_anomaly.pipeline import detect_anomalies_dataframe


st.set_page_config(page_title="Transaction Anomaly Detection", layout="wide")

st.title("Transaction Anomaly Detection (CSV)")

uploaded = st.file_uploader("Upload a CSV of transactions", type=["csv"])

if uploaded is None:
    st.info("Upload a CSV to get started.")
    st.stop()

try:
    df = pd.read_csv(uploaded)
except Exception as e:
    st.error(f"Could not read CSV: {e}")
    st.stop()

st.subheader("Preview")
st.dataframe(df.head(50), use_container_width=True)

with st.sidebar:
    st.header("Settings")
    contamination = st.slider("Contamination (expected anomaly rate)", 0.001, 0.2, 0.02, 0.001)

    view_mode = st.radio(
        "Results view",
        options=["Flagged only", "All transactions"],
        index=0,
    )

    min_score = st.number_input(
        "Minimum anomaly score (optional)",
        min_value=0.0,
        value=0.0,
        step=0.01,
    )

    max_rows = st.slider("Max rows to display", 50, 2000, 200, 50)

    all_cols = list(df.columns)
    id_columns = st.multiselect(
        "ID columns (excluded from features)",
        options=all_cols,
        default=[c for c in ["transaction_id", "customer_id"] if c in all_cols],
    )

    feature_mode = st.radio("Feature selection", options=["Auto", "Manual"], horizontal=True)
    if feature_mode == "Manual":
        feature_columns = st.multiselect("Feature columns", options=all_cols, default=[c for c in all_cols if c not in id_columns])
    else:
        feature_columns = None

run = st.button("Run anomaly detection", type="primary")

if not run:
    st.stop()

try:
    out = detect_anomalies_dataframe(
        df,
        contamination=float(contamination),
        id_columns=id_columns,
        feature_columns=feature_columns,
    )
except Exception as e:
    st.error(f"Detection failed: {e}")
    st.stop()

st.subheader("Results")

col1, col2, col3 = st.columns(3)
col1.metric("Rows", len(out))
col2.metric("Flagged anomalies", int(out["is_anomaly"].sum()))
col3.metric("Flagged %", float(out["is_anomaly"].mean() * 100.0))

if "is_fraud" in out.columns:
    labeled = out["is_fraud"].isin([0, 1, True, False])
    if bool(labeled.any()):
        y_true = out.loc[labeled, "is_fraud"].astype(int)
        y_pred = out.loc[labeled, "is_anomaly"].astype(int)
        tp = int(((y_true == 1) & (y_pred == 1)).sum())
        fp = int(((y_true == 0) & (y_pred == 1)).sum())
        fn = int(((y_true == 1) & (y_pred == 0)).sum())
        tn = int(((y_true == 0) & (y_pred == 0)).sum())

        c4, c5, c6, c7 = st.columns(4)
        c4.metric("TP", tp)
        c5.metric("FP", fp)
        c6.metric("FN", fn)
        c7.metric("TN", tn)

sort_cols = [c for c in ["anomaly_score", "timestamp", "amount"] if c in out.columns]
sort_by = st.selectbox("Sort by", options=sort_cols if sort_cols else ["anomaly_score"])
ascending = st.checkbox("Ascending", value=False)

filtered = out
filtered = filtered[filtered["anomaly_score"] >= float(min_score)]
if view_mode == "Flagged only":
    filtered = filtered[filtered["is_anomaly"]]

display_df = filtered.sort_values(sort_by, ascending=ascending).head(int(max_rows))

st.dataframe(display_df, use_container_width=True)

csv_bytes = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download CSV (current view)",
    data=csv_bytes,
    file_name="transactions_anomaly_results.csv",
    mime="text/csv",
)
