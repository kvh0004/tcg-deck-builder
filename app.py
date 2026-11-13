
from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from pathlib import Path
import requests


# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

app = Flask(__name__)

# Store the SQLite database in the project's instance folder.
Path(app.instance_path).mkdir(parents=True, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///tcg_deck_builder.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# Bushiroad API configuration.
BUSHIROAD_API_URL = "https://en.cf-vanguard.com/manage/en-api/cards"

BUSHIROAD_HEADERS = {
    "User-Agent": "TCGDeckBuilderStudentProject/1.0",
    "Referer": "https://en.cf-vanguard.com/cardlist/"
}


# Remember searches already retrieved from Bushiroad.
# This cache lasts until the Flask application restarts.
completed_bushiroad_searches = set()


# ============================================================
# DATABASE MODELS
# ============================================================

class Expansion(db.Model):
    __tablename__ = "expansions"

    # Bushiroad's product ID, such as "194".
    id = db.Column(db.String(50), primary_key=True)

    name = db.Column(db.String(250), nullable=False)
    slug = db.Column(db.String(200))
    category = db.Column(db.Integer)
    category_type = db.Column(db.String(50))
    category_label = db.Column(db.String(100))
    release_date = db.Column(db.String(30))
    year = db.Column(db.String(10))
    release_label = db.Column(db.String(50))
    package_image = db.Column(db.String(300))
    clan = db.Column(db.Text)

    # Cards belonging to this expansion.
    cards = db.relationship("Card", back_populates="expansion")


class Card(db.Model):
    __tablename__ = "cards"

    # Internal database ID.
    id = db.Column(db.Integer, primary_key=True)

    # Bushiroad's original card ID.
    source_id = db.Column(db.Integer, unique=True, index=True)

    # Official card identifier.
    card_number = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        index=True
    )

    # Basic card information.
    card_name = db.Column(db.String(200), nullable=False)
    card_name_kana = db.Column(db.String(200))

    # Card classification.
    card_kind = db.Column(db.String(20))
    rarity = db.Column(db.String(50))

    expansion_id = db.Column(
        db.String(50),
        db.ForeignKey("expansions.id"),
        index=True
    )

    expansion = db.relationship(
        "Expansion",
        back_populates="cards"
    )

    expansion_name = db.Column(db.String(150))

    # Nation, clan, and race information.
    nation = db.Column(db.String(100))
    nation_secondary = db.Column(db.String(100))
    clan = db.Column(db.String(100))
    race = db.Column(db.String(150))

    # Card statistics.
    grade = db.Column(db.Integer)
    power = db.Column(db.Integer)
    shield = db.Column(db.Integer)
    critical = db.Column(db.Integer)

    # Card abilities and triggers.
    skill_icon = db.Column(db.String(200))
    trigger_type = db.Column(db.String(100))
    skill_text = db.Column(db.Text)
    skill_text_html = db.Column(db.Text)

    # Additional card information.
    flavor_text = db.Column(db.Text)
    illustrator = db.Column(db.String(150))
    regulation = db.Column(db.String(20))
    picture = db.Column(db.String(300))

    # Game identifier for future support of other TCGs.
    game = db.Column(
        db.String(50),
        nullable=False,
        default="Cardfight!! Vanguard"
    )

    def __repr__(self):
        return f"<Card {self.card_number}: {self.card_name}>"


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def to_int(value):
    """Convert a value to an integer safely."""

    try:
        return int(value) if value not in (None, "") else None
    except (ValueError, TypeError):
        return None


# ============================================================
# BUSHIROAD CARD IMPORT
# ============================================================

def sync_cards_from_bushiroad(search_term):
    """
    Search every available Bushiroad result page
    and import matching D-regulation cards.

    Returns the number of newly imported cards.
    """

    per_page = 60
    page = 1
    records = []

    # Retrieve all available API pages.
    while True:

        params = {
            "regulation": "D",
            "keyword": search_term,
            "sort": "no",
            "page": page,
            "per_page": per_page
        }

        response = requests.get(
            BUSHIROAD_API_URL,
            params=params,
            headers=BUSHIROAD_HEADERS,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        page_records = data.get("items", [])

        # Stop if the API returns an empty page.
        if not page_records:
            break

        records.extend(page_records)

        # Use the API's total count when available.
        total = to_int(data.get("total"))

        if total is not None and len(records) >= total:
            break

        page += 1

    imported = 0

    # Import or update every returned card.
    for record in records:

        # Only import D-regulation cards.
        if record.get("regulation") != "D":
            continue

        card_number = record.get("card_number")
        card_name = record.get("card_name")

        if not card_number or not card_name:
            continue

        # Look up the expansion.
        expansion_id = record.get("expansion")
        expansion = None

        if expansion_id:
            expansion = db.session.get(
                Expansion,
                str(expansion_id)
            )

        # Check whether this printing already exists.
        card = Card.query.filter_by(
            card_number=card_number
        ).first()

        if card is None:
            card = Card(card_number=card_number)
            db.session.add(card)
            imported += 1

        # Update card information.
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
        card.regulation = record.get("regulation")
        card.picture = record.get("picture")

        card.game = "Cardfight!! Vanguard"

    db.session.commit()

    return imported


# ============================================================
# WEBPAGE ROUTES
# ============================================================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "running",
        "database": "connected"
    })


# ============================================================
# CARD SEARCH
# ============================================================

@app.route("/api/cards")
def search_cards():

    search_term = request.args.get("q", "").strip()

    if not search_term:
        return jsonify({
            "error": "Please provide a card name or card number."
        }), 400

    # Read pagination settings.
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 50))

        if page < 1 or per_page < 1:
            raise ValueError

        # Prevent excessively large responses.
        per_page = min(per_page, 100)

    except ValueError:
        return jsonify({
            "error": "Page and per_page must be positive integers."
        }), 400

    source = "local"

    # Normalize the search term for caching.
    cache_key = search_term.casefold()

    # --------------------------------------------------------
    # 1. Check for an exact card-name or card-number match.
    # --------------------------------------------------------

    exact_cards = Card.query.filter(
        or_(
            Card.card_name.ilike(search_term),
            Card.card_number.ilike(search_term)
        )
    ).order_by(Card.card_name).all()

    if exact_cards:

        # Exact match exists. Use the local database.
        cards_query = Card.query.filter(
            or_(
                Card.card_name.ilike(search_term),
                Card.card_number.ilike(search_term)
            )
        )

    else:

        # ----------------------------------------------------
        # 2. Check whether Bushiroad has already been searched.
        # ----------------------------------------------------

        if cache_key in completed_bushiroad_searches:

            # Results have already been imported.
            # Do not contact Bushiroad again.
            source = "local_cache"

        else:

            # ------------------------------------------------
            # 3. Perform a new Bushiroad lookup.
            # ------------------------------------------------

            try:
                sync_cards_from_bushiroad(search_term)

                # Cache only after a successful lookup.
                completed_bushiroad_searches.add(cache_key)

                source = "bushiroad"

            except requests.RequestException as error:
                db.session.rollback()

                return jsonify({
                    "error": "Unable to contact Bushiroad.",
                    "details": str(error)
                }), 502

            except (ValueError, TypeError):
                db.session.rollback()

                return jsonify({
                    "error": "Bushiroad returned an invalid response."
                }), 502

        # ----------------------------------------------------
        # 4. Retrieve matching records from the database.
        # ----------------------------------------------------

        cards_query = Card.query.filter(
            or_(
                Card.card_name.ilike(f"%{search_term}%"),
                Card.card_number.ilike(f"%{search_term}%")
            )
        )

    cards_query = cards_query.order_by(Card.card_name)

    # Count all matching cards.
    total_count = cards_query.count()

    # Calculate total application pages.
    total_pages = (
        (total_count + per_page - 1) // per_page
        if total_count > 0 else 0
    )

    # Retrieve only the requested page.
    cards = cards_query.offset(
        (page - 1) * per_page
    ).limit(per_page).all()

    # --------------------------------------------------------
    # 5. Prepare card information for the frontend.
    # --------------------------------------------------------

    results = []

    for card in cards:
        results.append({
            "id": card.id,
            "card_number": card.card_number,
            "card_name": card.card_name,
            "nation": card.nation,
            "grade": card.grade,
            "power": card.power,
            "shield": card.shield,
            "critical": card.critical,
            "rarity": card.rarity,
            "skill_text": card.skill_text,
            "picture": card.picture,
            "expansion_name": card.expansion_name
        })

    return jsonify({
        "query": search_term,
        "source": source,
        "count": total_count,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_previous": page > 1,
        "has_next": page < total_pages,
        "cards": results
    })


# ============================================================
# APPLICATION STARTUP
# ============================================================

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)
