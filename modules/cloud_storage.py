"""
Cloud Storage Module (Azure Blob Storage)
Handles persistent storage of Instagram cookies and session data
using Azure Blob Storage, so they survive container restarts.

Uses a connection string from env var AZURE_STORAGE_CONNECTION_STRING.
"""
import os
import json
from pathlib import Path

# Only import Azure if available (not needed for local runs)
try:
    from azure.storage.blob import BlobServiceClient
    AZURE_AVAILABLE = True
except ImportError:
    AZURE_AVAILABLE = False

CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
CONTAINER_NAME = os.getenv("AZURE_STORAGE_CONTAINER", "insta-bot-data")


def is_cloud_storage_enabled() -> bool:
    """Check if Azure Blob Storage is configured and available."""
    return AZURE_AVAILABLE and bool(CONNECTION_STRING)


def _get_blob_client(blob_name: str):
    """Get a blob client for the given blob name."""
    service = BlobServiceClient.from_connection_string(CONNECTION_STRING)
    container = service.get_container_client(CONTAINER_NAME)
    
    # Create container if it doesn't exist
    try:
        container.get_container_properties()
    except:
        container.create_container()
    
    return container.get_blob_client(blob_name)


def upload_to_cloud(local_path: str, blob_name: str) -> bool:
    """Upload a local file to Azure Blob Storage."""
    if not is_cloud_storage_enabled():
        return False
    
    try:
        blob_client = _get_blob_client(blob_name)
        with open(local_path, "rb") as f:
            blob_client.upload_blob(f, overwrite=True)
        print(f"  ☁️ Uploaded to Azure: {blob_name}")
        return True
    except Exception as e:
        print(f"  ⚠️ Azure upload failed: {e}")
        return False


def download_from_cloud(blob_name: str, local_path: str) -> bool:
    """Download a file from Azure Blob Storage to local path."""
    if not is_cloud_storage_enabled():
        return False
    
    try:
        blob_client = _get_blob_client(blob_name)
        
        # Check if blob exists
        try:
            blob_client.get_blob_properties()
        except:
            print(f"  ☁️ No file found in Azure: {blob_name}")
            return False
        
        # Ensure local directory exists
        Path(local_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(local_path, "wb") as f:
            download_stream = blob_client.download_blob()
            f.write(download_stream.readall())
        
        print(f"  ☁️ Downloaded from Azure: {blob_name}")
        return True
    except Exception as e:
        print(f"  ⚠️ Azure download failed: {e}")
        return False


def upload_cookies(local_cookie_path: str) -> bool:
    """Upload Instagram cookies to Azure for persistence."""
    return upload_to_cloud(local_cookie_path, "instagram_cookies.json")


def download_cookies(local_cookie_path: str) -> bool:
    """Download Instagram cookies from Azure."""
    return download_from_cloud("instagram_cookies.json", local_cookie_path)


def upload_rate_limit(local_path: str) -> bool:
    """Upload rate limit file to Azure."""
    return upload_to_cloud(local_path, "last_post_time.json")


def download_rate_limit(local_path: str) -> bool:
    """Download rate limit file from Azure."""
    return download_from_cloud("last_post_time.json", local_path)
