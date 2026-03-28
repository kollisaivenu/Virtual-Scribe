import boto3
from botocore.exceptions import ClientError

from config import settings

s3 = boto3.client(
    "s3",
    endpoint_url=settings.s3_endpoint,
    aws_access_key_id=settings.s3_access_key,
    aws_secret_access_key=settings.s3_secret_key,
)


def ensure_bucket():
    """Create the bucket if it doesn't exist."""
    try:
        s3.head_bucket(Bucket=settings.s3_bucket)
    except ClientError:
        s3.create_bucket(Bucket=settings.s3_bucket)


def upload_file(file_bytes: bytes, key: str, content_type: str = "application/pdf") -> str:
    """Upload a file to S3/MinIO and return the key."""
    ensure_bucket()
    s3.put_object(
        Bucket=settings.s3_bucket,
        Key=key,
        Body=file_bytes,
        ContentType=content_type,
    )
    return key


def get_download_url(key: str, expires_in: int = 3600) -> str:
    """Generate a pre-signed URL to download a file."""
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.s3_bucket, "Key": key},
        ExpiresIn=expires_in,
    )
