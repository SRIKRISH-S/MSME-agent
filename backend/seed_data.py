"""
Seed script — populates inventory with realistic MSME/kirana store items.
Run: python seed_data.py
"""

from database import get_db, init_db

SEED_ITEMS = [
    # (item_name, quantity, unit, unit_price, reorder_level, category)
    ("rice", 50, "kg", 45.0, 20, "grains"),
    ("wheat flour", 30, "kg", 38.0, 15, "grains"),
    ("sugar", 15, "kg", 42.0, 10, "grocery"),
    ("tea", 10, "kg", 320.0, 5, "beverages"),
    ("oil", 20, "litre", 140.0, 10, "grocery"),
    ("salt", 40, "kg", 22.0, 15, "grocery"),
    ("milk", 25, "litre", 56.0, 10, "dairy"),
    ("soap", 30, "pieces", 35.0, 15, "personal care"),
    ("dal", 18, "kg", 120.0, 10, "pulses"),
    ("turmeric", 8, "kg", 180.0, 5, "spices"),
    ("red chilli", 6, "kg", 220.0, 5, "spices"),
    ("biscuits", 50, "packets", 20.0, 20, "snacks"),
    ("bread", 12, "packets", 40.0, 8, "bakery"),
    ("eggs", 100, "pieces", 7.0, 30, "dairy"),
    ("butter", 10, "packets", 55.0, 5, "dairy"),
    ("shampoo", 25, "bottles", 120.0, 10, "personal care"),
    ("toothpaste", 20, "tubes", 85.0, 10, "personal care"),
    ("detergent", 15, "kg", 95.0, 8, "household"),
    ("ghee", 8, "kg", 520.0, 5, "dairy"),
    ("coffee", 5, "kg", 450.0, 3, "beverages"),
]


def seed():
    """Insert seed data, skipping items that already exist."""
    init_db()
    with get_db() as conn:
        inserted = 0
        for item in SEED_ITEMS:
            try:
                conn.execute(
                    """INSERT INTO inventory
                       (item_name, quantity, unit, unit_price, reorder_level, category)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    item,
                )
                inserted += 1
            except Exception:
                # Item already exists — skip
                pass
        print(f"[OK] Seeded {inserted} items into inventory ({len(SEED_ITEMS)} total defined)")


if __name__ == "__main__":
    seed()
