import base64
from datetime import datetime

import requests
from django.conf import settings


# =========================================================
# M-PESA API URLS
# =========================================================

MPESA_OAUTH_URL = (
    "https://sandbox.safaricom.co.ke/"
    "oauth/v1/generate?grant_type=client_credentials"
)

MPESA_STK_URL = (
    "https://sandbox.safaricom.co.ke/"
    "mpesa/stkpush/v1/processrequest"
)


# =========================================================
# ACCESS TOKEN
# =========================================================

def get_access_token():
    """
    Obtain an OAuth access token from Safaricom.
    """

    try:

        response = requests.get(
            MPESA_OAUTH_URL,
            auth=(
                settings.MPESA_KEY,
                settings.MPESA_SECRET,
            ),
            timeout=10,
        )

        response.raise_for_status()

        data = response.json()

        return data.get("access_token")

    except requests.RequestException as exc:

        print("M-Pesa token request failed:", exc)

        return None

    except ValueError as exc:

        print("M-Pesa token response was invalid:", exc)

        return None


# =========================================================
# FORMAT PHONE NUMBER
# =========================================================

def format_phone(phone):
    """
    Convert Kenyan phone numbers into 254XXXXXXXXX format.
    """

    phone = str(phone).strip()

    if phone.startswith("+254"):
        return phone[1:]

    if phone.startswith("0"):
        return "254" + phone[1:]

    if phone.startswith("254"):
        return phone

    return phone


# =========================================================
# STK PUSH
# =========================================================

def stk_push(order, phone, amount):
    """
    Initiate an M-Pesa STK Push for an order.
    """

    access_token = get_access_token()

    if not access_token:
        return {
            "error": "Failed to obtain M-Pesa access token."
        }

    phone = format_phone(phone)

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    password = base64.b64encode(
        (
            settings.MPESA_SHORTCODE
            + settings.MPESA_PASSKEY
            + timestamp
        ).encode()
    ).decode()

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "BusinessShortCode": settings.MPESA_SHORTCODE,

        "Password": password,

        "Timestamp": timestamp,

        "TransactionType": "CustomerPayBillOnline",

        "Amount": int(amount),

        "PartyA": phone,

        "PartyB": settings.MPESA_SHORTCODE,

        "PhoneNumber": phone,

        "CallBackURL": settings.MPESA_CALLBACK_URL,

        "AccountReference": order.invoice_number,

        "TransactionDesc": (
            f"Payment for {order.invoice_number}"
        ),
    }

    try:

        response = requests.post(
            MPESA_STK_URL,
            json=payload,
            headers=headers,
            timeout=10,
        )

        print("\n========== STK REQUEST ==========")
        print("PHONE:", phone)
        print("AMOUNT:", amount)

        print("\n========== STK RESPONSE ==========")
        print("STATUS:", response.status_code)
        print("BODY:", response.text)

        response.raise_for_status()

        data = response.json()

        print("PARSED:", data)

        # =================================================
        # SAVE M-PESA REQUEST IDS
        # =================================================

        order.checkout_request_id = data.get(
            "CheckoutRequestID"
        )

        order.merchant_request_id = data.get(
            "MerchantRequestID"
        )

        order.save(
            update_fields=[
                "checkout_request_id",
                "merchant_request_id",
            ]
        )

        return data

    except requests.RequestException as exc:

        print("M-Pesa STK request failed:", exc)

        return {
            "error": str(exc)
        }

    except ValueError as exc:

        print("M-Pesa STK response was invalid:", exc)

        return {
            "error": str(exc)
        }