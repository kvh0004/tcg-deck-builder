
import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import app, db, Expansion

# Read the product information previously downloaded.
PRODUCTS_FILE = PROJECT_ROOT / "scraper" / "sample_products.json"

with open(PRODUCTS_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

products = data.get("items", [])

added = 0
updated = 0

with app.app_context():
    for product in products:
        product_id = str(product["id"])

        expansion = db.session.get(Expansion, product_id)

        if expansion is None:
            expansion = Expansion(id=product_id)
            db.session.add(expansion)
            added += 1
        else:
            updated += 1

        # Update the product information.
        expansion.name = product["name"]
        expansion.slug = product.get("slug")
        expansion.category = product.get("category")
        expansion.category_type = product.get("category_type")
        expansion.category_label = product.get("category_label")
        expansion.release_date = product.get("release_date")
        expansion.year = product.get("year")
        expansion.release_label = product.get("release_label")
        expansion.package_image = product.get("package_image")
        expansion.clan = product.get("clan")

    db.session.commit()

    print("Expansion import complete!")
    print("Products received:", len(products))
    print("New expansions added:", added)
    print("Existing expansions updated:", updated)
    print("Total expansions in database:", db.session.query(Expansion).count())
