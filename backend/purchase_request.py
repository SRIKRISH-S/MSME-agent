"""
Purchase Request Builder — Generates structured purchase requests
from shortage data. Stores in database for audit trail.
"""

import json
from datetime import datetime
from database import get_db
from config import HIGH_VALUE_PR_THRESHOLD


def create_purchase_request(order_id: int, shortage_report: dict) -> dict | None:
    """
    Generate a purchase request from shortage data.

    Args:
        order_id: The order that triggered this PR
        shortage_report: Output from shortage_detector.detect_shortages()

    Returns:
        Purchase request dict, or None if no shortages
    """
    if not shortage_report["has_shortages"]:
        return None

    shortage_items = shortage_report["shortage_items"]

    pr_items = []
    for item in shortage_items:
        pr_items.append({
            "item_name": item["item"],
            "quantity_needed": item["shortage"],
            "unit": item["unit"],
            "unit_price": item["unit_price"],
            "estimated_cost": item["shortage"] * item["unit_price"],
        })

    total_cost = sum(i["estimated_cost"] for i in pr_items)
    needs_approval = total_cost > HIGH_VALUE_PR_THRESHOLD

    # Store in database
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO purchase_requests (order_id, items_json, total_estimated_cost, status)
               VALUES (?, ?, ?, ?)""",
            (
                order_id,
                json.dumps(pr_items),
                round(total_cost, 2),
                "needs_approval" if needs_approval else "auto_approved",
            ),
        )
        pr_id = cursor.lastrowid

    return {
        "pr_id": pr_id,
        "order_id": order_id,
        "items": pr_items,
        "total_estimated_cost": round(total_cost, 2),
        "needs_approval": needs_approval,
        "status": "needs_approval" if needs_approval else "auto_approved",
        "created_at": datetime.now().isoformat(),
    }


def get_purchase_requests(limit: int = 20) -> list[dict]:
    """Fetch recent purchase requests."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM purchase_requests ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        results = []
        for row in rows:
            pr = dict(row)
            pr["items"] = json.loads(pr["items_json"])
            del pr["items_json"]
            results.append(pr)
        return results


def approve_purchase_request(pr_id: int) -> dict | None:
    """Mark a purchase request as approved."""
    with get_db() as conn:
        conn.execute(
            "UPDATE purchase_requests SET status = 'approved' WHERE id = ?",
            (pr_id,),
        )
        row = conn.execute(
            "SELECT * FROM purchase_requests WHERE id = ?", (pr_id,)
        ).fetchone()
        if row:
            pr = dict(row)
            pr["items"] = json.loads(pr["items_json"])
            del pr["items_json"]
            return pr
        return None
