"""
Configuration Management

Centralized configuration for the churn prediction pipeline.
"""

import yaml
from pathlib import Path
from typing import Dict, Any


class Config:
    """
    Configuration manager for the churn prediction pipeline.

    Loads settings from YAML config file or provides sensible defaults.
    """

    def __init__(self, config_path: str = None):
        """
        Initialize configuration.

        Args:
            config_path: Path to YAML config file (optional)
        """
        self.config = self._load_defaults()

        if config_path and Path(config_path).exists():
            with open(config_path, 'r') as f:
                user_config = yaml.safe_load(f)
                self.config.update(user_config)

    @staticmethod
    def _load_defaults() -> Dict[str, Any]:
        """Load default configuration values."""
        return {
            'project': {
                'name': 'ChurnGuard',
                'version': '1.0.0'
            },
            'gcp': {
                'project_id': 'your-gcp-project',
                'region': 'us-central1',
                'dataset_name': 'telco_retention',
                'table_name': 'raw_customers'
            },
            'model': {
                'test_size': 0.2,
                'random_state': 42,
                'xgboost': {
                    'n_estimators': 100,
                    'max_depth': 3,
                    'eval_metric': 'logloss'
                },
                'random_forest': {
                    'n_estimators': 100,
                    'max_depth': 5
                }
            },
            'ltv': {
                'penalizer_coef': 0.1,
                'time_horizon_months': 12
            },
            'deployment': {
                'endpoint_name': 'churn-prediction-endpoint',
                'machine_type': 'n1-standard-2',
                'container_uri': 'us-docker.pkg.dev/vertex-ai/prediction/sklearn-cpu.1-0:latest'
            }
        }

    def get(self, key_path: str, default=None):
        """
        Get configuration value using dot notation.

        Args:
            key_path: Configuration key path (e.g., 'gcp.project_id')
            default: Default value if key not found

        Returns:
            Configuration value

        Example:
            >>> config = Config()
            >>> config.get('gcp.region')
            'us-central1'
        """
        keys = key_path.split('.')
        value = self.config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def update(self, key_path: str, value: Any):
        """
        Update configuration value.

        Args:
            key_path: Configuration key path
            value: New value
        """
        keys = key_path.split('.')
        config = self.config

        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        config[keys[-1]] = value

    def to_dict(self) -> Dict:
        """Return full configuration as dictionary."""
        return self.config.copy()
