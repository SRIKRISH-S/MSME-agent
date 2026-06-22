"""
Agent Orchestrator — Runs the 6-step order processing pipeline
and captures a step-by-step execution trace for the frontend.

Steps:
1. Parse Order (LLM)
2. Check Inventory (DB)
3. Detect Shortages (Logic)
4. Generate Purchase Request (DB + Logic)
5. Update Inventory (DB)
6. Generate Business Summary (LLM)
"""

import time
from database import get_db
from llm_parser import parse_order
from inventory_manager import check_items, deduct_stock
from shortage_detector import detect_shortages
from purchase_request import create_purchase_request
from summary_generator import generate_summary


def _make_step(step_number: int, step_name: str) -> dict:
    """Create a step trace entry."""
    return {
        "step_number": step_number,
        "step_name": step_name,
        "status": "running",
        "duration_ms": 0,
        "result": None,
        "detail": "",
    }


def process_order(order_text: str) -> dict:
    """
    Execute the full 6-step agent pipeline.

    Returns a complete OrderProcessingResponse with step-by-step trace.
    """
    pipeline_start = time.time()
    steps = []
    extracted_items = []
    inventory_check = []
    shortage_report = None
    purchase_req = None
    fulfilled_items = []
    summary_text = ""
    order_id = None
    overall_status = "completed"

    # --- Create order record ---
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO orders (order_text, status) VALUES (?, 'processing')",
            (order_text,),
        )
        order_id = cursor.lastrowid

    # ============================================================
    # STEP 1: Parse Order (LLM)
    # ============================================================
    step1 = _make_step(1, "Parse Order")
    t0 = time.time()
    try:
        extracted_items = parse_order(order_text)
        step1["duration_ms"] = int((time.time() - t0) * 1000)
        if extracted_items:
            step1["status"] = "completed"
            step1["detail"] = f"Extracted {len(extracted_items)} items"
            step1["result"] = {"items": extracted_items}
        else:
            step1["status"] = "completed"
            step1["detail"] = "No items found in order text"
            step1["result"] = {"items": []}
            overall_status = "no_items_found"
    except Exception as e:
        step1["duration_ms"] = int((time.time() - t0) * 1000)
        step1["status"] = "error"
        step1["detail"] = f"LLM parsing failed: {str(e)}"
        overall_status = "error"
    steps.append(step1)

    # Short-circuit if no items found
    if not extracted_items:
        summary_text = "No valid inventory items were found in the order text. Please check the order message and try again."
        with get_db() as conn:
            conn.execute(
                "UPDATE orders SET status = ?, summary = ? WHERE id = ?",
                (overall_status, summary_text, order_id),
            )
        return {
            "order_id": order_id,
            "order_text": order_text,
            "status": overall_status,
            "steps": steps,
            "extracted_items": [],
            "inventory_check": [],
            "shortage_report": None,
            "purchase_request": None,
            "fulfilled_items": [],
            "summary": summary_text,
            "total_duration_ms": int((time.time() - pipeline_start) * 1000),
        }

    # ============================================================
    # STEP 2: Check Inventory
    # ============================================================
    step2 = _make_step(2, "Check Inventory")
    t0 = time.time()
    try:
        inventory_check = check_items(extracted_items)
        step2["duration_ms"] = int((time.time() - t0) * 1000)
        step2["status"] = "completed"
        in_stock = sum(1 for i in inventory_check if i["status"] == "in_stock")
        step2["detail"] = f"{in_stock}/{len(inventory_check)} items fully in stock"
        step2["result"] = {"items": inventory_check}
    except Exception as e:
        step2["duration_ms"] = int((time.time() - t0) * 1000)
        step2["status"] = "error"
        step2["detail"] = f"Inventory check failed: {str(e)}"
        overall_status = "error"
    steps.append(step2)

    # ============================================================
    # STEP 3: Detect Shortages
    # ============================================================
    step3 = _make_step(3, "Detect Shortages")
    t0 = time.time()
    try:
        shortage_report = detect_shortages(inventory_check)
        step3["duration_ms"] = int((time.time() - t0) * 1000)
        step3["status"] = "completed"
        if shortage_report["has_shortages"]:
            step3["detail"] = f"{len(shortage_report['shortage_items'])} items have shortages (₹{shortage_report['total_shortage_cost']} estimated)"
            overall_status = "completed_with_shortages"
        else:
            step3["detail"] = "All items are sufficiently stocked"
        step3["result"] = shortage_report
    except Exception as e:
        step3["duration_ms"] = int((time.time() - t0) * 1000)
        step3["status"] = "error"
        step3["detail"] = f"Shortage detection failed: {str(e)}"
        overall_status = "error"
    steps.append(step3)

    # ============================================================
    # STEP 4: Generate Purchase Request (if shortages exist)
    # ============================================================
    step4 = _make_step(4, "Generate Purchase Request")
    t0 = time.time()
    if shortage_report and shortage_report["has_shortages"]:
        try:
            purchase_req = create_purchase_request(order_id, shortage_report)
            step4["duration_ms"] = int((time.time() - t0) * 1000)
            step4["status"] = "completed"
            step4["detail"] = f"PR #{purchase_req['pr_id']} created — ₹{purchase_req['total_estimated_cost']} total"
            step4["result"] = purchase_req
        except Exception as e:
            step4["duration_ms"] = int((time.time() - t0) * 1000)
            step4["status"] = "error"
            step4["detail"] = f"PR generation failed: {str(e)}"
    else:
        step4["duration_ms"] = int((time.time() - t0) * 1000)
        step4["status"] = "skipped"
        step4["detail"] = "No shortages — purchase request not needed"
    steps.append(step4)

    # ============================================================
    # STEP 5: Update Inventory (deduct fulfilled stock)
    # ============================================================
    step5 = _make_step(5, "Update Inventory")
    t0 = time.time()
    try:
        fulfilled_items = deduct_stock(inventory_check)
        step5["duration_ms"] = int((time.time() - t0) * 1000)
        step5["status"] = "completed"
        total_fulfilled = sum(i.get("fulfilled", 0) for i in fulfilled_items)
        step5["detail"] = f"Deducted {total_fulfilled} units across {len(fulfilled_items)} items"
        step5["result"] = {"items": fulfilled_items}

        # Save order items to DB
        with get_db() as conn:
            for item in fulfilled_items:
                conn.execute(
                    """INSERT INTO order_items
                       (order_id, item_name, requested_qty, available_qty, shortage_qty, status)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        order_id,
                        item["item"],
                        item["requested"],
                        item["available"],
                        item["shortage"],
                        item["status"],
                    ),
                )
    except Exception as e:
        step5["duration_ms"] = int((time.time() - t0) * 1000)
        step5["status"] = "error"
        step5["detail"] = f"Inventory update failed: {str(e)}"
    steps.append(step5)

    # ============================================================
    # STEP 6: Generate Business Summary (LLM)
    # ============================================================
    step6 = _make_step(6, "Generate Summary")
    t0 = time.time()
    try:
        summary_text = generate_summary(
            order_text=order_text,
            extracted_items=extracted_items,
            inventory_results=inventory_check,
            shortage_report=shortage_report or {"has_shortages": False, "shortage_summary": "None"},
            purchase_request=purchase_req,
            fulfilled_items=fulfilled_items,
        )
        step6["duration_ms"] = int((time.time() - t0) * 1000)
        step6["status"] = "completed"
        step6["detail"] = "Business summary generated"
        step6["result"] = {"summary": summary_text}
    except Exception as e:
        step6["duration_ms"] = int((time.time() - t0) * 1000)
        step6["status"] = "warning"
        step6["detail"] = "Rate limited. Fallback summary active."
        step6["result"] = None
        summary_text = shortage_report["shortage_summary"] if shortage_report else "Order processed."
    steps.append(step6)

    # --- Finalize order ---
    with get_db() as conn:
        conn.execute(
            "UPDATE orders SET status = ?, summary = ? WHERE id = ?",
            (overall_status, summary_text, order_id),
        )

    total_duration = int((time.time() - pipeline_start) * 1000)

    return {
        "order_id": order_id,
        "order_text": order_text,
        "status": overall_status,
        "steps": steps,
        "extracted_items": extracted_items,
        "inventory_check": inventory_check,
        "shortage_report": shortage_report,
        "purchase_request": purchase_req,
        "fulfilled_items": fulfilled_items,
        "summary": summary_text,
        "total_duration_ms": total_duration,
    }