"""
LLM Parser — Uses Google Gemini to extract items and quantities from
natural language order text. Handles Hindi-English mixed, abbreviations,
and messy MSME order formats.
"""

import json
import re
import logging
import time
from google import genai
from google.genai.errors import APIError
from config import GEMINI_API_KEY, GEMINI_MODEL
from database import get_db

logger = logging.getLogger(__name__)

# Configure Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)

EXTRACTION_PROMPT = """You are an order extraction assistant for an Indian MSME/kirana store.

Given a customer order message (which may be in English, Hindi, Hinglish, or mixed),
extract ALL items and their quantities.

RULES:
1. Map informal/Hindi names to standard item names from the inventory list provided.
2. Handle abbreviations and Hindi words:
   "chai patti" → "tea", "atta" → "wheat flour", "cheeni/chini" → "sugar",
   "tel" → "oil", "chawal" → "rice", "doodh/dudh" → "milk", "sabun" → "soap",
   "haldi" → "turmeric", "mirch" → "red chilli", "makhan" → "butter",
   "ande" → "eggs", "dahi" → "curd", "aata" → "wheat flour"
3. Default quantity to 1 if not specified.
4. Ignore greetings, filler words, delivery instructions.
5. Return ONLY a valid JSON array — no markdown, no explanation, no code fences.
6. IMPORTANT: Match items to the closest available inventory item name.

AVAILABLE INVENTORY ITEMS:
{inventory_items}

ORDER MESSAGE:
{order_text}

Return ONLY a JSON array like this (no other text):
[{{"item": "rice", "quantity": 10}}, {{"item": "oil", "quantity": 5}}]

If no items found, return: []
"""


def get_inventory_items() -> list[str]:
    """Fetch current inventory item names for the LLM prompt context."""
    with get_db() as conn:
        rows = conn.execute("SELECT item_name FROM inventory").fetchall()
        return [row["item_name"] for row in rows]


def _clean_llm_response(raw_text: str) -> str:
    """Clean LLM response to extract pure JSON."""
    text = raw_text.strip()

    # Remove markdown code fences (```json ... ``` or ``` ... ```)
    text = re.sub(r'^```(?:json)?\s*\n?', '', text)
    text = re.sub(r'\n?```\s*$', '', text)
    text = text.strip()

    # Try to find a JSON array in the response using bracket matching
    start = text.find('[')
    end = text.rfind(']')
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]

    return text.strip()


def parse_order(order_text: str) -> list[dict]:
    """
    Extract items and quantities from natural language order text using Gemini.

    Args:
        order_text: Raw order message (any language/format)

    Returns:
        List of {"item": str, "quantity": int} dicts
    """
    inventory_items = get_inventory_items()

    prompt = EXTRACTION_PROMPT.format(
        inventory_items=", ".join(inventory_items),
        order_text=order_text,
    )

    max_retries = 3
    delay = 1.5
    raw_text = ""
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    system_instruction="You are a precise JSON extraction assistant. You MUST return ONLY a valid JSON array. No explanation, no markdown fences, no extra text. Just the JSON array.",
                    temperature=0.1,
                    max_output_tokens=500,
                ),
            )
            raw_text = response.text.strip()
            logger.info(f"Raw LLM response: {raw_text}")
            break
        except APIError as e:
            if e.code == 429 and attempt < max_retries - 1:
                logger.warning(f"Gemini API rate limited (429) during order parsing. Retrying in {delay}s...")
                time.sleep(delay)
                delay *= 2
            else:
                logger.error(f"Gemini API call failed: {e}")
                return _fallback_parse(order_text, inventory_items)
        except Exception as e:
            logger.error(f"Gemini API call failed: {e}")
            return _fallback_parse(order_text, inventory_items)

    cleaned = _clean_llm_response(raw_text)
    logger.info(f"Cleaned response: {cleaned}")

    try:
        items = json.loads(cleaned)
        validated = _validate_items(items)
        if validated:
            return validated
    except (json.JSONDecodeError, ValueError, TypeError) as e:
        logger.warning(f"JSON parse failed: {e}. Raw: {raw_text}")

    # If LLM response parsing failed, try fallback
    logger.info("LLM parse failed, trying fallback regex parser")
    return _fallback_parse(order_text, inventory_items)


def _validate_items(items: list) -> list[dict]:
    """Validate and normalize extracted items."""
    if not isinstance(items, list):
        return []

    validated = []
    for item in items:
        if isinstance(item, dict) and "item" in item and "quantity" in item:
            try:
                validated.append({
                    "item": str(item["item"]).lower().strip(),
                    "quantity": max(1, int(float(item["quantity"]))),
                })
            except (ValueError, TypeError):
                continue
    return validated


def _fallback_parse(order_text: str, inventory_items: list[str]) -> list[dict]:
    """
    Regex-based fallback parser for when the LLM fails.
    Handles patterns like '10 kg rice', 'rice 10kg', '10kg rice', etc.
    """
    text = order_text.lower()

    # Hindi-English mapping for common items
    hindi_map = {
        "chawal": "rice", "chaawal": "rice",
        "atta": "wheat flour", "aata": "wheat flour", "gehu": "wheat flour",
        "cheeni": "sugar", "chini": "sugar", "shakkar": "sugar",
        "chai": "tea", "chai patti": "tea",
        "tel": "oil", "sarson ka tel": "oil",
        "namak": "salt",
        "doodh": "milk", "dudh": "milk",
        "sabun": "soap",
        "dal": "dal", "daal": "dal",
        "haldi": "turmeric",
        "lal mirch": "red chilli", "mirch": "red chilli",
        "biscuit": "biscuits",
        "anda": "eggs", "ande": "eggs",
        "makhan": "butter",
        "ghee": "ghee",
        "coffee": "coffee",
        "shampoo": "shampoo",
        "toothpaste": "toothpaste",
        "bread": "bread",
        "detergent": "detergent",
    }

    results = []
    seen = set()

    # Pattern: quantity + unit + item  OR  item + quantity + unit
    patterns = [
        # "10 kg rice", "10kg rice", "10 litre oil"
        r'(\d+)\s*(?:kg|kgs|kilogram|kilograms|litre|litres|liter|liters|l|pcs|pieces|packets|packet|bottles|bottle|tubes|tube)\s+(\w[\w\s]*?)(?:\s*,|\s*aur|\s*and|\s*$)',
        # "rice 10 kg", "rice 10kg"
        r'(\w[\w\s]*?)\s+(\d+)\s*(?:kg|kgs|kilogram|kilograms|litre|litres|liter|liters|l|pcs|pieces|packets|packet|bottles|bottle|tubes|tube)',
        # "10 rice", "10 sugar" (no unit)
        r'(\d+)\s+(\w+)',
    ]

    # Try the first two patterns (more specific)
    for pattern in patterns[:2]:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            groups = match.groups()
            # Determine which group is quantity and which is item
            if groups[0].isdigit():
                qty = int(groups[0])
                item_text = groups[1].strip().rstrip(',').strip()
            else:
                item_text = groups[0].strip().rstrip(',').strip()
                qty = int(groups[1])

            # Map Hindi names
            item_name = hindi_map.get(item_text, item_text)

            # Check if it matches an inventory item
            matched_item = _match_inventory_item(item_name, inventory_items)
            if matched_item and matched_item not in seen:
                seen.add(matched_item)
                results.append({"item": matched_item, "quantity": max(1, qty)})

    return results


def _match_inventory_item(name: str, inventory_items: list[str]) -> str | None:
    """Find the best matching inventory item for a given name."""
    name = name.lower().strip()

    # Exact match
    if name in inventory_items:
        return name

    # Partial match (item name contains the search or vice versa)
    for inv_item in inventory_items:
        if name in inv_item or inv_item in name:
            return inv_item

    return None
