import logging
from pathlib import Path
from typing import Optional

import boto3
import streamlit as st

from lexter_copilot.core.config import cfg
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.qa.pieces.agnostic_complaint import generate_qa_report

sfn_client = boto3.client("stepfunctions")
file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
qp = st.query_params


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


def main(user: dict):
    utils.title_ui(file)

    request_id = st.text_input("Request ID")

    if st.button("Avaliar"):
        if not request_id:
            st.warning("Please provide a request ID")
            return

        with st.spinner("Processing..."):
            bucket_name = cfg.BUCKET_ML_WORKER
            s3_client = boto3.client("s3")

            try:
                download_url = get_results_from_s3(request_id, bucket_name, s3_client)

                if not download_url:
                    raise Exception(f"No results found in S3 bucket for request id {request_id}")
            except Exception:
                try:
                    logging.info(f"No results found in S3 bucket for request id {request_id}")
                    download_url = generate_qa_report(request_id, bucket_name, s3_client)
                except Exception as e:
                    st.error(f"Error processing request: {str(e)}")
                    return

            if download_url:
                st.markdown(f"[Click here to download]({download_url})")


def get_results_from_s3(request_id: str, bucket_name: str, s3_client: boto3.client) -> Optional[str]:
    """Get QA results from S3 bucket."""

    object_key = f"/qa_results/{request_id}/results.zip"

    s3_client.head_object(Bucket=bucket_name, Key=object_key)
    download_url = s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket_name, "Key": object_key},
        ExpiresIn=3600,
    )
    return download_url


auth.auth_wrapper(page)

if __name__ == "__main__":
    exec_arn = "arn:aws:states:us-east-1:216495393214:execution:lexter-copilot-api-staging:af24fd1d-5478-4dd7-a65e-769a5906c6b7"
