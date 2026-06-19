"""
Analytics Module — Provides dashboard KPIs, trends, and business
intelligence from order history and inventory data.
"""

from database import get_db


def get_dashboard_analytics() -> dict:
    """
    Compute comprehensive dashboard analytics from DB data.

    Returns:
        Dict with KPIs, trends, and business metrics.
    """
    with get_db() as conn:
        # --- Order KPIs ---
        total_orders = conn.execute("SELECT COUNT(*) as c FROM orders").fetchone()["c"]

        completed = conn.execute(
            "SELECT COUNT(*) as c FROM orders WHERE status = 'completed'"
        ).fetchone()["c"]

        with_shortages = conn.execute(
            "SELECT COUNT(*) as c FROM orders WHERE status = 'completed_with_shortages'"
        ).fetchone()["c"]

        errors = conn.execute(
            "SELECT COUNT(*) as c FROM orders WHERE status = 'error'"
        ).fetchone()["c"]

        # --- Inventory KPIs ---
        total_items = conn.execute("SELECT COUNT(*) as c FROM inventory").fetchone()["c"]

        total_stock_value = conn.execute(
            "SELECT COALESCE(SUM(quantity * unit_price), 0) as v FROM inventory"
        ).fetchone()["v"]

        low_stock = conn.execute(
            "SELECT COUNT(*) as c FROM inventory WHERE quantity <= reorder_level"
        ).fetchone()["c"]

        out_of_stock = conn.execute(
            "SELECT COUNT(*) as c FROM inventory WHERE quantity = 0"
        ).fetchone()["c"]

        # --- Purchase Request KPIs ---
        total_prs = conn.execute(
            "SELECT COUNT(*) as c FROM purchase_requests"
        ).fetchone()["c"]

        pending_prs = conn.execute(
            "SELECT COUNT(*) as c FROM purchase_requests WHERE status = 'needs_approval'"
        ).fetchone()["c"]

        total_pr_value = conn.execute(
            "SELECT COALESCE(SUM(total_estimated_cost), 0) as v FROM purchase_requests"
        ).fetchone()["v"]

        # --- Recent Order Items breakdown ---
        top_items = conn.execute(
            """SELECT item_name, SUM(requested_qty) as total_requested,
                      SUM(shortage_qty) as total_shortage
               FROM order_items
               GROUP BY item_name
               ORDER BY total_requested DESC
               LIMIT 10"""
        ).fetchall()

        # --- Category-wise inventory ---
        categories = conn.execute(
            """SELECT category, COUNT(*) as item_count,
                      SUM(quantity) as total_qty,
                      SUM(quantity * unit_price) as value
               FROM inventory
               GROUP BY category
               ORDER BY value DESC"""
        ).fetchall()

        # --- Recent orders (last 7) ---
        recent_orders = conn.execute(
            "SELECT id, status, created_at FROM orders ORDER BY created_at DESC LIMIT 7"
        ).fetchall()

    return {
        "orders": {
            "total": total_orders,
            "completed": completed,
            "with_shortages": with_shortages,
            "errors": errors,
            "success_rate": round((completed + with_shortages) / max(total_orders, 1) * 100, 1),
        },
        "inventory": {
            "total_items": total_items,
            "total_stock_value": round(total_stock_value, 2),
            "low_stock_count": low_stock,
            "out_of_stock_count": out_of_stock,
            "health_score": round((1 - low_stock / max(total_items, 1)) * 100, 1),
        },
        "purchase_requests": {
            "total": total_prs,
            "pending_approval": pending_prs,
            "total_value": round(total_pr_value, 2),
        },
        "top_items": [
            {
                "item": row["item_name"],
                "total_requested": row["total_requested"],
                "total_shortage": row["total_shortage"],
            }
            for row in top_items
        ],
        "categories": [
            {
                "category": row["category"],
                "item_count": row["item_count"],
                "total_qty": row["total_qty"],
                "value": round(row["value"], 2),
            }
            for row in categories
        ],
        "recent_orders": [
            {
                "id": row["id"],
                "status": row["status"],
                "created_at": row["created_at"],
            }
            for row in recent_orders
        ],
    }
