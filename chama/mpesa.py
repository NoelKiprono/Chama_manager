from django.core.cache import cache
import base64
import os
from datetime import datetime
import requests
from requests.auth import HTTPBasicAuth

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


def get_access_token():
    cached_token = cache.get("mpesa_access_token")
    if cached_token:
        return cached_token

    consumer_key = (os.getenv("MPESA_CONSUMER_KEY") or "").strip()
    consumer_secret = (os.getenv("MPESA_CONSUMER_SECRET") or "").strip()

    if not consumer_key or not consumer_secret:
        raise ValueError("MPESA_CONSUMER_KEY or MPESA_CONSUMER_SECRET is missing in .env")

    url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    response = requests.get(
        url,
        auth=HTTPBasicAuth(consumer_key, consumer_secret),
        headers=DEFAULT_HEADERS,
        timeout=15,
    )
    if not response.ok:
        raise ValueError(f"Auth error {response.status_code}: {response.text}")

    token = response.json()["access_token"]
    cache.set("mpesa_access_token", token, timeout=3000)  # Cache for 50 mins
    return token


def initiate_stk_push(phone_number, amount, account_ref="ChamaPay"):
    token = get_access_token()
    shortcode = (os.getenv("MPESA_SHORTCODE") or "174379").strip()
    passkey = (os.getenv("MPESA_PASSKEY") or "").strip()
    callback_url = (os.getenv("MPESA_CALLBACK_URL") or "").strip()

    if not passkey or not callback_url:
        raise ValueError("MPESA_PASSKEY or MPESA_CALLBACK_URL is missing in .env")

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    raw_password = f"{shortcode}{passkey}{timestamp}"
    password = base64.b64encode(raw_password.encode()).decode()

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(float(amount)),
        "PartyA": phone_number,
        "PartyB": shortcode,
        "PhoneNumber": phone_number,
        "CallBackURL": callback_url,
        "AccountReference": str(account_ref)[:12],
        "TransactionDesc": "Chama Contribution",
    }

    headers = {**DEFAULT_HEADERS, "Authorization": f"Bearer {token}"}
    response = requests.post(
        "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest",
        json=payload,
        headers=headers,
        timeout=15,
    )
    if not response.ok:
        raise ValueError(f"STK error {response.status_code}: {response.text}")

    return response.json()


def query_stk_status(checkout_request_id):
    token = get_access_token()
    shortcode = (os.getenv("MPESA_SHORTCODE") or "174379").strip()
    passkey = (os.getenv("MPESA_PASSKEY") or "").strip()

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    raw_password = f"{shortcode}{passkey}{timestamp}"
    password = base64.b64encode(raw_password.encode()).decode()

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "CheckoutRequestID": checkout_request_id,
    }

    headers = {**DEFAULT_HEADERS, "Authorization": f"Bearer {token}"}
    response = requests.post(
        "https://sandbox.safaricom.co.ke/mpesa/stkpushquery/v1/query",
        json=payload,
        headers=headers,
        timeout=10,
    )
    return response.json()