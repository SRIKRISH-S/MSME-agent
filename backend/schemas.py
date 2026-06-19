"""
Pydantic models for API request/response validation.
"""

from pydantic import BaseModel, Field
from typing import Optional


# --- Request Models ---

class OrderRequest(BaseModel):
    order_text: str = Field(..., min_length=3, description="Raw order message text")


class InventoryUpdateRequest(BaseModel):
    item_name: str
    quantity: int = Field(..., ge=0)


class InventoryAddRequest(BaseModel):
    item_name: str
    quantity: int = Field(0, ge=0)
    unit: str = "units"
    unit_price: float = 0.0
    reorder_level: int = 10
    category: str = "general"


# --- Response Models ---

class AgentStep(BaseModel):
    step_number: int
    step_name: str
    status: str  # "running", "completed", "skipped", "error"
    duration_ms: int = 0
    result: Optional[dict] = None
    detail: str = ""


class ItemStatus(BaseModel):
    item: str
    requested: int
    available: int
    shortage: int
    unit: str = "units"
    unit_price: float = 0.0
    status: str = "in_stock"
    fulfilled: int = 0
    shortage_cost: float = 0.0


class PurchaseRequestItem(BaseModel):
    item_name: str
    quantity_needed: int
    unit: str
    unit_price: float
    estimated_cost: float


class PurchaseRequestResponse(BaseModel):
    pr_id: int
    order_id: int
    items: list[PurchaseRequestItem]
    total_estimated_cost: float
    needs_approval: bool
    status: str
    created_at: str


class ShortageReport(BaseModel):
    has_shortages: bool
    shortage_items: list[dict]
    in_stock_items: list[dict]
    not_found_items: list[dict]
    total_shortage_cost: float
    shortage_summary: str


class OrderProcessingResponse(BaseModel):
    order_id: int
    order_text: str
    status: str  # "completed", "completed_with_shortages", "no_items_found", "error"
    steps: list[AgentStep]
    extracted_items: list[dict]
    inventory_check: list[dict]
    shortage_report: Optional[dict] = None
    purchase_request: Optional[dict] = None
    fulfilled_items: list[dict]
    summary: str
    total_duration_ms: int = 0


class InventoryItem(BaseModel):
    id: int
    item_name: str
    quantity: int
    unit: str
    unit_price: float
    reorder_level: int
    category: str


class OrderHistoryItem(BaseModel):
    id: int
    order_text: str
    status: str
    summary: Optional[str]
    created_at: str