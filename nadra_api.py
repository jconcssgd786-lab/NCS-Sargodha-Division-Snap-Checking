import os
import re
import uuid
import requests


def validate_cnic(cnic):
    return bool(re.fullmatch(r"\d{13}", str(cnic or "").strip()))


def mask_cnic(cnic):
    cnic = str(cnic)

    if len(cnic) != 13:
        return "*************"

    return cnic[:5] + "*******" + cnic[-1:]


def verify_cnic(cnic):

    if not validate_cnic(cnic):
        return {
            "status": "INVALID_INPUT",
            "mode": "local",
            "message": "Invalid CNIC format"
        }

    mode = os.getenv("NADRA_MODE", "demo").lower()

    if mode != "live":
        return {
            "status": "NOT_VERIFIED",
            "mode": "demo",
            "reference": "DEMO-" + uuid.uuid4().hex[:10].upper(),
            "message": "Demo mode. No NADRA database verification performed."
        }

    api_url = os.getenv("NADRA_API_URL")
    client_id = os.getenv("NADRA_CLIENT_ID")
    client_secret = os.getenv("NADRA_CLIENT_SECRET")

    if not all([api_url, client_id, client_secret]):
        return {
            "status": "API_NOT_CONFIGURED",
            "mode": "live",
            "message": "Official API credentials are missing."
        }

    # Do not guess NADRA's endpoint, authentication protocol,
    # payload or response format. Implement against the approved
    # institutional API specification.

    return {
        "status": "API_NOT_CONFIGURED",
        "mode": "live",
        "message": "Approved NADRA API integration specification required."
    }
