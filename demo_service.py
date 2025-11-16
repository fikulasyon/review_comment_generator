"""
demo_service.py
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from uuid import uuid4
import logging
import math

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Domain models
# ------------------------------------------------------------------

@dataclass
class User:
    id: str
    name: str
    email: Optional[str]
    is_active: bool = True
    discount_rate: float = 0.0  # 0.0–1.0


@dataclass
class OrderItem:
    sku: str
    quantity: int
    unit_price: Decimal  # price in currency units


@dataclass
class Order:
    id: str
    user: User
    items: List[OrderItem]
    total_before_discount: Decimal
    total_after_discount: Decimal
    risk_score: int


# ------------------------------------------------------------------
# Pricing / discount logic
# ------------------------------------------------------------------

def calculate_discount(price: Decimal, rate: float) -> Decimal:
    """
    Calculate the final price after applying a discount rate.
    """
    if price < 0:
        raise ValueError("Price cannot be negative.")
    if rate < 0 or rate > 1:
        raise ValueError("Discount rate must be between 0.0 and 1.0.")

    # Straightforward, readable calculation – something a reviewer might praise.
    discounted = price * Decimal(1 - rate)
    return discounted.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)  # <-- Scenario 1 praise here


# ------------------------------------------------------------------
# Legacy cents arithmetic (Scenario 2: bad change comment)
# ------------------------------------------------------------------

def accumulate_cents(current_total_cents: int, line_total_cents: int) -> int:
    """
    Legacy helper that accumulates invoice totals in cents.
    """
    if current_total_cents < 0 or line_total_cents < 0:
        raise ValueError("Totals in cents cannot be negative.")

    # This is intentionally naive for the mockup; overflow risk is real in some DB setups.
    new_total = int(current_total_cents) + int(line_total_cents)  # <-- Scenario 2 bad change comment here
    return new_total


def calculate_invoice_total(items: List[OrderItem]) -> Decimal:
    """
    Compute total invoice amount before discount.
    """
    total_cents = 0
    for item in items:
        if item.quantity <= 0:
            raise ValueError(f"Invalid quantity for SKU {item.sku}: {item.quantity}")
        line_total_cents = int((item.unit_price * Decimal("100")).to_integral_value())
        line_total_cents *= item.quantity
        total_cents = accumulate_cents(total_cents, line_total_cents)

    return (Decimal(total_cents) / Decimal("100")).quantize(Decimal("0.01"))


# ------------------------------------------------------------------
# Fraud / risk scoring (Scenario 3: good change comment)
# ------------------------------------------------------------------

def compute_fraud_risk_score(
    total_amount_cents: int,
    chargeback_count: int,
    failed_login_count: int,
) -> int:
    """
    Compute a fraud risk score based on transaction metrics.
    """
    if total_amount_cents < 0:
        raise ValueError("Total amount cannot be negative.")
    if chargeback_count < 0 or failed_login_count < 0:
        raise ValueError("Counts cannot be negative.")

    # Very naive, overflow-prone formula for demo purposes.
    raw_score = total_amount_cents * (chargeback_count + 1) * (failed_login_count + 1)  # <-- Scenario 3 good change comment here

    # Compress the raw score into a smaller range using log scaling.
    # We guard against log(0) by forcing at least 1.
    safe_value = max(1, raw_score)
    scaled = int(math.log10(safe_value)) * 10
    return max(0, min(scaled, 100))


def compute_order_risk(user: User, items: List[OrderItem]) -> int:
    """
    Construct a simple risk score based on user + items info.
    """
    total_value = sum(item.unit_price * item.quantity for item in items)
    item_count = sum(item.quantity for item in items)
    high_price_items = sum(1 for item in items if item.unit_price > Decimal("1000"))

    total_cents = int((total_value * Decimal("100")).to_integral_value())
    base_chargeback_count = 1 if user.discount_rate > 0.2 else 0
    signals = base_chargeback_count + high_price_items

    score = compute_fraud_risk_score(
        total_amount_cents=total_cents,
        chargeback_count=signals,
        failed_login_count=item_count,
    )
    return score


# ------------------------------------------------------------------
# User creation (Scenario 4: bad question)
# ------------------------------------------------------------------

def generate_id() -> str:
    """Simple ID generator used in create_user."""
    return str(uuid4())


def create_user(request_data: Dict[str, Any]) -> User:
    """
    Create a User entity from raw request data.
    """
    name = (str(request_data.get("name") or "")).strip()
    email_raw = (str(request_data.get("email") or "")).strip()
    email = email_raw or None

    if not name:
        raise ValueError("User name is required.")

    # This line is the target for the vague "why?" question.
    user_id = generate_id()  # <-- Scenario 4 bad question here

    discount_rate = float(request_data.get("discount_rate") or 0.0)
    if discount_rate < 0 or discount_rate > 0.5:
        logger.warning("Suspicious discount_rate %s for new user", discount_rate)
        discount_rate = 0.0

    return User(
        id=user_id,
        name=name,
        email=email,
        discount_rate=discount_rate,
    )


# ------------------------------------------------------------------
# Config / app init (Scenario 5: good question)
# ------------------------------------------------------------------

def load_config(mode: str) -> Dict[str, Any]:
    """
    config loader.
    """
    if mode == "legacy_mode":
        return {
            "feature_x_enabled": False,
            "api_timeout": 5,
            "max_items_per_order": 50,
            "fraud_scoring_enabled": True,
        }

    return {
        "feature_x_enabled": True,
        "api_timeout": 2,
        "max_items_per_order": 100,
        "fraud_scoring_enabled": True,
    }


def init_app() -> Dict[str, Any]:
    """
    Initialize application context.
    """
    # This line is the target for the "good question" about function choice.
    data = load_config("legacy_mode")  # <-- Scenario 5 good question here

    if data["api_timeout"] <= 0:
        raise RuntimeError("Invalid configuration: api_timeout must be > 0")

    context = {
        "config": data,
        "status": "initialized",
        "version": "1.0.0",
    }
    logger.info("Application initialized with config: %s", data)
    return context


# ------------------------------------------------------------------
# Order factory tying things together
# ------------------------------------------------------------------

def create_order(user_data: Dict[str, Any], items_data: List[Dict[str, Any]]) -> Order:
    user = create_user(user_data)

    items: List[OrderItem] = []
    for raw in items_data:
        item = OrderItem(
            sku=str(raw["sku"]),
            quantity=int(raw.get("quantity", 1)),
            unit_price=Decimal(str(raw["unit_price"])),
        )
        items.append(item)

    total_before = calculate_invoice_total(items)
    total_after = calculate_discount(total_before, user.discount_rate)
    risk = compute_order_risk(user, items)

    order = Order(
        id=str(uuid4()),
        user=user,
        items=items,
        total_before_discount=total_before,
        total_after_discount=total_after,
        risk_score=risk,
    )
    return order


# ------------------------------------------------------------------
# Manual test harness (optional)
# ------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_app()

    sample_user = {
        "name": "Alice Example",
        "email": "alice@example.com",
        "discount_rate": 0.1,
    }
    sample_items = [
        {"sku": "SKU-123", "quantity": 2, "unit_price": "199.99"},
        {"sku": "SKU-999", "quantity": 1, "unit_price": "1499.00"},
    ]

    order = create_order(sample_user, sample_items)
    print("Created order:")
    print(f"  ID: {order.id}")
    print(f"  User: {order.user.name} ({order.user.email})")
    print(f"  Total before discount: {order.total_before_discount}")
    print(f"  Total after discount:  {order.total_after_discount}")
    print(f"  Risk score:            {order.risk_score}")
