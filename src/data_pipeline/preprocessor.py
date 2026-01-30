"""
Data Preprocessing Pipeline

Handles data cleaning, encoding, and feature preparation for model training.
"""

from typing import Tuple
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split


class ChurnDataPreprocessor:
    """
    Preprocesses customer data for churn prediction modeling.

    Handles:
    - Target variable cleaning and encoding
    - One-hot encoding of categorical features
    - Feature selection and leakage prevention
    - Train-test splitting with stratification
    """

    def __init__(self, test_size: float = 0.2, random_state: int = 42):
        """
        Initialize the preprocessor.

        Args:
            test_size: Proportion of data for testing (default: 0.2)
            random_state: Random seed for reproducibility
        """
        self.test_size = test_size
        self.random_state = random_state
        self.feature_columns = None

    @staticmethod
    def clean_target(value) -> int:
        """
        Clean and encode churn target variable.

        Handles various formats: 'Yes'/'No', True/False, 1/0, etc.

        Args:
            value: Raw churn value

        Returns:
            Binary encoded value (0 or 1)
        """
        s = str(value).strip().lower()
        if s in ['yes', 'true', '1']:
            return 1
        if s in ['no', 'false', '0']:
            return 0
        return 0

    def preprocess(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Full preprocessing pipeline.

        Args:
            df: Raw customer DataFrame

        Returns:
            Tuple of (features DataFrame, target Series)
        """
        print("\n🛠️ Starting Preprocessing Pipeline...")

        # 1. Clean target variable
        y = df['Churn'].apply(self.clean_target)
        print(f"   Target Distribution: {y.value_counts().to_dict()}")

        # 2. Drop leakage columns and identifiers
        drop_cols = [c for c in df.columns if 'churn' in c.lower()]
        drop_cols += ['customerID', 'TotalCharges']

        X = df.drop(drop_cols, axis=1, errors='ignore')

        # 3. One-hot encode categorical features
        X = pd.get_dummies(X, drop_first=True)
        self.feature_columns = X.columns.tolist()

        print(f"   Features Created: {X.shape[1]} columns")
        print(f"✅ Preprocessing Complete")

        return X, y

    def split_data(self, X: pd.DataFrame, y: pd.Series) -> Tuple:
        """
        Split data into train and test sets with stratification.

        Args:
            X: Features DataFrame
            y: Target Series

        Returns:
            Tuple of (X_train, X_test, y_train, y_test)
        """
        X_train, X_test, y_train, y_test = train_test_split(
            X, y,
            test_size=self.test_size,
            random_state=self.random_state,
            stratify=y
        )

        print(f"   Train Set: {X_train.shape[0]} samples")
        print(f"   Test Set: {X_test.shape[0]} samples")

        return X_train, X_test, y_train, y_test
