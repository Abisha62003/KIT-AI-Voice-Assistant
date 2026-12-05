"""
College REST API client for KIT AI Voice Assistant.

All requests go through `api_request`, which handles authentication
headers, retries, timeouts, logging and consistent error handling.
"""

import logging
import os
import uuid
from typing import Any, Optional

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

load_dotenv()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

DEFAULT_TIMEOUT = 20
DOWNLOAD_TIMEOUT = 30


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
def _get_config(name: str) -> str:
    """Read a setting from Streamlit secrets (cloud) or .env / environment (local)."""
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except Exception:
        pass
    return os.getenv(name, "").strip()


BASE_URL = _get_config("COLLEGE_API_URL").rstrip("/")
API_KEY = _get_config("COLLEGE_API_KEY")

if not BASE_URL or not API_KEY:
    logger.warning("COLLEGE_API_URL or COLLEGE_API_KEY is not configured.")


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
class CollegeAPIError(requests.HTTPError):
    """Raised when the college API returns an error response."""

    def __init__(self, status_code: int, message: str):
        super().__init__(f"College API error {status_code}: {message}")
        self.status_code = status_code
        self.message = message


# ---------------------------------------------------------------------------
# HTTP session with retries
# ---------------------------------------------------------------------------
def _build_session() -> requests.Session:
    """Create a session that retries safe (GET) requests on temporary failures."""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


_session = _build_session()


def _build_headers(
    token: Optional[str] = None, idempotency_key: Optional[str] = None
) -> dict:
    """Build request headers with participant key, auth token and idempotency key."""
    headers = {"X-Participant-Key": API_KEY}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    return headers


def api_request(
    endpoint: str,
    method: str = "GET",
    token: Optional[str] = None,
    data: Optional[dict] = None,
    idempotency_key: Optional[str] = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> Any:
    """Send a request to the college API and return the parsed JSON response."""
    url = f"{BASE_URL}{endpoint}"

    try:
        response = _session.request(
            method=method,
            url=url,
            headers=_build_headers(token, idempotency_key),
            json=data,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        logger.error("Network error on %s %s: %s", method, endpoint, exc)
        raise

    if not response.ok:
        logger.error(
            "API %s %s failed with %s: %s",
            method, endpoint, response.status_code, response.text[:200],
        )
        raise CollegeAPIError(response.status_code, response.text[:200])

    if not response.content:
        return {"success": True}

    return response.json()


# ---------------------------------------------------------------------------
# Public college information
# ---------------------------------------------------------------------------
def get_college() -> Any:
    """Get general college information."""
    return api_request("/v1/college")


def get_courses() -> Any:
    """Get the list of courses offered."""
    return api_request("/v1/courses")


def get_today() -> Any:
    """Get today's college information."""
    return api_request("/v1/today")


def get_calendar(token: str) -> Any:
    """Get the academic calendar."""
    return api_request("/v1/calendar", token=token)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def login(login_id: str, password: str) -> Any:
    """Log in a student or teacher and return the auth response."""
    if not login_id or not password:
        raise ValueError("Login ID and password are required.")
    return api_request(
        "/v1/auth/login",
        method="POST",
        data={"login_id": login_id.strip(), "password": password},
    )


# ---------------------------------------------------------------------------
# Student information
# ---------------------------------------------------------------------------
def get_profile(token: str) -> Any:
    return api_request("/v1/me", token=token)


def get_attendance(token: str) -> Any:
    return api_request("/v1/me/attendance", token=token)


def get_attendance_sessions(token: str) -> Any:
    return api_request("/v1/me/attendance/sessions", token=token)


def get_timetable(token: str) -> Any:
    return api_request("/v1/me/timetable", token=token)


def get_subjects(token: str) -> Any:
    return api_request("/v1/me/subjects", token=token)


def get_academics(token: str) -> Any:
    return api_request("/v1/me/academics", token=token)


# ---------------------------------------------------------------------------
# Leave and OD requests
# ---------------------------------------------------------------------------
def get_requests(token: str) -> Any:
    return api_request("/v1/me/requests", token=token)


def create_request(
    token: str, data: dict, idempotency_key: Optional[str] = None
) -> Any:
    """Create a leave/OD request. Idempotency key prevents duplicate submissions."""
    return api_request(
        "/v1/me/requests",
        method="POST",
        token=token,
        data=data,
        idempotency_key=idempotency_key or str(uuid.uuid4()),
    )


def get_request_details(token: str, request_id: str) -> Any:
    return api_request(f"/v1/me/requests/{request_id}", token=token)


def cancel_request(token: str, request_id: str) -> Any:
    return api_request(
        f"/v1/me/requests/{request_id}/cancel", method="POST", token=token
    )


# ---------------------------------------------------------------------------
# Placements
# ---------------------------------------------------------------------------
def get_placement_drives() -> Any:
    return api_request("/v1/placements/drives")


def get_my_placements(token: str) -> Any:
    return api_request("/v1/me/placements", token=token)


def register_placement(
    token: str,
    drive_id: str,
    data: Optional[dict] = None,
    idempotency_key: Optional[str] = None,
) -> Any:
    """Register for a placement drive. Idempotency key prevents duplicate registration."""
    return api_request(
        f"/v1/placements/drives/{drive_id}/register",
        method="POST",
        token=token,
        data=data,
        idempotency_key=idempotency_key or str(uuid.uuid4()),
    )


# ---------------------------------------------------------------------------
# Teacher functionalities
# ---------------------------------------------------------------------------
def get_teacher_classes(token: str) -> Any:
    return api_request("/v1/teacher/classes", token=token)


def get_teacher_requests(token: str) -> Any:
    return api_request("/v1/teacher/requests", token=token)


def get_class_attendance(token: str, class_id: str) -> Any:
    return api_request(f"/v1/teacher/classes/{class_id}/attendance", token=token)


def approve_request(token: str, request_id: str, data: Optional[dict] = None) -> Any:
    return api_request(
        f"/v1/teacher/requests/{request_id}/approve",
        method="POST",
        token=token,
        data=data,
    )


def reject_request(token: str, request_id: str, data: Optional[dict] = None) -> Any:
    return api_request(
        f"/v1/teacher/requests/{request_id}/reject",
        method="POST",
        token=token,
        data=data,
    )


# ---------------------------------------------------------------------------
# RAG documents
# ---------------------------------------------------------------------------
def get_documents() -> Any:
    return api_request("/v1/documents")


def download_document(document_id: str) -> bytes:
    """Download a document file (PDF) for RAG indexing."""
    response = _session.get(
        f"{BASE_URL}/v1/documents/{document_id}/file",
        headers=_build_headers(),
        timeout=DOWNLOAD_TIMEOUT,
    )
    if not response.ok:
        logger.error("Document download failed: %s", response.status_code)
        raise CollegeAPIError(response.status_code, response.text[:200])
    return response.content


# ---------------------------------------------------------------------------
# Connection test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        print("API Connected Successfully!")
        print(get_college())
    except Exception as e:
        print("API Connection Failed:", e)