import os
from datetime import date, datetime
import httpx


def get_akaunting_config():
    """Return Akaunting connection settings from environment variables."""
    return {
        "url": os.environ.get("AKAUNTING_URL", "").strip().rstrip("/"),
        "email": os.environ.get("AKAUNTING_EMAIL", "").strip(),
        "password": os.environ.get("AKAUNTING_PASSWORD", "").strip(),
        "company_id": os.environ.get("AKAUNTING_COMPANY_ID", "1").strip() or "1",
    }


def is_akaunting_configured():
    cfg = get_akaunting_config()
    return bool(cfg["url"] and cfg["email"] and cfg["password"])


def _headers(company_id):
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "X-Company": str(company_id),
    }


def test_akaunting_connection():
    """Verify credentials and company access against Akaunting /api/accounts."""
    cfg = get_akaunting_config()
    if not is_akaunting_configured():
        return False, "Akaunting environment variables (AKAUNTING_URL, AKAUNTING_EMAIL, AKAUNTING_PASSWORD) are not set."

    try:
        with httpx.Client(timeout=12.0, auth=(cfg["email"], cfg["password"])) as client:
            resp = client.get(
                f"{cfg['url']}/api/accounts",
                headers=_headers(cfg["company_id"]),
            )
        if resp.status_code == 200:
            data = resp.json().get("data", [])
            return True, f"Connected to Akaunting ({len(data)} account(s) found)."
        return False, f"Akaunting returned HTTP {resp.status_code}: {resp.text[:200]}"
    except Exception as exc:
        return False, f"Connection error: {exc}"


def _fetch_default_account_and_category(client, cfg):
    """Fetch first available account (id + currency) and expense category id from Akaunting."""
    headers = _headers(cfg["company_id"])

    acc_resp = client.get(f"{cfg['url']}/api/accounts", headers=headers)
    acc_resp.raise_for_status()
    accounts = acc_resp.json().get("data", [])
    if not accounts:
        raise ValueError("No bank/cash accounts found in Akaunting.")
    account_id = accounts[0]["id"]
    currency_code = accounts[0].get("currency_code") or "USD"

    cat_resp = client.get(
        f"{cfg['url']}/api/categories",
        params={"search": "type:expense"},
        headers=headers,
    )
    category_id = 1
    if cat_resp.status_code == 200:
        categories = cat_resp.json().get("data", [])
        if categories:
            category_id = categories[0]["id"]

    return account_id, currency_code, category_id


def push_expense_to_akaunting(amount, paid_at, description, reference):
    """Create an expense transaction in Akaunting via POST /api/transactions."""
    cfg = get_akaunting_config()
    if not is_akaunting_configured():
        return False, "Akaunting is not configured in .env."

    if isinstance(paid_at, datetime):
        paid_at_str = paid_at.strftime("%Y-%m-%d %H:%M:%S")
    elif isinstance(paid_at, date):
        paid_at_str = f"{paid_at.isoformat()} 09:00:00"
    else:
        paid_at_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with httpx.Client(timeout=15.0, auth=(cfg["email"], cfg["password"])) as client:
            account_id, currency_code, category_id = _fetch_default_account_and_category(
                client, cfg
            )
            tx_number = f"{reference}-{int(datetime.now().timestamp()) % 100000}"
            payload = {
                "type": "expense",
                "number": tx_number,
                "paid_at": paid_at_str,
                "amount": float(amount),
                "currency_code": currency_code,
                "currency_rate": 1,
                "account_id": account_id,
                "category_id": category_id,
                "payment_method": "offline-payments.cash.1",
                "description": description,
                "reference": reference,
            }
            resp = client.post(
                f"{cfg['url']}/api/transactions",
                json=payload,
                headers=_headers(cfg["company_id"]),
            )
        if resp.status_code in (200, 201):
            return True, "Expense synced to Akaunting successfully."
        return False, f"Akaunting rejected transaction (HTTP {resp.status_code}): {resp.text[:250]}"
    except Exception as exc:
        return False, f"Failed to sync to Akaunting: {exc}"


def fetch_akaunting_overview():
    """Fetch items and recent transactions from Judy's Akaunting to display in HR."""
    cfg = get_akaunting_config()
    if not is_akaunting_configured():
        return [], [], "Akaunting is not configured."

    headers = _headers(cfg["company_id"])
    items = []
    transactions = []
    error = None

    try:
        with httpx.Client(timeout=8.0, auth=(cfg["email"], cfg["password"])) as client:
            items_resp = client.get(f"{cfg['url']}/api/items", headers=headers)
            if items_resp.status_code == 200:
                items = items_resp.json().get("data", [])[:15]

            tx_resp = client.get(
                f"{cfg['url']}/api/transactions",
                params={"limit": 10},
                headers=headers,
            )
            if tx_resp.status_code == 200:
                transactions = tx_resp.json().get("data", [])[:10]
    except Exception as exc:
        error = f"Could not reach Akaunting: {exc}"

    return items, transactions, error

