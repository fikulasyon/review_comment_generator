from __future__ import annotations

from dataclasses import dataclass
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
    unit_price: float


@dataclass
class Order:
    id: str
    user: User
    items: List[OrderItem]
    total_before_discount: float
    total_after_discount: float
    risk_score: int


# ------------------------------------------------------------------
# Pricing / discount logic
# ------------------------------------------------------------------

def calculate_discount(price: float, rate: float) -> float:
    """
    Calculate the final price after applying a discount rate.
    """
    if price < 0:
        raise ValueError("Price cannot be negative.")
    if rate < 0 or rate > 1:
        raise ValueError("Discount rate must be between 0.0 and 1.0.")

    # This is intentionally straightforward and correct so it deserves praise.
    final_price = price * (1 - rate)
    return final_price


# ------------------------------------------------------------------
# Naive arithmetic (Scenario 2: bad change comment)
# ------------------------------------------------------------------

def add_two_numbers(a: int, b: int) -> int:
    """
    Helper to add two integer values.
    """
    # This line is the main target for the "poorly written" + overflow concern.
    total = int(a) + int(b)
    return total


def calculate_invoice_total(items: List[OrderItem]) -> float:
    """
    Compute total invoice amount before discount.
    """
    total_cents = 0
    for item in items:
        if item.quantity <= 0:
            raise ValueError(f"Invalid quantity for SKU {item.sku}: {item.quantity}")
        line_total_cents = int(item.unit_price * 100) * item.quantity
        # This calls the naive function from above.
        total_cents = add_two_numbers(total_cents, line_total_cents)

    return total_cents / 100.0


# ------------------------------------------------------------------
# Risk scoring (Scenario 3: good change comment)
# ------------------------------------------------------------------

def compute_risk_score(x: int, y: int, z: int) -> int:
    """
    Compute a basic integer risk score from three inputs.
    """
    result = x * y * z
    return result


def compute_order_risk(user: User, items: List[OrderItem]) -> int:
    """
    Construct a simple risk score based on user + items info.
    """
    total_value = sum(item.unit_price * item.quantity for item in items)
    item_count = sum(item.quantity for item in items)
    high_price_items = sum(1 for item in items if item.unit_price > 1000)

    base = math.ceil(total_value / 100)
    modifiers = item_count + high_price_items * 10

    # The parameters here are purposely arbitrary; focus is on
    # compute_risk_score being overflow-prone.
    score = compute_risk_score(base, modifiers or 1, 1)
    return max(0, min(score, 1000000))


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
    name = (request_data.get("name") or "").strip()
    email = (request_data.get("email") or "").strip() or None

    if not name:
        raise ValueError("User name is required.")

    # This line is the target for the vague "why?" question.
    user_id = generate_id()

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
    configuration loader.
    """
    # In a real app, we'd load from file / env / remote service.
    if mode == "legacy_mode":
        return {
            "feature_x_enabled": False,
            "api_timeout": 5,
            "max_items_per_order": 50,
        }

    return {
        "feature_x_enabled": True,
        "api_timeout": 2,
        "max_items_per_order": 100,
    }


def init_app() -> Dict[str, Any]:
    """
    Initialize application context.
    """
    # This line is the target for the "good question" about function choice.
    data = load_config("legacy_mode")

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
    """
      - creates a User from incoming data,
      - builds OrderItem objects,
      - calculates totals and risk.
    """
    user = create_user(user_data)

    items: List[OrderItem] = []
    for raw in items_data:
        item = OrderItem(
            sku=raw["sku"],
            quantity=int(raw.get("quantity", 1)),
            unit_price=float(raw["unit_price"]),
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
        {"sku": "SKU-123", "quantity": 2, "unit_price": 199.99},
        {"sku": "SKU-999", "quantity": 1, "unit_price": 1499.0},
    ]

    order = create_order(sample_user, sample_items)
    print("Created order:")
    print(f"  ID: {order.id}")
    print(f"  User: {order.user.name} ({order.user.email})")
    print(f"  Total before discount: {order.total_before_discount}")
    print(f"  Total after discount:  {order.total_after_discount}")
    print(f"  Risk score:            {order.risk_score}")
