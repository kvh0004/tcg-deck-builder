
from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from pathlib import Path
from datetime import datetime, timezone
import requests
from sqlalchemy import inspect, text
from games import get_game, available_games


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
        default="vanguard"
    )

    def __repr__(self):
        return f"<Card {self.card_number}: {self.card_name}>"


class Deck(db.Model):
    __tablename__ = "decks"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    game = db.Column(db.String(60), nullable=False, default="vanguard")
    game_format = db.Column(db.String(60), nullable=False, default="standard")
    nation = db.Column(db.String(100), nullable=False, default="")
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    cards = db.relationship(
        "DeckCard",
        back_populates="deck",
        cascade="all, delete-orphan"
    )


class DeckCard(db.Model):
    __tablename__ = "deck_cards"

    deck_id = db.Column(
        db.Integer,
        db.ForeignKey("decks.id"),
        primary_key=True
    )
    card_id = db.Column(
        db.Integer,
        db.ForeignKey("cards.id"),
        primary_key=True
    )
    section = db.Column(db.String(20), primary_key=True, nullable=False, default="main")
    quantity = db.Column(db.Integer, nullable=False, default=1)

    deck = db.relationship("Deck", back_populates="cards")
    card = db.relationship("Card")


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def to_int(value):
    """Convert a value to an integer safely."""

    try:
        return int(value) if value not in (None, "") else None
    except (ValueError, TypeError):
        return None


def is_vanguard_generic_card(card):
    """Return True for cards usable in every Vanguard Nation Fight deck.

    Current official rules allow cards with no nation/clan information and
    Cray Elemental cards in any nation. This uses the fields supplied by the
    Bushiroad card API rather than guessing from the card's name.
    """
    nation = (card.nation or "").strip().casefold()
    secondary = (card.nation_secondary or "").strip().casefold()
    clan = (card.clan or "").strip().casefold()

    cray_elemental = (
        nation == "cray elemental"
        or secondary == "cray elemental"
        or clan == "cray elemental"
    )
    has_no_nation_or_clan = not nation and not secondary and not clan
    return cray_elemental or has_no_nation_or_clan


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

        card.game = "vanguard"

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

    # Restrict Vanguard search results to the selected nation plus cards
    # that are explicitly nationless / Cray Elemental (usable by all nations).
    nation_filter = request.args.get("nation", "").strip()
    if nation_filter:
        generic_filter = or_(
            Card.clan.ilike("Cray Elemental"),
            Card.nation.ilike("Cray Elemental"),
            Card.nation_secondary.ilike("Cray Elemental"),
            (
                (Card.nation.is_(None) | (Card.nation == ""))
                & (Card.nation_secondary.is_(None) | (Card.nation_secondary == ""))
                & (Card.clan.is_(None) | (Card.clan == ""))
            )
        )
        cards_query = cards_query.filter(or_(
            Card.nation.ilike(nation_filter),
            Card.nation_secondary.ilike(nation_filter),
            generic_filter
        ))

    cards_query = cards_query.order_by(Card.card_name, Card.card_number)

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
            "nation_secondary": card.nation_secondary,
            "is_generic": is_vanguard_generic_card(card),
            "grade": card.grade,
            "power": card.power,
            "shield": card.shield,
            "critical": card.critical,
            "rarity": card.rarity,
            "skill_icon": card.skill_icon,
            "trigger_type": card.trigger_type,
            "card_kind": card.card_kind,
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
# GAME / FORMAT REGISTRY
# ============================================================

@app.route("/api/games", methods=["GET"])
def get_games():
    return jsonify({"games": available_games()})


# ============================================================
# DECK BUILDER API (GAME-AGNOSTIC STORAGE)
# ============================================================

def serialize_deck_card(deck_card):
    card = deck_card.card
    return {
        "id": card.id,
        "card_number": card.card_number,
        "card_name": card.card_name,
        "nation": card.nation,
        "grade": card.grade,
        "power": card.power,
        "rarity": card.rarity,
        "picture": card.picture,
        "card_kind": card.card_kind,
        "race": card.race,
        "trigger_type": card.trigger_type,
        "skill_icon": card.skill_icon,
        "skill_text": card.skill_text,
        "quantity": deck_card.quantity,
        "section": deck_card.section
    }


def deck_card_count(deck, section=None):
    return sum(
        item.quantity for item in deck.cards
        if section is None or item.section == section
    )


def serialize_deck(deck, include_cards=False):
    result = {
        "id": deck.id,
        "name": deck.name,
        "game": deck.game,
        "format": deck.game_format,
        "nation": deck.nation,
        "card_count": deck_card_count(deck),
        "main_count": deck_card_count(deck, "main"),
        "ride_count": deck_card_count(deck, "ride")
    }
    if include_cards:
        cards = [serialize_deck_card(item) for item in deck.cards]
        result["cards"] = cards
        result["main_cards"] = [c for c in cards if c["section"] == "main"]
        result["ride_cards"] = [c for c in cards if c["section"] == "ride"]
    return result


@app.route("/api/decks", methods=["GET"])
def get_decks():
    decks = Deck.query.order_by(Deck.created_at.desc()).all()
    return jsonify({"decks": [serialize_deck(deck) for deck in decks]})


@app.route("/api/decks", methods=["POST"])
def create_deck():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    game_key = str(data.get("game", "vanguard")).strip().lower()
    format_key = str(data.get("format", "standard")).strip().lower()
    nation = str(data.get("nation", "")).strip()

    if not name:
        return jsonify({"error": "Please enter a deck name."}), 400
    if len(name) > 100:
        return jsonify({"error": "Deck names must be 100 characters or fewer."}), 400

    game = get_game(game_key)
    if game is None:
        return jsonify({"error": "That game is not registered yet."}), 400
    if format_key not in game["formats"]:
        return jsonify({"error": "That format is not supported for this game."}), 400
    if game_key == "vanguard" and format_key == "standard" and not nation:
        return jsonify({"error": "Choose a nation for a Vanguard Standard deck."}), 400

    deck = Deck(name=name, game=game_key, game_format=format_key, nation=nation)
    db.session.add(deck)
    db.session.commit()
    return jsonify({"message": "Deck created.", "deck": serialize_deck(deck)}), 201


@app.route("/api/decks/<int:deck_id>", methods=["PATCH"])
def update_deck(deck_id):
    deck = db.session.get(Deck, deck_id)
    if deck is None:
        return jsonify({"error": "Deck not found."}), 404
    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data.get("name", "")).strip()
        if not name or len(name) > 100:
            return jsonify({"error": "Deck name must be between 1 and 100 characters."}), 400
        deck.name = name
    if "nation" in data:
        new_nation = str(data.get("nation", "")).strip()
        if not new_nation:
            return jsonify({"error": "Please choose a nation."}), 400
        if new_nation.casefold() != (deck.nation or "").casefold():
            existing_cards = list(deck.cards)
            if existing_cards and not data.get("clear_cards", False):
                return jsonify({
                    "error": "Changing the nation requires clearing the cards already in this deck.",
                    "requires_confirmation": True
                }), 409
            if existing_cards:
                for deck_card in existing_cards:
                    db.session.delete(deck_card)
            deck.nation = new_nation
    db.session.commit()
    return jsonify({"message": "Deck settings updated.", "deck": serialize_deck(deck)})


@app.route("/api/decks/<int:deck_id>", methods=["GET"])
def get_deck(deck_id):
    deck = db.session.get(Deck, deck_id)
    if deck is None:
        return jsonify({"error": "Deck not found."}), 404
    return jsonify(serialize_deck(deck, include_cards=True))


@app.route("/api/decks/<int:deck_id>/cards", methods=["POST"])
def add_card_to_deck(deck_id):
    deck = db.session.get(Deck, deck_id)
    if deck is None:
        return jsonify({"error": "Deck not found."}), 404
    data = request.get_json(silent=True) or {}
    try:
        card_id = int(data.get("card_id"))
        quantity = int(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"error": "Card ID and quantity must be integers."}), 400
    section = str(data.get("section", "main")).lower()
    if section not in {"main", "ride"}:
        return jsonify({"error": "Section must be 'main' or 'ride'."}), 400
    if quantity < 1 or quantity > 99:
        return jsonify({"error": "Quantity must be between 1 and 99."}), 400
    card = db.session.get(Card, card_id)
    if card is None:
        return jsonify({"error": "Card not found."}), 404
    if card.game.casefold() not in {deck.game.casefold(), "cardfight!! vanguard" if deck.game == "vanguard" else deck.game.casefold()}:
        return jsonify({"error": "That card belongs to a different game."}), 400

    if deck.game.casefold() == "vanguard":
        if not deck.nation:
            return jsonify({"error": "Choose a deck nation before adding cards."}), 400
        if not is_vanguard_generic_card(card):
            allowed_nations = {
                value.strip().casefold()
                for value in (card.nation, card.nation_secondary)
                if value and value.strip()
            }
            if deck.nation.strip().casefold() not in allowed_nations:
                return jsonify({
                    "error": f"{card.card_name} is not legal in a {deck.nation} nation deck."
                }), 400

    deck_card = db.session.get(DeckCard, (deck_id, card_id, section))
    if deck_card is None:
        deck_card = DeckCard(deck_id=deck_id, card_id=card_id, section=section, quantity=quantity)
        db.session.add(deck_card)
    else:
        if deck_card.quantity + quantity > 99:
            return jsonify({"error": "A card cannot have more than 99 copies in one section."}), 400
        deck_card.quantity += quantity
    db.session.commit()
    return jsonify({"message": f"Added {card.card_name} to the {section} section.", "card": serialize_deck_card(deck_card)})


@app.route("/api/decks/<int:deck_id>/cards/<int:card_id>/<section>", methods=["PATCH"])
def update_deck_card(deck_id, card_id, section):
    if section not in {"main", "ride"}:
        return jsonify({"error": "Invalid deck section."}), 400
    deck_card = db.session.get(DeckCard, (deck_id, card_id, section))
    if deck_card is None:
        return jsonify({"error": "That card is not in this deck section."}), 404
    data = request.get_json(silent=True) or {}
    try:
        quantity = int(data.get("quantity"))
    except (TypeError, ValueError):
        return jsonify({"error": "Quantity must be an integer."}), 400
    if quantity < 1 or quantity > 99:
        return jsonify({"error": "Quantity must be between 1 and 99."}), 400
    deck_card.quantity = quantity
    db.session.commit()
    return jsonify({"message": "Card quantity updated.", "card": serialize_deck_card(deck_card)})


@app.route("/api/decks/<int:deck_id>/cards/<int:card_id>/<section>", methods=["DELETE"])
def remove_deck_card(deck_id, card_id, section):
    if section not in {"main", "ride"}:
        return jsonify({"error": "Invalid deck section."}), 400
    deck_card = db.session.get(DeckCard, (deck_id, card_id, section))
    if deck_card is None:
        return jsonify({"error": "That card is not in this deck section."}), 404
    db.session.delete(deck_card)
    db.session.commit()
    return jsonify({"message": "Card removed from deck."})


@app.route("/api/decks/<int:deck_id>/validate", methods=["GET"])
def validate_deck(deck_id):
    deck = db.session.get(Deck, deck_id)
    if deck is None:
        return jsonify({"error": "Deck not found."}), 404
    game = get_game(deck.game)
    if game is None:
        return jsonify({"error": "No rules module is registered for this game."}), 501
    cards = [
        {**serialize_deck_card(item), "regulation": item.card.regulation,
         "game": item.card.game, "card_name": item.card.card_name}
        for item in deck.cards
    ]
    result = game["validators"].get(deck.game_format, lambda *_: {
        "valid": False, "errors": ["No validator exists for this format."], "warnings": [], "stats": {}
    })(deck, cards)
    return jsonify(result)


@app.route("/api/decks/<int:deck_id>", methods=["DELETE"])
def delete_deck(deck_id):
    deck = db.session.get(Deck, deck_id)
    if deck is None:
        return jsonify({"error": "Deck not found."}), 404
    db.session.delete(deck)
    db.session.commit()
    return jsonify({"message": "Deck deleted."})


# ============================================================
# APPLICATION STARTUP
# ============================================================

def initialize_database():
    """Create new tables and safely migrate the previous deck-card schema."""
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()

    # The previous schema used (deck_id, card_id) as its primary key.
    # Rename it before create_all so the new table can use section as part
    # of its composite key and the same card can appear in both sections.
    legacy_table = False
    if "deck_cards" in tables:
        columns = {column["name"] for column in inspector.get_columns("deck_cards")}
        if "section" not in columns:
            with db.engine.begin() as connection:
                connection.execute(text("ALTER TABLE deck_cards RENAME TO deck_cards_legacy"))
            legacy_table = True

    db.create_all()

    # Add metadata fields to existing decks without deleting user decks.
    deck_columns = {column["name"] for column in inspect(db.engine).get_columns("decks")}
    with db.engine.begin() as connection:
        if "game" not in deck_columns:
            connection.execute(text("ALTER TABLE decks ADD COLUMN game VARCHAR(60) NOT NULL DEFAULT 'vanguard'"))
        if "game_format" not in deck_columns:
            connection.execute(text("ALTER TABLE decks ADD COLUMN game_format VARCHAR(60) NOT NULL DEFAULT 'standard'"))
        if "nation" not in deck_columns:
            connection.execute(text("ALTER TABLE decks ADD COLUMN nation VARCHAR(100) NOT NULL DEFAULT ''"))
        # Normalize the existing card-game label to the registry key.
        connection.execute(text("UPDATE cards SET game = 'vanguard' WHERE lower(game) LIKE '%vanguard%'"))
        if legacy_table:
            connection.execute(text("""
                INSERT INTO deck_cards (deck_id, card_id, section, quantity)
                SELECT deck_id, card_id, 'main', quantity FROM deck_cards_legacy
            """))
            connection.execute(text("DROP TABLE deck_cards_legacy"))
        connection.execute(text("""
            UPDATE decks SET nation = COALESCE((
                SELECT cards.nation FROM deck_cards
                JOIN cards ON cards.id = deck_cards.card_id
                WHERE deck_cards.deck_id = decks.id AND cards.nation IS NOT NULL AND cards.nation != ''
                LIMIT 1
            ), '') WHERE nation = ''
        """))


if __name__ == "__main__":
    with app.app_context():
        initialize_database()
    app.run(debug=True)
