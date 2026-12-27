
import sqlite3
import uuid
import json

from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.auth import get_current_user, DB_PATH

router = APIRouter(prefix="/api")


# ---------------- DATABASE TABLES ----------------

def initialize_commerce_database():
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS carts (
                user_id TEXT PRIMARY KEY,
                restaurant_id TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cart_items (
                user_id TEXT NOT NULL,
                dish_id TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                PRIMARY KEY (user_id, dish_id)
            );

            CREATE TABLE IF NOT EXISTS confirmations (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                total REAL NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                restaurant_id TEXT NOT NULL,
                total REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS order_eta (
                order_id TEXT PRIMARY KEY,
                eta_minutes INTEGER NOT NULL,
                estimated_delivery_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS order_items (
                order_id TEXT NOT NULL,
                dish_id TEXT NOT NULL,
                quantity INTEGER NOT NULL
            );
        """)


initialize_commerce_database()


# ---------------- DATASET ----------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "twiggy_genie_v1"

with open(DATA_DIR / "restaurants.json", encoding="utf-8") as f:
    restaurants = json.load(f)

with open(DATA_DIR / "dishes.json", encoding="utf-8") as f:
    dishes = json.load(f)

restaurant_map = {r["id"]: r for r in restaurants}
dish_map = {d["id"]: d for d in dishes}


# ---------------- REQUEST MODELS ----------------

class AddItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class PreviewRequest(BaseModel):
    large_order_confirmed: bool = False


class PlaceOrderRequest(BaseModel):
    confirmation_id: str


# ---------------- SAFETY CHECKS ----------------

def check_dish_safety(dish, user):

    diet = user["diet"]
    veg_type = dish["veg_type"]

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=403,
            detail="This dish does not match your vegetarian diet"
        )

    if diet == "jain":
        if veg_type != "veg" or not dish["jain_friendly"]:
            raise HTTPException(
                status_code=403,
                detail="This dish is not Jain-friendly"
            )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=403,
            detail="Non-vegetarian food is not allowed"
        )

    user_allergens = {
        a.strip().lower() for a in user["allergens"]
    }

    dish_allergens = {
        a.strip().lower() for a in dish["allergens"]
    }

    unsafe = user_allergens.intersection(dish_allergens)

    if unsafe:
        raise HTTPException(
            status_code=403,
            detail="Dish contains your restricted allergen"
        )


def get_cart_details(user_id):

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        cart = conn.execute(
            "SELECT * FROM carts WHERE user_id = ?",
            (user_id,)
        ).fetchone()

        if not cart:
            return {
                "items": [],
                "total": 0,
                "restaurant_id": None
            }

        rows = conn.execute("""
            SELECT dish_id, quantity
            FROM cart_items
            WHERE user_id = ?
        """, (user_id,)).fetchall()

    items = []
    total = 0

    for row in rows:
        dish = dish_map[row["dish_id"]]
        quantity = row["quantity"]
        subtotal = dish["price"] * quantity

        items.append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "price": dish["price"],
            "quantity": quantity,
            "subtotal": subtotal
        })

        total += subtotal

    return {
        "restaurant_id": cart["restaurant_id"],
        "items": items,
        "total": total
    }


# ---------------- ADD TO CART ----------------

@router.post("/cart/add")
def add_to_cart(
    data: AddItemRequest,
    user=Depends(get_current_user)
):

    dish = dish_map.get(data.dish_id)

    if not dish:
        raise HTTPException(404, "Dish not found")

    check_dish_safety(dish, user)

    restaurant = restaurant_map[dish["restaurant_id"]]

    if not restaurant["is_open"]:
        raise HTTPException(
            403,
            "This restaurant is currently closed"
        )

    if restaurant["city"].lower() != user["city"].lower():
        raise HTTPException(
            403,
            "Restaurant is outside your selected city"
        )

    with sqlite3.connect(DB_PATH) as conn:

        existing = conn.execute(
            "SELECT restaurant_id FROM carts WHERE user_id = ?",
            (user["id"],)
        ).fetchone()

        if existing and existing[0] != restaurant["id"]:
            raise HTTPException(
                409,
                "Your cart contains items from another restaurant. Clear it first."
            )

        conn.execute(
            "INSERT OR REPLACE INTO carts VALUES (?, ?)",
            (user["id"], restaurant["id"])
        )

        conn.execute("""
            INSERT INTO cart_items (user_id, dish_id, quantity)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, dish_id)
            DO UPDATE SET quantity = quantity + excluded.quantity
        """, (user["id"], dish["id"], data.quantity))

    return {
        "message": "Item added successfully",
        "cart": get_cart_details(user["id"])
    }


# ---------------- VIEW CART ----------------

@router.get("/cart")
def view_cart(user=Depends(get_current_user)):
    return get_cart_details(user["id"])


# ---------------- CLEAR CART ----------------

@router.delete("/cart")
def clear_cart(user=Depends(get_current_user)):

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "DELETE FROM cart_items WHERE user_id = ?",
            (user["id"],)
        )
        conn.execute(
            "DELETE FROM carts WHERE user_id = ?",
            (user["id"],)
        )

    return {"message": "Cart cleared"}


# ---------------- PREVIEW ORDER ----------------

@router.post("/orders/preview")
def preview_order(
    data: PreviewRequest,
    user=Depends(get_current_user)
):

    cart = get_cart_details(user["id"])

    if not cart["items"]:
        raise HTTPException(400, "Your cart is empty")

    restaurant = restaurant_map[cart["restaurant_id"]]

    if not restaurant["is_open"]:
        raise HTTPException(
            403,
            "Restaurant is closed and cannot accept orders"
        )

    if cart["total"] > 2000 and not data.large_order_confirmed:
        return {
            "requires_extra_confirmation": True,
            "message": "Your order exceeds ₹2,000. Please confirm that you want to continue.",
            "total": cart["total"]
        }

    confirmation_id = str(uuid.uuid4())

    expiry = (
        datetime.now(timezone.utc) + timedelta(minutes=5)
    ).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO confirmations
            (id, user_id, total, expires_at, used)
            VALUES (?, ?, ?, ?, 0)
        """, (
            confirmation_id,
            user["id"],
            cart["total"],
            expiry
        ))

    return {
        "confirmation_id": confirmation_id,
        "expires_in_seconds": 300,
        "restaurant": restaurant["name"],
        "items": cart["items"],
        "total": cart["total"],
        "message": "Please confirm before placing your order."
    }


# ---------------- PLACE ORDER ----------------

@router.post("/orders/place")
def place_order(
    data: PlaceOrderRequest,
    user=Depends(get_current_user)
):

    now = datetime.now(timezone.utc)

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        confirmation = conn.execute("""
            SELECT * FROM confirmations
            WHERE id = ? AND user_id = ? AND used = 0
        """, (
            data.confirmation_id,
            user["id"]
        )).fetchone()

        if not confirmation:
            raise HTTPException(
                403,
                "Invalid or already-used confirmation ID"
            )

        expiry = datetime.fromisoformat(
            confirmation["expires_at"]
        )

        if now >= expiry:
            raise HTTPException(
                403,
                "Confirmation has expired. Preview your order again."
            )

        cart = get_cart_details(user["id"])

        if not cart["items"]:
            raise HTTPException(400, "Your cart is empty")

        if cart["total"] != confirmation["total"]:
            raise HTTPException(
                409,
                "Cart changed after preview. Preview again."
            )

        restaurant = restaurant_map[cart["restaurant_id"]]

        if not restaurant["is_open"]:
            raise HTTPException(403, "Restaurant is closed")

        # Recheck every dish before ordering
        for item in cart["items"]:
            check_dish_safety(
                dish_map[item["dish_id"]],
                user
            )

        order_id = str(uuid.uuid4())

        created_at = now.isoformat()

        conn.execute("""
            INSERT INTO orders
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            order_id,
            user["id"],
            cart["restaurant_id"],
            cart["total"],
            "PLACED",
            created_at
        ))

        eta_minutes = 30
        estimated_delivery_at = (
            now + timedelta(minutes=eta_minutes)
        ).isoformat()

        conn.execute("""
            INSERT INTO order_eta
            VALUES (?, ?, ?)
        """, (
            order_id,
            eta_minutes,
            estimated_delivery_at
        ))

        for item in cart["items"]:
            conn.execute("""
                INSERT INTO order_items
                VALUES (?, ?, ?)
            """, (
                order_id,
                item["dish_id"],
                item["quantity"]
            ))

        conn.execute(
            "UPDATE confirmations SET used = 1 WHERE id = ?",
            (data.confirmation_id,)
        )

        conn.execute(
            "DELETE FROM cart_items WHERE user_id = ?",
            (user["id"],)
        )

        conn.execute(
            "DELETE FROM carts WHERE user_id = ?",
            (user["id"],)
        )

    return {
        "message": "Order placed successfully",
        "order_id": order_id,
        "status": "PLACED",
        "total": cart["total"],
        "eta_minutes": eta_minutes,
        "estimated_delivery_at": estimated_delivery_at
    }


# ---------------- TRACK ORDER ----------------

@router.get("/orders/{order_id}")
def track_order(
    order_id: str,
    user=Depends(get_current_user)
):

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        order = conn.execute("""
            SELECT orders.*, order_eta.eta_minutes,
                   order_eta.estimated_delivery_at
            FROM orders
            LEFT JOIN order_eta ON orders.id = order_eta.order_id
            WHERE orders.id = ? AND orders.user_id = ?
        """, (order_id, user["id"])).fetchone()

    if not order:
        raise HTTPException(404, "Order not found")

    result = dict(order)
    delivery_at = result.get("estimated_delivery_at")

    if delivery_at:
        remaining = (
            datetime.fromisoformat(delivery_at) -
            datetime.now(timezone.utc)
        ).total_seconds()
        result["eta_minutes_remaining"] = max(
            0, int((remaining + 59) // 60)
        )

    return result


# ---------------- ORDER LIFECYCLE SIMULATOR ----------------

@router.post("/orders/{order_id}/simulate")
def simulate_order(
    order_id: str,
    user=Depends(get_current_user)
):
    transitions = {
        "PLACED": "PREPARING",
        "ACCEPTED": "PREPARING",
        "PREPARING": "READY",
        "READY": "OUT_FOR_DELIVERY",
        "OUT_FOR_DELIVERY": "DELIVERED"
    }

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        order = conn.execute("""
            SELECT orders.status, order_eta.eta_minutes,
                   order_eta.estimated_delivery_at
            FROM orders
            LEFT JOIN order_eta ON orders.id = order_eta.order_id
            WHERE orders.id = ? AND orders.user_id = ?
        """, (order_id, user["id"])).fetchone()

        if not order:
            raise HTTPException(404, "Order not found")

        current_status = order["status"]

        if current_status not in transitions:
            raise HTTPException(
                409,
                "Order cannot be advanced from its current status"
            )

        next_status = transitions[current_status]

        conn.execute("""
            UPDATE orders SET status = ?
            WHERE id = ? AND user_id = ?
        """, (next_status, order_id, user["id"]))

    return {
        "message": "Order status advanced successfully",
        "order_id": order_id,
        "previous_status": current_status,
        "status": next_status,
        "eta_minutes": order["eta_minutes"],
        "estimated_delivery_at": order["estimated_delivery_at"]
    }


# ---------------- CANCEL ORDER ----------------

@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user=Depends(get_current_user)
):

    with sqlite3.connect(DB_PATH) as conn:
        order = conn.execute("""
            SELECT status FROM orders
            WHERE id = ? AND user_id = ?
        """, (order_id, user["id"])).fetchone()

        if not order:
            raise HTTPException(404, "Order not found")

        if order[0] not in ["PLACED", "ACCEPTED"]:
            raise HTTPException(
                409,
                "This order can no longer be cancelled"
            )

        conn.execute("""
            UPDATE orders
            SET status = 'CANCELLED'
            WHERE id = ? AND user_id = ?
        """, (order_id, user["id"]))

    return {
        "message": "Order cancelled",
        "order_id": order_id,
        "status": "CANCELLED"
    }
