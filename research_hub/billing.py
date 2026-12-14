"""Billing and payment gateway module for Researca Research Hub.

Supports Razorpay and Cashfree providers in sandbox mode. All payment
processing happens through provider-hosted checkout; this server only
creates orders, verifies webhooks, and manages entitlements.

No card numbers, CVVs, or payment credentials are stored server-side.

Webhook signature verification is mandatory for all provider callbacks.
Idempotency keys prevent duplicate event processing.
All data is per-user scoped.
"""

import hashlib
import hmac
import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from research_hub import db


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _generate_id() -> str:
    return f"pay_{uuid.uuid4().hex[:24]}"


# ---------------------------------------------------------------------------
# Provider interface
# ---------------------------------------------------------------------------

class PaymentProvider:
    """Abstract base class for payment providers.

    Subclasses implement provider-specific order creation and webhook
    signature verification. Sandbox mode is used unless live credentials
    are explicitly configured via environment variables.
    """

    name: str = ""

    def create_order(self, amount: int, currency: str, receipt: str,
                     metadata: dict) -> dict:
        """Create a payment order with the provider.

        Returns a dict with keys:
            provider_order_id: str
            amount: int
            currency: str
            status: str
            checkout_url: str | None  (optional, for hosted checkout)
        """
        raise NotImplementedError

    def verify_webhook(self, body: bytes, headers: dict) -> dict | None:
        """Verify a webhook signature and return the parsed event.

        Returns a dict with:
            event_id: str
            event_type: str
            payload: dict
        Returns None if the signature is invalid.
        """
        raise NotImplementedError

    def get_order_status(self, provider_order_id: str) -> dict:
        """Fetch the current status of an order from the provider."""
        raise NotImplementedError


class RazorpayProvider(PaymentProvider):
    """Razorpay payment provider (sandbox mode by default).

    Environment variables:
        RH_RAZORPAY_KEY_ID - Razorpay key ID
        RH_RAZORPAY_KEY_SECRET - Razorpay key secret
        RH_PAYMENT_MODE - "sandbox" (default) or "live"
    """

    name = "razorpay"

    def __init__(self):
        import os
        self.key_id = os.environ.get("RH_RAZORPAY_KEY_ID", "")
        self.key_secret = os.environ.get("RH_RAZORPAY_KEY_SECRET", "")
        self.mode = os.environ.get("RH_PAYMENT_MODE", "sandbox")

    def create_order(self, amount: int, currency: str, receipt: str,
                     metadata: dict) -> dict:
        """Create a Razorpay order.

        In sandbox mode, returns a simulated order. In live mode, calls
        the Razorpay API.
        """
        import os
        if self.mode != "live":
            # Sandbox mode - simulate order creation
            order_id = f"razorpay_order_{_generate_id()[5:]}"
            return {
                "provider_order_id": order_id,
                "amount": amount,
                "currency": currency,
                "status": "created",
                "checkout_url": None,  # Frontend will use Razorpay SDK
            }

        # Live mode - call Razorpay API
        try:
            import requests
            auth = (self.key_id, self.key_secret)
            data = {
                "amount": amount,
                "currency": currency,
                "receipt": receipt,
                "notes": metadata,
            }
            resp = requests.post(
                "https://api.razorpay.com/v1/orders",
                auth=auth,
                json=data,
                timeout=10,
            )
            if resp.status_code != 200:
                raise Exception(f"Razorpay API error: {resp.status_code} {resp.text}")
            data = resp.json()
            return {
                "provider_order_id": data["id"],
                "amount": data["amount"],
                "currency": data["currency"],
                "status": data["status"],
                "checkout_url": None,
            }
        except Exception as exc:
            raise Exception(f"Razorpay order creation failed: {exc}")

    def verify_webhook(self, body: bytes, headers: dict) -> dict | None:
        """Verify Razorpay webhook signature using HMAC-SHA256."""
        import hmac
        import hashlib

        webhook_secret = os.environ.get("RH_RAZORPAY_WEBHOOK_SECRET", "")
        if not webhook_secret:
            return None

        signature = headers.get("X-Razorpay-Signature", "")
        if not signature:
            return None

        expected = hmac.new(
            webhook_secret.encode("utf-8"),
            body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(signature, expected):
            return None

        try:
            payload = json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

        event = payload.get("event", "")
        payload_data = payload.get("payload", {})

        # Extract the payment/order entity from the payload
        entity = None
        for key in ("payment", "order", "refund", "subscription"):
            if key in payload_data:
                entity = payload_data[key].get("entity", {})
                break

        return {
            "event_id": payload.get("id", ""),
            "event_type": event,
            "payload": entity,
        }

    def get_order_status(self, provider_order_id: str) -> dict:
        """Fetch order status from Razorpay."""
        import os
        if self.mode != "live":
            return {"status": "paid", "provider_order_id": provider_order_id}

        try:
            import requests
            auth = (self.key_id, self.key_secret)
            resp = requests.get(
                f"https://api.razorpay.com/v1/orders/{provider_order_id}",
                auth=auth,
                timeout=10,
            )
            if resp.status_code != 200:
                raise Exception(f"Razorpay API error: {resp.status_code}")
            data = resp.json()
            return {
                "provider_order_id": data["id"],
                "status": data["status"],
                "amount": data["amount"],
                "currency": data["currency"],
            }
        except Exception as exc:
            raise Exception(f"Razorpay order status failed: {exc}")


class CashfreeProvider(PaymentProvider):
    """Cashfree payment provider (sandbox mode by default).

    Environment variables:
        RH_CASHFREE_APP_ID - Cashfree app ID
        RH_CASHFREE_SECRET_KEY - Cashfree secret key
        RH_PAYMENT_MODE - "sandbox" (default) or "live"
    """

    name = "cashfree"

    def __init__(self):
        import os
        self.app_id = os.environ.get("RH_CASHFREE_APP_ID", "")
        self.secret_key = os.environ.get("RH_CASHFREE_SECRET_KEY", "")
        self.mode = os.environ.get("RH_PAYMENT_MODE", "sandbox")

    def create_order(self, amount: int, currency: str, receipt: str,
                     metadata: dict) -> dict:
        """Create a Cashfree order."""
        import os
        if self.mode != "live":
            order_id = f"cf_order_{_generate_id()[5:]}"
            return {
                "provider_order_id": order_id,
                "amount": amount,
                "currency": currency,
                "status": "ACTIVE",
                "checkout_url": None,
            }

        try:
            import requests
            headers = {
                "X-Client-Id": self.app_id,
                "X-Client-Secret": self.secret_key,
                "X-Api-Version": "2022-09-01",
                "Content-Type": "application/json",
            }
            data = {
                "order_amount": amount,
                "order_currency": currency,
                "order_receipt": receipt,
                "order_note": json.dumps(metadata),
                "customer_details": {
                    "customer_id": metadata.get("user_id", ""),
                },
            }
            resp = requests.post(
                "https://api.cashfree.com/pg/orders",
                headers=headers,
                json=data,
                timeout=10,
            )
            if resp.status_code not in (200, 201):
                raise Exception(f"Cashfree API error: {resp.status_code} {resp.text}")
            data = resp.json()
            return {
                "provider_order_id": data.get("order_id", ""),
                "amount": data.get("order_amount", amount),
                "currency": data.get("order_currency", currency),
                "status": data.get("order_status", "ACTIVE"),
                "checkout_url": None,
            }
        except Exception as exc:
            raise Exception(f"Cashfree order creation failed: {exc}")

    def verify_webhook(self, body: bytes, headers: dict) -> dict | None:
        """Verify Cashfree webhook signature."""
        import hmac
        import hashlib

        secret_key = os.environ.get("RH_CASHFREE_SECRET_KEY", "")
        if not secret_key:
            return None

        signature = headers.get("x-webhook-signature", "")
        if not signature:
            return None

        expected = hmac.new(
            secret_key.encode("utf-8"),
            body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(signature, expected):
            return None

        try:
            payload = json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

        return {
            "event_id": payload.get("data", {}).get("order", {}).get("order_id", ""),
            "event_type": payload.get("data", {}).get("order", {}).get("order_status", ""),
            "payload": payload.get("data", {}),
        }

    def get_order_status(self, provider_order_id: str) -> dict:
        """Fetch order status from Cashfree."""
        import os
        if self.mode != "live":
            return {"status": "paid", "provider_order_id": provider_order_id}

        try:
            import requests
            headers = {
                "X-Client-Id": self.app_id,
                "X-Client-Secret": self.secret_key,
                "X-Api-Version": "2022-09-01",
            }
            resp = requests.get(
                f"https://api.cashfree.com/pg/orders/{provider_order_id}",
                headers=headers,
                timeout=10,
            )
            if resp.status_code != 200:
                raise Exception(f"Cashfree API error: {resp.status_code}")
            data = resp.json()
            return {
                "provider_order_id": data.get("order_id", ""),
                "status": data.get("order_status", ""),
                "amount": data.get("order_amount", 0),
                "currency": data.get("order_currency", "INR"),
            }
        except Exception as exc:
            raise Exception(f"Cashfree order status failed: {exc}")


# Provider registry
_PROVIDERS = {
    "razorpay": RazorpayProvider(),
    "cashfree": CashfreeProvider(),
}


def get_provider(provider_name: str) -> PaymentProvider:
    """Get a payment provider by name."""
    if provider_name not in _PROVIDERS:
        raise ValueError(f"Unknown payment provider: {provider_name}")
    return _PROVIDERS[provider_name]


# ---------------------------------------------------------------------------
# Service functions
# ---------------------------------------------------------------------------

def create_customer(user: dict, provider: str) -> dict:
    """Get or create a billing customer for a user."""
    user_id = user["id"]
    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM billing_customers WHERE user_id = ? AND provider = ?",
            (user_id, provider),
        ).fetchone()
        if row:
            return dict(row)

        customer_id = _generate_id()
        con.execute(
            """INSERT INTO billing_customers
               (id, user_id, provider, provider_customer_id, email, name,
                created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (customer_id, user_id, provider, "", user.get("email", ""),
             user.get("username", ""), _now(), _now()),
        )
        con.commit()
        row = con.execute(
            "SELECT * FROM billing_customers WHERE id = ?", (customer_id,)
        ).fetchone()
        return dict(row)
    finally:
        con.close()


def create_order(user: dict, provider_name: str, plan_id: str,
                 amount: int, currency: str) -> dict:
    """Create a payment order for a user."""
    user_id = user["id"]
    provider = get_provider(provider_name)

    # Get or create customer
    customer = create_customer(user, provider_name)

    order_id = _generate_id()
    receipt = f"order_{order_id}"
    metadata = {"user_id": user_id, "plan_id": plan_id}

    # Create order with provider
    provider_result = provider.create_order(amount, currency, receipt, metadata)

    con = db.connect()
    try:
        with con:
            con.execute(
                """INSERT INTO payment_orders
                   (id, user_id, provider, provider_order_id, amount, currency,
                    status, receipt, metadata, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (order_id, user_id, provider_name,
                 provider_result["provider_order_id"], amount, currency,
                 provider_result["status"], receipt,
                 json.dumps(metadata), _now(), _now()),
            )
    finally:
        con.close()

    return {
        "order_id": order_id,
        "provider_order_id": provider_result["provider_order_id"],
        "amount": amount,
        "currency": currency,
        "status": provider_result["status"],
        "checkout_url": provider_result.get("checkout_url"),
    }


def get_order(order_id: str, user: dict) -> dict | None:
    """Get payment order by ID, with user scoping."""
    con = db.connect()
    try:
        row = con.execute(
            "SELECT * FROM payment_orders WHERE id = ? AND user_id = ?",
            (order_id, user["id"]),
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def list_orders(user: dict, limit: int = 50) -> list:
    """List payment orders for a user."""
    con = db.connect()
    try:
        rows = con.execute(
            """SELECT * FROM payment_orders
               WHERE user_id = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (user["id"], limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()


def handle_webhook(provider_name: str, body: bytes, headers: dict) -> dict | None:
    """Process a webhook from a payment provider.

    Verifies signature, checks idempotency, and updates payment order
    and subscription status accordingly.
    """
    provider = get_provider(provider_name)

    # Verify webhook signature
    event = provider.verify_webhook(body, headers)
    if not event:
        return None

    event_id = event.get("event_id", "")
    event_type = event.get("event_type", "")
    payload = event.get("payload", {})

    # Idempotency check
    con = db.connect()
    try:
        existing = con.execute(
            "SELECT id FROM payment_events WHERE provider = ? AND event_id = ?",
            (provider_name, event_id),
        ).fetchone()
        if existing:
            return {"status": "duplicate", "event_id": event_id}

        # Record the event
        con.execute(
            """INSERT INTO payment_events
               (id, provider, event_id, event_type, payload, processed, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (_generate_id(), provider_name, event_id, event_type,
             json.dumps(payload), 0, _now()),
        )

        # Update payment order based on event
        provider_order_id = (
            payload.get("order_id", "")
            or payload.get("order", {}).get("order_id", "")
            or payload.get("order", {}).get("id", "")
        )

        if provider_order_id:
            con.execute(
                """UPDATE payment_orders
                   SET status = ?, updated_at = ?
                   WHERE provider_order_id = ? AND provider = ?""",
                (event_type, _now(), provider_order_id, provider_name),
            )

            # If payment succeeded, create/update subscription
            if event_type in ("payment.captured", "order.paid",
                              "order.status.changed", "order.completed"):
                order_row = con.execute(
                    "SELECT * FROM payment_orders WHERE provider_order_id = ?",
                    (provider_order_id,),
                ).fetchone()
                if order_row:
                    order_row = dict(order_row)
                    plan_id = json.loads(order_row["metadata"] or "{}").get(
                        "plan_id", "free"
                    )
                    # Update or create subscription
                    existing_sub = con.execute(
                        "SELECT * FROM subscriptions WHERE user_id = ?",
                        (order_row["user_id"],),
                    ).fetchone()
                    if existing_sub:
                        con.execute(
                            """UPDATE subscriptions
                               SET status = 'active',
                                   provider_subscription_id = ?,
                                   current_period_end = ?,
                                   updated_at = ?
                               WHERE user_id = ?""",
                            (provider_order_id,
                             _now(), _now(), order_row["user_id"]),
                        )
                    else:
                        con.execute(
                            """INSERT INTO subscriptions
                               (id, user_id, plan_id, provider,
                                provider_subscription_id, status,
                                current_period_start, current_period_end,
                                created_at, updated_at)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (_generate_id(), order_row["user_id"], plan_id,
                             provider_name, provider_order_id, "active",
                             _now(), _now(), _now(), _now()),
                        )

        con.commit()
        return {"status": "processed", "event_id": event_id}
    finally:
        con.close()


def get_subscription(user: dict) -> dict | None:
    """Get the user's active subscription."""
    con = db.connect()
    try:
        row = con.execute(
            """SELECT * FROM subscriptions
               WHERE user_id = ?
               ORDER BY created_at DESC
               LIMIT 1""",
            (user["id"],),
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def cancel_subscription(user: dict) -> dict | None:
    """Cancel a user's subscription."""
    con = db.connect()
    try:
        row = con.execute(
            """SELECT * FROM subscriptions
               WHERE user_id = ? AND status = 'active'
               ORDER BY created_at DESC LIMIT 1""",
            (user["id"],),
        ).fetchone()
        if not row:
            return None

        with con:
            con.execute(
                """UPDATE subscriptions
                   SET status = 'cancelled',
                       cancel_at_period_end = 1,
                       updated_at = ?
                   WHERE id = ?""",
                (_now(), row["id"]),
            )
        return dict(row)
    finally:
        con.close()


def create_refund(user: dict, payment_order_id: str,
                  amount: int, reason: str) -> dict | None:
    """Create a refund record for a payment order."""
    user_id = user["id"]
    con = db.connect()
    try:
        order = con.execute(
            "SELECT * FROM payment_orders WHERE id = ? AND user_id = ?",
            (payment_order_id, user_id),
        ).fetchone()
        if not order:
            return None

        refund_id = _generate_id()
        con.execute(
            """INSERT INTO refund_records
               (id, payment_order_id, user_id, amount, currency, reason,
                status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (refund_id, payment_order_id, user_id, amount,
             order["currency"], reason, "pending",
             _now(), _now()),
        )
        con.commit()
        row = con.execute(
            "SELECT * FROM refund_records WHERE id = ?", (refund_id,)
        ).fetchone()
        return dict(row)
    finally:
        con.close()


def list_refunds(user: dict) -> list:
    """List refund records for a user."""
    con = db.connect()
    try:
        rows = con.execute(
            """SELECT * FROM refund_records
               WHERE user_id = ?
               ORDER BY created_at DESC""",
            (user["id"],),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()


def init_default_plans() -> None:
    """Create default billing plans if none exist."""
    con = db.connect()
    try:
        count = con.execute("SELECT COUNT(*) FROM billing_plans").fetchone()[0]
        if count > 0:
            return

        now = _now()
        plans = [
            ("free", "Free Plan", 0, "INR", "month", 1,
             json.dumps(["Public literature search", "Save up to 5 papers"]),
             1),
            ("basic", "Basic Plan", 29900, "INR", "month", 1,
             json.dumps(["Unlimited paper saves", "OpenAlex verification",
                         "Export to PDF", "Originality checks"]),
             1),
            ("premium", "Premium Plan", 79900, "INR", "month", 1,
             json.dumps(["Everything in Basic", "Journal submission tracking",
                         "Manuscript drafting", "Priority support"]),
             1),
        ]
        for plan in plans:
            con.execute(
                """INSERT INTO billing_plans
                   (id, name, description, amount, currency, interval,
                    interval_count, features, active, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                plan + (now, now),
            )
        con.commit()
    finally:
        con.close()