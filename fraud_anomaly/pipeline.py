from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


@dataclass(frozen=True)
class DetectionConfig:
    contamination: float = 0.01
    random_state: int = 42
    id_columns: tuple[str, ...] = (
        "transaction_id",
        "customer_id",
    )
    ignore_columns: tuple[str, ...] = (
        "is_anomaly",
        "anomaly_score",
        "is_fraud",
    )
    timestamp_column: str = "timestamp"


def _infer_feature_columns(df: pd.DataFrame, config: DetectionConfig) -> list[str]:
    excluded = set(config.id_columns) | set(config.ignore_columns)
    excluded.add(config.timestamp_column)
    cols: list[str] = [c for c in df.columns if c not in excluded]
    return cols


def _add_timestamp_features(df: pd.DataFrame, *, timestamp_column: str) -> pd.DataFrame:
    if timestamp_column not in df.columns:
        return df

    out = df.copy()
    ts = pd.to_datetime(out[timestamp_column], errors="coerce", utc=True)
    out["tx_hour"] = ts.dt.hour
    out["tx_dayofweek"] = ts.dt.dayofweek
    out["tx_is_weekend"] = ts.dt.dayofweek.isin([5, 6]).astype(int)
    return out


def _build_model(df_features: pd.DataFrame, config: DetectionConfig) -> Pipeline:
    numeric_cols = [c for c in df_features.columns if pd.api.types.is_numeric_dtype(df_features[c])]
    categorical_cols = [c for c in df_features.columns if c not in numeric_cols]

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler(with_mean=False)),
                    ]
                ),
                numeric_cols,
            ),
            (
                "cat",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "onehot",
                            OneHotEncoder(
                                handle_unknown="infrequent_if_exist",
                                min_frequency=10,
                            ),
                        ),
                    ]
                ),
                categorical_cols,
            ),
        ],
        remainder="drop",
        sparse_threshold=0.3,
    )

    model = IsolationForest(
        n_estimators=300,
        contamination=config.contamination,
        random_state=config.random_state,
        n_jobs=-1,
    )

    return Pipeline(
        steps=[
            ("preprocess", preprocessor),
            ("model", model),
        ]
    )


def detect_anomalies_dataframe(
    df: pd.DataFrame,
    *,
    contamination: float = 0.01,
    id_columns: Optional[Iterable[str]] = None,
    feature_columns: Optional[Iterable[str]] = None,
    random_state: int = 42,
) -> pd.DataFrame:
    config = DetectionConfig(
        contamination=contamination,
        random_state=random_state,
        id_columns=tuple(id_columns) if id_columns is not None else DetectionConfig.id_columns,
    )

    df_with_features = _add_timestamp_features(df, timestamp_column=config.timestamp_column)

    if feature_columns is None:
        feature_cols = _infer_feature_columns(df_with_features, config)
    else:
        feature_cols = list(feature_columns)

    if len(feature_cols) == 0:
        raise ValueError("No feature columns found. Provide --feature-columns or ensure CSV has non-ID columns.")

    df_features = df_with_features[feature_cols].copy()

    pipeline = _build_model(df_features, config)
    pipeline.fit(df_features)

    iso: IsolationForest = pipeline.named_steps["model"]
    X_transformed = pipeline.named_steps["preprocess"].transform(df_features)

    # IsolationForest: lower scores are more abnormal. We invert so higher = more anomalous.
    raw_score = iso.score_samples(X_transformed)
    anomaly_score = (-raw_score).astype(float)

    preds = iso.predict(X_transformed)
    is_anomaly = preds == -1

    out = df.copy()
    out["anomaly_score"] = anomaly_score
    out["is_anomaly"] = is_anomaly

    return out


def detect_anomalies_csv(
    input_csv: str | Path,
    output_csv: str | Path,
    *,
    contamination: float = 0.01,
    id_columns: Optional[Iterable[str]] = None,
    feature_columns: Optional[Iterable[str]] = None,
    random_state: int = 42,
) -> Path:
    input_csv = Path(input_csv)
    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_csv)

    out = detect_anomalies_dataframe(
        df,
        contamination=contamination,
        id_columns=id_columns,
        feature_columns=feature_columns,
        random_state=random_state,
    )

    out.to_csv(output_csv, index=False)
    return output_csv
