
import os
import requests
import uuid
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("COLLEGE_API_URL", "").strip().rstrip("/")
API_KEY = os.getenv("COLLEGE_API_KEY", "").strip()


# Common API Request
def api_request(
    endpoint,
    method="GET",
    token=None,
    data=None,
    idempotency_key=None
):
    headers = {
        "X-Participant-Key": API_KEY
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key

    response = requests.request(
        method=method,
        url=f"{BASE_URL}{endpoint}",
        headers=headers,
        json=data,
        timeout=20
    )

    response.raise_for_status()

    if not response.content:
        return {"success": True}

    return response.json()


# Public College Information
def get_college():
    return api_request("/v1/college")


def get_courses():
    return api_request("/v1/courses")


def get_today():
    return api_request("/v1/today")


def get_calendar(token):
    return api_request(
        "/v1/calendar",
        token=token
    )


# Authentication
def login(login_id, password):
    return api_request(
        "/v1/auth/login",
        method="POST",
        data={
            "login_id": login_id,
            "password": password
        }
    )


# Student Information
def get_profile(token):
    return api_request(
        "/v1/me",
        token=token
    )


def get_attendance(token):
    return api_request(
        "/v1/me/attendance",
        token=token
    )


def get_attendance_sessions(token):
    return api_request(
        "/v1/me/attendance/sessions",
        token=token
    )


def get_timetable(token):
    return api_request(
        "/v1/me/timetable",
        token=token
    )


def get_subjects(token):
    return api_request(
        "/v1/me/subjects",
        token=token
    )


def get_academics(token):
    return api_request(
        "/v1/me/academics",
        token=token
    )


# Leave and OD Requests
def get_requests(token):
    return api_request(
        "/v1/me/requests",
        token=token
    )


def create_request(token, data, idempotency_key=None):
    return api_request(
        "/v1/me/requests",
        method="POST",
        token=token,
        data=data,
        idempotency_key=idempotency_key or str(uuid.uuid4())
    )


def get_request_details(token, request_id):
    return api_request(
        f"/v1/me/requests/{request_id}",
        token=token
    )


def cancel_request(token, request_id):
    return api_request(
        f"/v1/me/requests/{request_id}/cancel",
        method="POST",
        token=token
    )


# Placement Information
def get_placement_drives():
    return api_request(
        "/v1/placements/drives"
    )


def get_my_placements(token):
    return api_request(
        "/v1/me/placements",
        token=token
    )


def register_placement(
    token, drive_id, data=None, idempotency_key=None
):
    return api_request(
        f"/v1/placements/drives/{drive_id}/register",
        method="POST",
        token=token,
        data=data,
        idempotency_key=idempotency_key or str(uuid.uuid4())
    )


# Teacher Functionalities
def get_teacher_classes(token):
    return api_request(
        "/v1/teacher/classes",
        token=token
    )


def get_teacher_requests(token):
    return api_request(
        "/v1/teacher/requests",
        token=token
    )


def get_class_attendance(token, class_id):
    return api_request(
        f"/v1/teacher/classes/{class_id}/attendance",
        token=token
    )


def approve_request(token, request_id, data=None):
    return api_request(
        f"/v1/teacher/requests/{request_id}/approve",
        method="POST",
        token=token,
        data=data
    )


def reject_request(token, request_id, data=None):
    return api_request(
        f"/v1/teacher/requests/{request_id}/reject",
        method="POST",
        token=token,
        data=data
    )


# RAG Document Information
def get_documents():
    return api_request("/v1/documents")


def download_document(document_id):
    response = requests.get(
        f"{BASE_URL}/v1/documents/{document_id}/file",
        headers={
            "X-Participant-Key": API_KEY
        },
        timeout=30
    )

    response.raise_for_status()

    return response.content


# API Connection Test
if __name__ == "__main__":
    try:
        result = get_college()

        print("API Connected Successfully!")
        print(result)

    except Exception as e:
        print("API Connection Failed:", e)
