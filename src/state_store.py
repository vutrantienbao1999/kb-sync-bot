import json

import boto3
from botocore.exceptions import ClientError

import src.config as cfg


def _client():
    return boto3.client(
        "s3",
        region_name=cfg.require("SPACES_REGION"),
        endpoint_url=f"https://{cfg.require('SPACES_REGION')}.digitaloceanspaces.com",
        aws_access_key_id=cfg.require("SPACES_ACCESS_KEY"),
        aws_secret_access_key=cfg.require("SPACES_SECRET_KEY"),
    )


def load_manifest() -> dict:
    bucket = cfg.require("SPACES_BUCKET")
    try:
        obj = _client().get_object(Bucket=bucket, Key=cfg.MANIFEST_KEY)
        return json.loads(obj["Body"].read())
    except ClientError as e:
        code = e.response.get("Error", {}).get("Code")
        status = e.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        if code == "NoSuchKey" or status == 404:
            return {}
        raise


def save_manifest(manifest: dict) -> None:
    _client().put_object(
        Bucket=cfg.require("SPACES_BUCKET"),
        Key=cfg.MANIFEST_KEY,
        Body=json.dumps(manifest, indent=2).encode(),
        ContentType="application/json",
    )


def save_last_run(data: dict) -> None:
    _client().put_object(
        Bucket=cfg.require("SPACES_BUCKET"),
        Key=cfg.LAST_RUN_KEY,
        Body=json.dumps(data, indent=2).encode(),
        ContentType="application/json",
    )
