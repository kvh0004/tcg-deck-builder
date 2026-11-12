
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import app, db, Card, Expansion

with app.app_context():
    print("DATABASE CHECK")
    print("=" * 40)

    # List database tables.
    inspector = db.inspect(db.engine)
    tables = inspector.get_table_names()

    print("Tables:", tables)

    # Count records.
    print("\nRECORD COUNTS")
    print("-" * 40)
    print("Cards:", Card.query.count())
    print("Expansions:", Expansion.query.count())

    # Check regulation values.
    print("\nCARD REGULATIONS")
    print("-" * 40)

    results = (
        db.session.query(Card.regulation, db.func.count(Card.id))
        .group_by(Card.regulation)
        .all()
    )

    for regulation, count in results:
        print(f"{regulation}: {count}")

    # Show sample cards.
    print("\nSAMPLE CARDS")
    print("-" * 40)

    for card in Card.query.limit(10).all():
        print(
            card.card_number,
            "|",
            card.card_name,
            "| Regulation:",
            card.regulation
        )
