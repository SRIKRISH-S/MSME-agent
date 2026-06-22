"""
MSME Order + Inventory Agent — FastAPI Backend
All API routes for order processing, inventory management, and order history.
"""

import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from config import FRONTEND_URL
from schemas import (
    OrderRequest,
    InventoryUpdateRequest,
    InventoryAddRequest,
)
from agent import process_order
from inventory_manager import (
    get_all_inventory,
    get_item,
    update_stock,
    add_item,
    delete_item,
    get_low_stock_items,
)
from purchase_request import get_purchase_requests, approve_purchase_request
from database import get_db
from analytics import get_dashboard_analytics

# --- App Setup ---
app = FastAPI(
    title="MSME Order + Inventory Agent",
    description="AI-powered order processing and inventory management for Indian MSMEs",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_URL,
        "https://srikrish-s.github.io",
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "null",  # file:// origin
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Health Check
# ============================================================

@app.get("/")
def root():
    return {
        "status": "running",
        "service": "MSME Order + Inventory Agent",
        "version": "1.0.0",
    }


@app.get("/health")
def health_check():
    """Health endpoint for UiPath and monitoring."""
    return {
        "status": "healthy",
        "service": "MSME Order + Inventory Agent",
        "version": "1.0.0",
        "uipath_ready": True,
    }


# ============================================================
# Order Processing (Core Agent Pipeline)
# ============================================================

@app.post("/api/process-order")
def process_order_api(request: OrderRequest):
    """
    Process a natural language order through the 6-step agent pipeline.
    Returns step-by-step execution trace + business results.
    """
    try:
        result = process_order(request.order_text)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent pipeline error: {str(e)}")


# ============================================================
# Inventory Management
# ============================================================

@app.get("/api/inventory")
def get_inventory():
    """Get all inventory items."""
    return {"items": get_all_inventory()}


@app.get("/api/inventory/alerts/low-stock")
def low_stock_alerts():
    """Get items below their reorder level."""
    return {"items": get_low_stock_items()}


@app.get("/api/inventory/{item_name}")
def get_inventory_item(item_name: str):
    """Get a specific inventory item."""
    item = get_item(item_name)
    if not item:
        raise HTTPException(status_code=404, detail=f"Item '{item_name}' not found")
    return item


@app.put("/api/inventory")
def update_inventory_item(request: InventoryUpdateRequest):
    """Update stock quantity for an item."""
    result = update_stock(request.item_name, request.quantity)
    if not result:
        raise HTTPException(status_code=404, detail=f"Item '{request.item_name}' not found")
    return result


@app.post("/api/inventory")
def add_inventory_item(request: InventoryAddRequest):
    """Add a new item to inventory."""
    existing = get_item(request.item_name)
    if existing:
        raise HTTPException(status_code=409, detail=f"Item '{request.item_name}' already exists")
    try:
        result = add_item(
            item_name=request.item_name,
            quantity=request.quantity,
            unit=request.unit,
            unit_price=request.unit_price,
            reorder_level=request.reorder_level,
            category=request.category,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/api/inventory/{item_name}")
def delete_inventory_item(item_name: str):
    """Delete an item from inventory."""
    if not delete_item(item_name):
        raise HTTPException(status_code=404, detail=f"Item '{item_name}' not found")
    return {"deleted": True, "item_name": item_name}




# ============================================================
# Order History
# ============================================================

@app.get("/api/orders")
def get_orders(limit: int = 20):
    """Get recent order history."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return {"orders": [dict(row) for row in rows]}


@app.get("/api/orders/{order_id}")
def get_order_detail(order_id: int):
    """Get full details for a specific order including its items."""
    with get_db() as conn:
        order = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        items = conn.execute(
            "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
        ).fetchall()

        return {
            "order": dict(order),
            "items": [dict(item) for item in items],
        }


@app.get("/api/orders/{order_id}/invoice")
def get_order_invoice(order_id: int):
    """Generate professional invoice data for an order."""
    with get_db() as conn:
        order = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        # Join order_items with inventory to get price and unit
        items = conn.execute(
            """
            SELECT oi.item_name, oi.requested_qty, oi.available_qty, oi.shortage_qty, oi.status,
                   COALESCE(i.unit_price, 0.0) as unit_price,
                   COALESCE(i.unit, 'units') as unit
            FROM order_items oi
            LEFT JOIN inventory i ON oi.item_name = i.item_name
            WHERE oi.order_id = ?
            """,
            (order_id,),
        ).fetchall()

        invoice_items = []
        subtotal = 0.0

        for item in items:
            fulfilled_qty = max(0, item["requested_qty"] - item["shortage_qty"])
            if item["status"] != "not_found" and fulfilled_qty > 0:
                item_total = fulfilled_qty * item["unit_price"]
                subtotal += item_total
                invoice_items.append({
                    "item_name": item["item_name"],
                    "qty": fulfilled_qty,
                    "unit": item["unit"],
                    "unit_price": item["unit_price"],
                    "total": round(item_total, 2)
                })

        # Calculate GST (say 18% - CGST 9% + SGST 9%)
        cgst = round(subtotal * 0.09, 2)
        sgst = round(subtotal * 0.09, 2)
        grand_total = round(subtotal + cgst + sgst, 2)

        return {
            "invoice_number": f"INV-2026-{order_id:04d}",
            "order_id": order_id,
            "created_at": order["created_at"],
            "items": invoice_items,
            "subtotal": round(subtotal, 2),
            "cgst": cgst,
            "sgst": sgst,
            "grand_total": grand_total,
            "status": order["status"],
            "order_text": order["order_text"]
        }



# ============================================================
# Purchase Requests
# ============================================================

@app.get("/api/purchase-requests")
def get_prs(limit: int = 20):
    """Get recent purchase requests."""
    return {"purchase_requests": get_purchase_requests(limit)}


@app.put("/api/purchase-requests/{pr_id}/approve")
def approve_pr(pr_id: int):
    """Approve a pending purchase request."""
    result = approve_purchase_request(pr_id)
    if not result:
        raise HTTPException(status_code=404, detail="Purchase request not found")
    return result


# ============================================================
# Analytics Dashboard
# ============================================================

@app.get("/api/analytics")
def analytics_dashboard():
    """Get comprehensive dashboard analytics and KPIs."""
    try:
        return get_dashboard_analytics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analytics error: {str(e)}")


# ============================================================
# Demo / Sample Data
# ============================================================

SAMPLE_ORDERS = [
    {
        "id": 1,
        "label": "Simple Order (English)",
        "text": "I need 10 kg rice, 5 litres oil, and 2 kg sugar please",
    },
    {
        "id": 2,
        "label": "Shortage Trigger",
        "text": "Please send 100 kg rice, 50 kg sugar, 20 kg tea, and 15 kg ghee urgently",
    },
    {
        "id": 3,
        "label": "Hindi-English Mixed",
        "text": "Bhai 15 kg atta, 10 litre tel, aur 5 kg cheeni bhej do jaldi",
    },
    {
        "id": 4,
        "label": "WhatsApp Style",
        "text": "hello bhaiya.. mujhe 8kg dal chahiye, 3kg haldi, 12 sabun, aur 20 packet biscuit. delivery kal subah tak kar dena",
    },
    {
        "id": 5,
        "label": "Bulk Order",
        "text": "Need the following for the shop: rice 25kg, wheat flour 20kg, oil 15L, sugar 10kg, salt 8kg, tea 5kg, dal 10kg, soap 20pcs, eggs 50pcs, milk 10L",
    },
]


@app.get("/api/sample-orders")
def get_sample_orders():
    """Get pre-built demo order messages for quick testing."""
    return {"samples": SAMPLE_ORDERS}


# ============================================================
# UiPath Integration Endpoint
# ============================================================

@app.post("/api/uipath/process-order")
def uipath_process_order(request: OrderRequest):
    """
    UiPath-optimized endpoint that returns a flat, automation-friendly
    response with decision fields for robot decision-making.
    """
    try:
        result = process_order(request.order_text)

        # Compute scores for UiPath decision logic
        items = result.get("inventory_check", [])
        total = len(items) or 1
        found = sum(1 for i in items if i["status"] != "not_found")
        shortage_count = sum(1 for i in items if i.get("shortage", 0) > 0)
        shortage_cost = result.get("shortage_report", {}).get("total_shortage_cost", 0) if result.get("shortage_report") else 0

        confidence = round((found / total) * 100)
        priority = min(100, round((shortage_count / total) * 60 + min(shortage_cost / 200, 40))) if shortage_count > 0 else 10

        if priority > 50:
            reorder = "URGENT"
        elif priority > 25:
            reorder = "RECOMMENDED"
        else:
            reorder = "NOT_NEEDED"

        pr = result.get("purchase_request")
        approval_required = pr["needs_approval"] if pr else False

        return {
            "order_id": result["order_id"],
            "status": result["status"],
            "items_parsed": total,
            "items_in_stock": found - shortage_count,
            "items_shortage": shortage_count,
            "confidence_score": confidence,
            "priority_score": priority,
            "reorder_recommendation": reorder,
            "decision": "APPROVE" if not approval_required else "NEEDS_HUMAN_REVIEW",
            "approval_required": approval_required,
            "shortage_cost": shortage_cost,
            "purchase_request_id": pr["pr_id"] if pr else None,
            "purchase_request_total": pr["total_estimated_cost"] if pr else 0,
            "summary": result["summary"],
            "shortage_items": [
                {"item": i["item"], "shortage": i["shortage"], "unit": i["unit"]}
                for i in items if i.get("shortage", 0) > 0
            ],
            "pipeline_duration_ms": result["total_duration_ms"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"UiPath pipeline error: {str(e)}")