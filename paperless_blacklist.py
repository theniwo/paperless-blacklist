#!/usr/bin/env python3
"""Paperless-ngx post-processing script.

This script checks whether the detected ``created`` date on a document equals
``MY_BIRTH_DATE``. If this happens, it clears ``created`` via the Paperless API.
It uses only the Python standard library so it also works in minimal containers.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


API_URL = os.environ.get("PAPERLESS_API_URL", "http://localhost:8000/api/documents/")
API_TOKEN = os.environ.get("PAPERLESS_API_TOKEN")
BIRTH_DATE = os.environ.get("MY_BIRTH_DATE")  # Format: YYYY-MM-DD
TIMEOUT_SECONDS = float(os.environ.get("REQUEST_TIMEOUT_SECONDS", "10"))


def _normalize_api_url(api_url: str) -> str:
    return api_url if api_url.endswith("/") else f"{api_url}/"


def _parse_birth_date(raw_birth_date: str | None) -> date | None:
    if not raw_birth_date:
        return None

    try:
        return date.fromisoformat(raw_birth_date)
    except ValueError:
        print("POST-PROCESSOR: Invalid MY_BIRTH_DATE format. Expected YYYY-MM-DD.", flush=True)
        return None


def _document_url(base_api_url: str, doc_id: str) -> str:
    return urljoin(_normalize_api_url(base_api_url), f"{doc_id}/")


def _request_json(url: str, headers: dict[str, str], method: str = "GET", body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None
    req_headers = dict(headers)

    if body is not None:
        data = json.dumps(body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"

    req = Request(url=url, method=method, headers=req_headers, data=data)
    with urlopen(req, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    doc_id = os.environ.get("DOCUMENT_ID")

    if not doc_id:
        print("POST-PROCESSOR: No DOCUMENT_ID found in environment.", flush=True)
        return 0

    birth_date = _parse_birth_date(BIRTH_DATE)
    if not API_TOKEN or not birth_date:
        print(
            "POST-PROCESSOR: Missing/invalid PAPERLESS_API_TOKEN or MY_BIRTH_DATE environment variables.",
            flush=True,
        )
        return 1

    headers = {
        "Authorization": f"Token {API_TOKEN}",
        "Accept": "application/json; version=2",
    }

    document_url = _document_url(API_URL, doc_id)

    try:
        data = _request_json(document_url, headers=headers)
        current_date = data.get("created")

        if current_date and str(current_date).startswith(birth_date.isoformat()):
            print(
                f"POST-PROCESSOR: Birthday detected on document {doc_id}. Clearing date...",
                flush=True,
            )
            _request_json(document_url, headers=headers, method="PATCH", body={"created": None})
            print(
                f"POST-PROCESSOR: Successfully cleared the date for document {doc_id}.",
                flush=True,
            )
        else:
            print(
                f"POST-PROCESSOR: No birthday match for document {doc_id}. Keeping date unchanged.",
                flush=True,
            )
    except HTTPError as exc:
        print(
            f"POST-PROCESSOR: HTTP error while processing document {doc_id}: {exc.code} {exc.reason}",
            flush=True,
        )
        return 1
    except URLError as exc:
        print(f"POST-PROCESSOR: Network error while processing document {doc_id}: {exc}", flush=True)
        return 1
    except (TimeoutError, ValueError, json.JSONDecodeError) as exc:
        print(f"POST-PROCESSOR: Error processing document {doc_id}: {exc}", flush=True)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
