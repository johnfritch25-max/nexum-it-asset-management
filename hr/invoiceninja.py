import os
import httpx


def get_invoice_ninja_config():
    """Return Invoice Ninja connection settings from environment variables."""
    return {
        "url": os.environ.get("INVOICE_NINJA_URL", "").strip().rstrip("/"),
        "token": os.environ.get("INVOICE_NINJA_TOKEN", "").strip(),
    }


def is_invoice_ninja_configured():
    cfg = get_invoice_ninja_config()
    return bool(cfg["url"] and cfg["token"])


def _headers(token):
    return {
        "X-API-Token": token,
        "X-Requested-With": "XMLHttpRequest",
        "Accept": "application/json",
    }


def test_invoice_ninja_connection():
    """Verify API token against Mark's Invoice Ninja /api/v1/clients."""
    cfg = get_invoice_ninja_config()
    if not is_invoice_ninja_configured():
        return False, "INVOICE_NINJA_URL or INVOICE_NINJA_TOKEN is not set in .env."

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                f"{cfg['url']}/api/v1/clients",
                params={"per_page": 1},
                headers=_headers(cfg["token"]),
            )
        if resp.status_code == 200:
            return True, "Connected to Mark's Invoice Ninja successfully."
        return False, f"Invoice Ninja returned HTTP {resp.status_code}: {resp.text[:200]}"
    except Exception as exc:
        return False, f"Connection error: {exc}"


def fetch_invoice_ninja_overview():
    """Fetch clients, invoices, and payments from Mark's Invoice Ninja."""
    cfg = get_invoice_ninja_config()
    if not is_invoice_ninja_configured():
        return [], [], [], "Invoice Ninja is not configured in .env."

    headers = _headers(cfg["token"])
    clients, invoices, payments = [], [], []
    error = None

    try:
        with httpx.Client(timeout=10.0) as client:
            c_resp = client.get(
                f"{cfg['url']}/api/v1/clients", params={"per_page": 15}, headers=headers
            )
            if c_resp.status_code == 200:
                clients = c_resp.json().get("data", [])

            i_resp = client.get(
                f"{cfg['url']}/api/v1/invoices", params={"per_page": 15}, headers=headers
            )
            if i_resp.status_code == 200:
                invoices = i_resp.json().get("data", [])

            p_resp = client.get(
                f"{cfg['url']}/api/v1/payments", params={"per_page": 15}, headers=headers
            )
            if p_resp.status_code == 200:
                payments = p_resp.json().get("data", [])
    except Exception as exc:
        error = f"Could not reach Invoice Ninja: {exc}"

    return clients, invoices, payments, error
