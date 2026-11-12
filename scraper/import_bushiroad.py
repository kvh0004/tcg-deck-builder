
import requests
import time
import sys

from pathlib import Path

# Add the project root directory to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import app, db, Card, Expansion


API_URL = "https://en.cf-vanguard.com/manage/en-api/cards"

HEADERS = {
    "User-Agent": "TCGDeckBuilderStudentProject/1.0",
    "Referer": "https://en.cf-vanguard.com/cardlist/"
}

# Import settings
PER_PAGE = 60
MAX_CARDS = 13384

def to_int(value):
    """Convert a value to an integer, or None if empty/invalid."""
    if value is None or value == "":
        return None

    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def import_cards():
    page = 1
    added = 0
    updated = 0
    skipped = 0
    processed = 0
    total = None

    with app.app_context():
        while processed < MAX_CARDS and (
            total is None or (page - 1) * PER_PAGE < total
        ):
            remaining = MAX_CARDS - processed

            params = {
                "regulation": "D",
                "sort": "no",
                "page": page,
                "per_page": min(PER_PAGE, remaining)
            }

            print(f"Requesting page {page}...")

            response = requests.get(
                API_URL,
                params=params,
                headers=HEADERS,
                timeout=30
            )

            response.raise_for_status()
            data = response.json()

            if total is None:
                total = data.get("total", 0)
                print(f"Cards reported by API: {total}")

            cards = data.get("items", [])

            if not cards:
                print("No more cards returned.")
                break

            for record in cards:
                if record.get("regulation") != "D":
                    skipped += 1
                    continue

                card_number = record.get("card_number")
                card_name = record.get("card_name")

                if not card_number or not card_name:
                    skipped += 1
                    print("Skipping record with missing card number or name.")
                    continue

                # Look up the expansion BEFORE adding a new card.
                expansion_id = record.get("expansion")
                expansion = None

                if expansion_id:
                    expansion = db.session.get(
                        Expansion,
                        str(expansion_id)
                    )

                # Find an existing printing or create a new one.
                card = Card.query.filter_by(
                    card_number=card_number
                ).first()

                if card is None:
                    card = Card(card_number=card_number)
                    db.session.add(card)
                    added += 1
                else:
                    updated += 1

                # Save card information.
                card.source_id = to_int(record.get("id"))
                card.card_name = card_name
                card.card_name_kana = record.get("card_name_kana")
                card.card_kind = record.get("card_kind")
                card.rarity = record.get("rare")

                card.expansion_id = (
                    str(expansion_id) if expansion is not None else None
                )

                card.expansion_name = record.get("expansion_name")
                card.nation = record.get("country")
                card.nation_secondary = record.get("country2")
                card.clan = record.get("clan")
                card.race = record.get("tribe")
                card.grade = to_int(record.get("grade"))
                card.power = to_int(record.get("power"))
                card.shield = to_int(record.get("shield"))
                card.critical = to_int(record.get("critical"))
                card.skill_icon = record.get("skill_icon")
                card.trigger_type = record.get("card_trigger")
                card.skill_text = record.get("text")
                card.skill_text_html = record.get("text_html")
                card.flavor_text = record.get("flavor")
                card.illustrator = record.get("illustrator")
                card.regulation = "D"
                card.picture = record.get("picture")
                card.game = "Cardfight!! Vanguard"

                processed += 1

                print(
                    f"Processed {processed}/{MAX_CARDS}: "
                    f"{card_number} - {card.card_name}"
                )

            db.session.commit()

            print(
                f"\nPage {page} complete. "
                f"Added: {added}, Updated: {updated}, "
                f"Skipped: {skipped}\n"
            )

            page += 1
            time.sleep(0.5)

        print("=" * 45)
        print("IMPORT SUMMARY")
        print("=" * 45)
        print(f"Cards reported by API: {total}")
        print(f"Cards processed: {processed}")
        print(f"New cards added: {added}")
        print(f"Existing cards updated: {updated}")
        print(f"Records skipped: {skipped}")
        print(f"Cards currently in database: {Card.query.count()}")
        print(
            "D-regulation cards in database:",
            Card.query.filter_by(regulation="D").count()
        )


if __name__ == "__main__":
    import_cards()
