"""
Summary Generator — Uses Google Gemini to produce a clean, professional
business summary of the entire order processing result.
"""

import time
import logging
from google import genai
from google.genai.errors import APIError
from config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)
client = genai.Client(api_key=GEMINI_API_KEY)

SUMMARY_PROMPT = """You are a business report assistant for an Indian MSME/kirana store.

Generate a concise, professional business summary for an order that was just processed.

ORDER DETAILS:
- Original order text: "{order_text}"
- Items extracted: {extracted_items}
- Inventory check results: {inventory_results}
- Shortages detected: {has_shortages}
- Shortage details: {shortage_summary}
- Purchase request generated: {pr_generated}
- Purchase request cost: ₹{pr_cost}
- Items fulfilled (stock deducted): {fulfilled_items}

Write a 3-5 sentence business summary that covers:
1. What was ordered
2. What was fulfilled from current stock
3. Any shortages and the purchase request raised
4. Any recommended actions

Use ₹ for currency. Be professional but concise. Use bullet points where helpful.
Do NOT use markdown code blocks. Just plain text with bullet points (•).
"""


def generate_summary(
    order_text: str,
    extracted_items: list[dict],
    inventory_results: list[dict],
    shortage_report: dict,
    purchase_request: dict | None,
    fulfilled_items: list[dict],
) -> str:
    """
    Generate an LLM-powered business summary of order processing.

    Returns:
        Human-readable summary string
    """
    prompt = SUMMARY_PROMPT.format(
        order_text=order_text,
        extracted_items=str(extracted_items),
        inventory_results=str(inventory_results),
        has_shortages=shortage_report["has_shortages"],
        shortage_summary=shortage_report["shortage_summary"],
        pr_generated="Yes" if purchase_request else "No",
        pr_cost=purchase_request["total_estimated_cost"] if purchase_request else "0",
        fulfilled_items=str(fulfilled_items),
    )

    max_retries = 3
    delay = 1.5
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    system_instruction="You are a concise business report writer for Indian MSME stores.",
                    temperature=0.3,
                    max_output_tokens=400,
                ),
            )
            return response.text.strip()
        except APIError as e:
            if e.code == 429 and attempt < max_retries - 1:
                logger.warning(f"Gemini API rate limited (429) during summary generation. Retrying in {delay}s...")
                time.sleep(delay)
                delay *= 2
            else:
                raise e

    raise APIError("Failed to generate summary after retries")
