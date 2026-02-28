# ml/data_prep.py
import logging
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from pathlib import Path

logger = logging.getLogger(__name__)

CATEGORICAL_COLS = ["type"]
DROP_COLS = ["nameOrig", "nameDest"]

def load_raw_data(csv_path: str | Path) -> pd.DataFrame:
    csv_path = Path(csv_path)
    logger.info(f"Loading raw data from {csv_path}")
    df = pd.read_csv(csv_path)
    logger.info(f"Loaded {df.shape[0]} rows, {df.shape[1]} columns")
    return df

def preprocess(df: pd.DataFrame, test_size: float = 0.2):
    """Encode, drop IDs, scale numerics, split X/y."""
    df = df.copy()

    # Encode transaction type as integer
    if "type" in df.columns:
        df["type"] = df["type"].astype("category").cat.codes

    for col in DROP_COLS:
        if col in df.columns:
            df.drop(columns=[col], inplace=True)

    # Target
    y = df["isFraud"].astype(int)
    X = df.drop(columns=["isFraud"])

    # One-hot encode low-cardinality non-numeric columns; drop very high-cardinality to avoid blowup
    non_numeric = X.select_dtypes(exclude=["number", "bool"]).columns.tolist()
    if non_numeric:
        low_card, high_card = [], []
        for col in non_numeric:
            uniq = X[col].nunique(dropna=True)
            if uniq <= 50:
                low_card.append(col)
            else:
                high_card.append(col)

        if high_card:
            logger.warning(
                "Dropping high-cardinality columns to prevent feature explosion",
                extra={"dropped_cols": high_card},
            )
            X = X.drop(columns=high_card)

        if low_card:
            logger.info("One-hot encoding non-numeric columns", extra={"cols": low_card})
            X = pd.get_dummies(X, columns=low_card, drop_first=True)

    if X.empty:
        raise ValueError("No features remaining after preprocessing.")

    numeric_cols = X.columns
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    return X_train, X_test, y_train, y_test, scaler, numeric_cols
