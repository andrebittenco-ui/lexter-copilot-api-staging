"""libs.s3.py"""

import json
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import List, Literal, Optional, Tuple, Union

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import TMP_DIR

EXPIRATION = 60 * 60 * 24 * 7  # 7 days


def get_s3_client(
    endpoint_url: str = cfg.AWS_ENDPOINT_URL,
    region_name: str = cfg.AWS_REGION_NAME,
    profile_name: str = cfg.PROFILE_NAME,
):
    logger.debug("Getting s3 client")

    if profile_name:
        session = boto3.Session(region_name=region_name, profile_name=profile_name)
        s3_client = session.client(
            "s3",
            config=Config(signature_version="s3v4"),
            endpoint_url=endpoint_url,
        )
    else:
        s3_client = boto3.client(
            "s3",
            config=Config(signature_version="s3v4"),
            endpoint_url=endpoint_url,
            region_name=region_name,
        )

    return s3_client


def check_file_exists(s3_client, bucket, key):
    logger.debug(f"Checking file exists {bucket}/{key}")

    try:
        s3_client.get_object(Bucket=bucket, Key=key)
    except Exception as e:
        logger.warning("File does not exist", extra={"exception": e})
        return False
    else:
        return True


def get_file_content_from_ml_worker(s3_client, location: str, bucket: str):
    logger.debug(
        "Getting file content from ml worker",
        extra={"location": location, "bucket": bucket},
    )

    key = location.split(f"{bucket}/")[-1]

    try:
        obj = s3_client.get_object(Bucket=bucket, Key=key)
        return obj["Body"].read().decode("utf-8")

    except ClientError as client_error:
        logger.error("Client error getting content", extra={"error": client_error})
        return None

    except Exception as error:  # noqa
        logger.error("Failed to get content", extra={"error": error})
        return None


# put get object


def put_object(s3_client, bucket: str, key: str, data, content_type: str = "json"):
    logger.warning("DEPRECATED: use upload_object instead")
    logger.debug(
        "Putting object",
        extra={"bucket": bucket, "key": key, "content_type": content_type},
    )

    if content_type == "json":
        body = json.dumps(data, default=str)
    elif content_type == "str":
        body = data
    else:
        raise ValueError("Invalid content type: {}".format(content_type))

    s3_client.put_object(
        Body=body,
        Bucket=bucket,
        Key=key,
    )
    endpoint_scheme = cfg.AWS_ENDPOINT_URL + "/" if cfg.AWS_ENDPOINT_URL else "s3://"
    return f"{endpoint_scheme}{bucket}/{key}"


def upload_object(
    s3_client,
    data: Union[dict, str],
    key: Optional[str] = None,
    name: Optional[str] = None,
    bucket: str = cfg.BUCKET_ML_WORKER,
):
    extra = {"bucket": bucket, "key": key, "data_type": type(data)}
    logger.debug("Uploading object", extra=extra)

    if isinstance(data, dict):
        body = json.dumps(data, default=str)
        name = name or "data.json"
    elif isinstance(data, str):
        body = data
        name = name or "data.txt"
    else:
        raise ValueError("Invalid data type")

    key = key or get_random_key(name=name)

    s3_client.put_object(
        Body=body,
        Bucket=bucket,
        Key=key,
    )
    endpoint_scheme = cfg.AWS_ENDPOINT_URL + "/" if cfg.AWS_ENDPOINT_URL else "s3://"
    return f"{endpoint_scheme}{bucket}/{key}"


def get_objects_from_location(s3_client, locations: List[str]) -> List[str]:
    get_object_partial = partial(get_object_from_location, s3_client)
    with ThreadPoolExecutor(max_workers=10) as executor:
        objs = list(executor.map(get_object_partial, locations))
    return objs


def get_object_from_location(s3_client, location: str) -> str:
    bucket, key = get_bucket_and_key(location)

    try:
        obj = s3_client.get_object(Bucket=bucket, Key=key)
        return obj["Body"].read().decode("utf-8")

    except ClientError as client_error:
        logger.error(f"Client error getting content {key}")
        logger.error(client_error)
        raise client_error

    except Exception as error:  # noqa
        logger.error(f"Error get content {key}")
        logger.error(error)
        raise error


def get_object(s3_client, bucket: str, location: str, content_type: str = "json"):
    logger.debug(
        "Getting object",
        extra={"bucket": bucket, "location": location, "content_type": content_type},
    )

    key = location.split(f"{bucket}/")[-1]

    try:
        obj = s3_client.get_object(Bucket=bucket, Key=key)
        return obj["Body"].read().decode("utf-8")

    except ClientError as client_error:
        logger.error(f"Client error getting content {key}")
        logger.error(client_error)
        return None

    except Exception as error:  # noqa
        logger.error(f"Error get content {key}")
        logger.error(error)
        return None


# upload download file


def upload_file(s3_client, bucket: str, fpath: Path, key: Optional[str] = None) -> str:
    key = key or f"random/{uuid.uuid4().hex}/{fpath.name}"
    logger.debug("Uploading file", extra={"bucket": bucket, "fpath": fpath, "key": key})
    s3_client.upload_file(Filename=str(fpath), Bucket=bucket, Key=key)
    endpoint_scheme = cfg.AWS_ENDPOINT_URL + "/" if cfg.AWS_ENDPOINT_URL else "s3://"
    return f"{endpoint_scheme}{bucket}/{key}"


def download_from_location(
    s3_client,
    location: str,
    fpath: Optional[Path] = None,
) -> Path:
    try:
        logger.debug(f"Downloading '{location}'")
        bucket, key = get_bucket_and_key(location)
        file_extension = key.split(".")[-1]
        fpath = fpath or TMP_DIR / f"{uuid.uuid4()}.{file_extension}"
        fpath.parent.mkdir(exist_ok=True, parents=True)
        s3_client.download_file(bucket, key, str(fpath))
        return fpath

    except ClientError as client_error:
        logger.error(f"Client error downloading '{location}'")
        logger.error(client_error)
        raise client_error

    except Exception as error:  # noqa
        logger.error(f"Error downloading '{location}'")
        logger.error(error)
        raise error


def download_file(s3_client, bucket: str, location: str, fpath: Path = None):
    logger.warning("DEPRECATED: use download_from_location instead")
    logger.debug(
        "Downloading file",
        extra={"bucket": bucket, "location": location, "fpath": fpath},
    )

    endpoint_scheme = cfg.AWS_ENDPOINT_URL + "/" if cfg.AWS_ENDPOINT_URL else "s3://"
    key = location.split(f"{endpoint_scheme}{bucket}/")[1]
    if fpath is None:
        file_extension = key.split(".")[-1]
        fpath = Path(f"/tmp/{uuid.uuid4()}.{file_extension}")

    try:
        fpath.parent.mkdir(exist_ok=True, parents=True)
        s3_client.download_file(bucket, key, str(fpath))
        return fpath

    except ClientError as client_error:
        logger.error(f"Client error downloading {location}")
        logger.error(client_error)

    except Exception as error:  # noqa
        logger.error(f"Error downloading {location}")
        logger.error(error)

        return None


# Inference


def upload_inference(s3_client, bucket: str, sf_identifier: str, _id: str, inference: dict):
    logger.debug(
        "Uploading inference",
        extra={"bucket": bucket, "sf_identifier": sf_identifier, "id": _id},
    )

    key = get_inference_key(sf_identifier, _id)

    s3_client.put_object(
        Body=json.dumps(inference, default=str),
        Bucket=bucket,
        Key=key,
    )
    endpoint_scheme = cfg.AWS_ENDPOINT_URL + "/" if cfg.AWS_ENDPOINT_URL else "s3://"
    return f"{endpoint_scheme}{bucket}/{key}"


def get_inference_key(sf_identifier: str, _id: str):
    key = "{}/{}/inference.json".format(sf_identifier, _id)
    return key


def prepare_doc(cortex, s3_client, bucket: str, d_id: int, d_version: int):
    logger.debug("Preparing doc")

    key = f"data/parsed/document/{d_id}/v{d_version}/data.json"
    try:
        s3_client.head_object(Bucket=bucket, Key=key)
    except ClientError:
        logger.debug("File not found. Getting content")
        dc = cortex.get_documents_content(d_id)
        assert d_version == dc["version"], "Invalid Document Content version"
        doc = {"id": d_id, "text": dc["text"], "version": dc["version"]}
        put_object(s3_client, bucket, key, doc)
    endpoint_scheme = cfg.AWS_ENDPOINT_URL + "/" if cfg.AWS_ENDPOINT_URL else "s3://"
    return f"{endpoint_scheme}{bucket}/{key}"


# get_presigned_url


def get_presigned_url_from_location(
    s3_client,
    location: str,
    method: Literal["get_object", "put_object"] = "get_object",
    expiration: int = EXPIRATION,
):
    bucket, key = get_bucket_and_key(location)
    return get_presigned_url(s3_client, bucket, key, method=method, expiration=expiration)


def get_put_presigned_url(
    s3_client,
    bucket: str,
    key: str,
    expiration: int = EXPIRATION,
):
    return get_presigned_url(
        s3_client,
        bucket,
        key,
        method="put_object",
        expiration=expiration,
    )


def get_presigned_url(
    s3_client,
    bucket: str,
    key: str,
    method: Literal["get_object", "put_object"] = "get_object",
    expiration: int = EXPIRATION,
):
    logger.debug(
        "Getting presigned url",
        extra={
            "bucket": bucket,
            "key": key,
            "method": method,
            "expiration": expiration,
        },
    )

    try:
        response = s3_client.generate_presigned_url(method, Params={"Bucket": bucket, "Key": key}, ExpiresIn=expiration)

    except ClientError as client_error:
        logger.error("Failed to get presigned url", extra={"error": client_error})
        return None

    return response


def get_bucket_and_key(s3_location: str) -> Tuple[str, str]:
    match = re.match(r"s3://([^/]+)/(.+)", s3_location)
    if match:
        return match.group(1), match.group(2)
    else:
        raise ValueError("Invalid S3 location")


def get_random_key(
    name: str,
    prefix: str = "random",
) -> str:
    if prefix.endswith("/"):
        prefix = prefix[:-1]
    return f"{prefix}/{uuid.uuid4().hex}/{name}"


if __name__ == "__main__":
    s3_client = get_s3_client()
    locations = [
        "s3://backoffice-ml-worker-staging//annotations/vigencia_4102a2e2-80ee-4634-b2e9-a0a832c0a983-f5d551f455884b3d956480677f12c735.json",
        "s3://backoffice-ml-worker-staging//annotations/vigencia_4102a2e2-80ee-4634-b2e9-a0a832c0a983-f9f28af383434881800a594d4606435f.json",
        "s3://backoffice-ml-worker-staging//annotations/vigencia_4102a2e2-80ee-4634-b2e9-a0a832c0a983-fd9a086a93dd4f649350e6223b0f8bb1.json",
    ]
    objects = get_objects_from_location(s3_client, locations)
