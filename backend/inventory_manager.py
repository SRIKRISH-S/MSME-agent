"""
Inventory Manager — CRUD operations for the SQLite inventory table.
Handles stock queries, updates, and low-stock alerts.
"""

from database import get_db
from config import LOW_STOCK_THRESHOLD


def get_all_inventory() -> list[dict]:
    """Return all inventory items as a list of dicts."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM inventory ORDER BY category, item_name"
        ).fetchall()
        return [dict(row) for row in rows]


def get_item(item_name: str) -> dict | None:
    """Look up a single inventory item by name (case-insensitive)."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM inventory WHERE LOWER(item_name) = LOWER(?)",
            (item_name,),
        ).fetchone()
        return dict(row) if row else None


def check_items(items: list[dict]) -> list[dict]:
    """
    Check availability for a list of requested items.

    Args:
        items: [{"item": "rice", "quantity": 10}, ...]

    Returns:
        [{"item": "rice", "requested": 10, "available": 50,
          "shortage": 0, "unit": "kg", "unit_price": 45.0, "status": "in_stock"}, ...]
    """
    results = []
    for req in items:
        item_name = req["item"]
        requested = req["quantity"]
        inventory_item = get_item(item_name)

        if inventory_item:
            available = inventory_item["quantity"]
            shortage = max(0, requested - available)
            results.append({
                "item": item_name,
                "requested": requested,
                "available": available,
                "shortage": shortage,
                "unit": inventory_item["unit"],
                "unit_price": inventory_item["unit_price"],
                "status": "in_stock" if shortage == 0 else "shortage",
            })
        else:
            results.append({
                "item": item_name,
                "requested": requested,
                "available": 0,
                "shortage": requested,
                "unit": "units",
                "unit_price": 0.0,
                "status": "not_found",
            })

    return results


def deduct_stock(items: list[dict]) -> list[dict]:
    """
    Deduct fulfilled quantities from inventory.
    Only deducts up to available stock (never goes negative).

    Args:
        items: [{"item": "rice", "requested": 10, "available": 50, ...}, ...]

    Returns:
        Updated list with "fulfilled" quantities added.
    """
    updated = []
    with get_db() as conn:
        for item in items:
            fulfilled = min(item["requested"], item["available"])
            if fulfilled > 0:
                conn.execute(
                    "UPDATE inventory SET quantity = quantity - ? WHERE LOWER(item_name) = LOWER(?)",
                    (fulfilled, item["item"]),
                )
            updated.append({**item, "fulfilled": fulfilled})
    return updated


def update_stock(item_name: str, quantity: int) -> dict | None:
    """Update stock quantity for a specific item. Used by the dashboard."""
    with get_db() as conn:
        conn.execute(
            "UPDATE inventory SET quantity = ? WHERE LOWER(item_name) = LOWER(?)",
            (quantity, item_name),
        )
        return get_item(item_name)


def add_item(item_name: str, quantity: int, unit: str = "units",
             unit_price: float = 0.0, reorder_level: int = 10,
             category: str = "general") -> dict:
    """Add a new item to inventory."""
    with get_db() as conn:
        conn.execute(
            """INSERT INTO inventory (item_name, quantity, unit, unit_price, reorder_level, category)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (item_name.lower().strip(), quantity, unit, unit_price, reorder_level, category),
        )
        return get_item(item_name)


def delete_item(item_name: str) -> bool:
    """Remove an item from inventory."""
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM inventory WHERE LOWER(item_name) = LOWER(?)",
            (item_name,),
        )
        return cursor.rowcount > 0


def get_low_stock_items() -> list[dict]:
    """Return items that are at or below their reorder level."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM inventory WHERE quantity <= reorder_level ORDER BY quantity ASC"
        ).fetchall()
        return [dict(row) for row in rows]
