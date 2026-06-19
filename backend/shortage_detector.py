"""
Shortage Detector — Analyzes inventory check results to identify
shortages and calculate impact.
"""


def detect_shortages(checked_items: list[dict]) -> dict:
    """
    Analyze checked items and produce a shortage report.

    Args:
        checked_items: Output from inventory_manager.check_items()

    Returns:
        {
            "has_shortages": bool,
            "shortage_items": [...],
            "in_stock_items": [...],
            "not_found_items": [...],
            "total_shortage_cost": float,
            "shortage_summary": str
        }
    """
    shortage_items = []
    in_stock_items = []
    not_found_items = []
    total_shortage_cost = 0.0

    for item in checked_items:
        if item["status"] == "not_found":
            not_found_items.append(item)
        elif item["shortage"] > 0:
            shortage_cost = item["shortage"] * item["unit_price"]
            shortage_items.append({
                **item,
                "shortage_cost": shortage_cost,
            })
            total_shortage_cost += shortage_cost
        else:
            in_stock_items.append(item)

    has_shortages = len(shortage_items) > 0

    # Build human-readable summary
    parts = []
    if in_stock_items:
        names = [f"{i['item']} ({i['requested']} {i['unit']})" for i in in_stock_items]
        parts.append(f"✅ In stock: {', '.join(names)}")
    if shortage_items:
        names = [
            f"{i['item']} (need {i['shortage']} more {i['unit']})"
            for i in shortage_items
        ]
        parts.append(f"⚠️ Shortages: {', '.join(names)}")
    if not_found_items:
        names = [i["item"] for i in not_found_items]
        parts.append(f"❌ Not in inventory: {', '.join(names)}")

    shortage_summary = " | ".join(parts) if parts else "No items to analyze."

    return {
        "has_shortages": has_shortages,
        "shortage_items": shortage_items,
        "in_stock_items": in_stock_items,
        "not_found_items": not_found_items,
        "total_shortage_cost": round(total_shortage_cost, 2),
        "shortage_summary": shortage_summary,
    }
