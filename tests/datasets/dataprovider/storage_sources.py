"""Storage source configurations for dataset upload tests."""

from dataclasses import dataclass
from os import getenv
from pathlib import Path

AWS_ACCESS_KEY_ENV = "DATASET_S3_ACCESS_KEY"
AWS_SECRET_KEY_ENV = "DATASET_S3_SECRET_KEY"
AZURE_STORAGE_CONNECTION_STRING_ENV = "DATASET_AZURE_STORAGE_CONNECTION_STRING"


def _get_env_value(name: str) -> str | None:
    value = getenv(name)
    return value.strip() if value else None


# --- NEW: centralize dataset file name and absolute path ---
DATA_FILE_NAME = "opaquesql.csv"
DATASETS_DIR = Path(__file__).resolve().parent
LOCAL_DATA_FILE = DATASETS_DIR / DATA_FILE_NAME
# -----------------------------------------------------------


@dataclass(frozen=True)
class AmazonS3Config:
    bucket_name: str
    file_name: str
    access_key: str | None
    secret_key: str | None


@dataclass(frozen=True)
class AzureBlobConfig:
    container_name: str
    blob_name: str
    connection_string: str | None


@dataclass(frozen=True)
class AzureFileConfig:
    share_name: str
    file_path: str
    connection_string: str | None


@dataclass(frozen=True)
class GoogleCloudConfig:
    bucket_name: str
    object_name: str
    json_credentials: str | None


class StorageSourceData:
    """Static storage configurations for dataset upload tests."""

    _s3_access_key = _get_env_value(AWS_ACCESS_KEY_ENV)
    _s3_secret_key = _get_env_value(AWS_SECRET_KEY_ENV)
    _azure_connection_string = _get_env_value(AZURE_STORAGE_CONNECTION_STRING_ENV)

    amazon_s3 = AmazonS3Config(
        bucket_name="opaque-s3-test-data",
        file_name=DATA_FILE_NAME,
        access_key=_s3_access_key,
        secret_key=_s3_secret_key,
    )

    azure_blob = AzureBlobConfig(
        container_name="opaquetestcontainer",
        blob_name=DATA_FILE_NAME,
        connection_string=_azure_connection_string,
    )

    azure_file = AzureFileConfig(
        share_name="testfileshare",
        file_path=DATA_FILE_NAME,
        connection_string=_azure_connection_string,
    )

    _gcs_credentials_path = Path(__file__).resolve().parent / "gcs_credentials.json"
    _gcs_credentials: str | None = _gcs_credentials_path.read_text(encoding="utf-8") if _gcs_credentials_path.exists() else None

    google_cloud = GoogleCloudConfig(
        bucket_name="cata-test-bucket-1755082511",
        object_name="cata-test-1.csv",
        json_credentials=_gcs_credentials,
    )
