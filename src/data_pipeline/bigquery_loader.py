"""
BigQuery Data Loader

Handles data extraction from BigQuery with proper type casting and null handling.
"""

from typing import Optional
from google.cloud import bigquery
import pandas as pd


class BigQueryDataLoader:
    """
    Loads customer churn data from BigQuery with automatic type handling.

    Attributes:
        project_id (str): GCP project ID
        dataset_name (str): BigQuery dataset name
        table_name (str): BigQuery table name
    """

    def __init__(self, project_id: str, dataset_name: str = "telco_retention",
                 table_name: str = "raw_customers"):
        """
        Initialize the BigQuery data loader.

        Args:
            project_id: GCP project ID
            dataset_name: BigQuery dataset containing customer data
            table_name: Table name with raw customer records
        """
        self.project_id = project_id
        self.dataset_name = dataset_name
        self.table_name = table_name
        self.client = bigquery.Client(project=project_id)

    def load_data(self) -> pd.DataFrame:
        """
        Load customer data from BigQuery with proper type casting.

        Handles TotalCharges conversion to FLOAT64 and null coalescing.

        Returns:
            DataFrame containing customer records with proper types

        Example:
            >>> loader = BigQueryDataLoader("my-gcp-project")
            >>> df = loader.load_data()
            >>> print(df.shape)
            (7043, 21)
        """
        query = f"""
        SELECT * EXCEPT(TotalCharges),
            COALESCE(SAFE_CAST(TotalCharges AS FLOAT64), 0.0) AS TotalCharges
        FROM `{self.project_id}.{self.dataset_name}.{self.table_name}`
        """

        print(f"🔄 Loading data from BigQuery: {self.dataset_name}.{self.table_name}")
        df = self.client.query(query).to_dataframe()
        print(f"✅ Data Loaded: {df.shape[0]} rows, {df.shape[1]} columns")

        return df

    def validate_schema(self, df: pd.DataFrame) -> bool:
        """
        Validate that loaded data has expected columns.

        Args:
            df: DataFrame to validate

        Returns:
            True if schema is valid, False otherwise
        """
        required_columns = ['customerID', 'tenure', 'MonthlyCharges', 'Churn']
        missing_cols = [col for col in required_columns if col not in df.columns]

        if missing_cols:
            print(f"⚠️ Missing required columns: {missing_cols}")
            return False

        print("✅ Schema validation passed")
        return True
