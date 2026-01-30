"""
Vertex AI Model Deployment

Handles model registration, versioning, and endpoint deployment on Google Cloud Vertex AI.
"""

from typing import Optional
from google.cloud import storage, aiplatform
import os


class VertexAIDeployer:
    """
    Manages the deployment lifecycle of ML models to Vertex AI.

    Handles:
    - Cloud Storage bucket creation and management
    - Model artifact upload
    - Vertex AI Model Registry integration
    - Endpoint deployment and management
    """

    def __init__(self, project_id: str, region: str = "us-central1"):
        """
        Initialize the Vertex AI deployer.

        Args:
            project_id: GCP project ID
            region: GCP region for resources (default: us-central1)
        """
        self.project_id = project_id
        self.region = region
        self.bucket_name = f"{project_id}-churn-models"

        # Initialize clients
        self.storage_client = storage.Client(project=project_id)
        aiplatform.init(project=project_id, location=region)

    def create_or_get_bucket(self) -> storage.Bucket:
        """
        Create Cloud Storage bucket if it doesn't exist.

        Returns:
            Cloud Storage bucket object
        """
        print(f"\n📦 Checking bucket: {self.bucket_name}")

        try:
            bucket = self.storage_client.get_bucket(self.bucket_name)
            print("✅ Bucket exists")
        except Exception:
            bucket = self.storage_client.create_bucket(
                self.bucket_name,
                location=self.region
            )
            print("✅ Bucket created")

        return bucket

    def upload_model_artifact(self, local_path: str, destination: str) -> str:
        """
        Upload model artifact to Cloud Storage.

        Args:
            local_path: Local file path to model artifact
            destination: Destination path in GCS bucket

        Returns:
            GCS URI of uploaded artifact
        """
        if not os.path.exists(local_path):
            raise FileNotFoundError(f"Model file not found: {local_path}")

        bucket = self.create_or_get_bucket()
        blob = bucket.blob(destination)
        blob.upload_from_filename(local_path)

        gcs_uri = f"gs://{self.bucket_name}/{destination}"
        print(f"🚀 Uploaded: {gcs_uri}")

        return gcs_uri

    def register_model(self, display_name: str, artifact_uri: str,
                      description: str = "") -> aiplatform.Model:
        """
        Register model in Vertex AI Model Registry.

        Args:
            display_name: Human-readable model name
            artifact_uri: GCS URI to model artifact directory
            description: Model description

        Returns:
            Registered Vertex AI Model object
        """
        print(f"\n📝 Registering model: {display_name}")

        # Scikit-learn serving container
        container_uri = "us-docker.pkg.dev/vertex-ai/prediction/sklearn-cpu.1-0:latest"

        try:
            model = aiplatform.Model.upload(
                display_name=display_name,
                artifact_uri=artifact_uri,
                serving_container_image_uri=container_uri,
                serving_container_predict_route="/predict",
                serving_container_health_route="/health",
                description=description or f"Churn prediction model - {display_name}"
            )
            print(f"✅ Model Registered: {model.resource_name}")
            return model

        except Exception as e:
            print(f"⚠️ Registration Note: {str(e)[:100]}")
            return None

    def deploy_to_endpoint(self, model: aiplatform.Model,
                          endpoint_display_name: str = "churn-prediction-endpoint",
                          machine_type: str = "n1-standard-2") -> Optional[aiplatform.Endpoint]:
        """
        Deploy model to a Vertex AI endpoint.

        Args:
            model: Vertex AI Model object to deploy
            endpoint_display_name: Name for the endpoint
            machine_type: VM machine type for serving

        Returns:
            Deployed Endpoint object
        """
        print(f"\n🚀 Deploying to endpoint: {endpoint_display_name}")

        try:
            endpoint = model.deploy(
                endpoint=None,  # Create new endpoint
                deployed_model_display_name=endpoint_display_name,
                machine_type=machine_type,
                min_replica_count=1,
                max_replica_count=1,
            )
            print(f"✅ Model deployed to: {endpoint.resource_name}")
            return endpoint

        except Exception as e:
            print(f"⚠️ Deployment note: {str(e)[:100]}")
            return None

    def connect_to_endpoint(self, endpoint_id: str) -> Optional[aiplatform.Endpoint]:
        """
        Connect to an existing Vertex AI endpoint.

        Args:
            endpoint_id: Endpoint resource ID

        Returns:
            Endpoint object if found, None otherwise
        """
        print(f"\n🔗 Connecting to endpoint: {endpoint_id}")

        try:
            endpoint = aiplatform.Endpoint(endpoint_name=endpoint_id)
            print(f"✅ Connected to: {endpoint.display_name}")
            return endpoint
        except Exception as e:
            print(f"❌ Could not connect: {str(e)[:100]}")
            return None

    def predict(self, endpoint: aiplatform.Endpoint, instances: list) -> dict:
        """
        Make predictions using deployed endpoint.

        Args:
            endpoint: Vertex AI Endpoint object
            instances: List of feature vectors to predict

        Returns:
            Prediction results
        """
        try:
            prediction = endpoint.predict(instances=instances)
            return {
                'predictions': prediction.predictions,
                'deployed_model_id': prediction.deployed_model_id
            }
        except Exception as e:
            print(f"❌ Prediction failed: {str(e)}")
            return {'error': str(e)}
