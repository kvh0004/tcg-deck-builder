
from flask import Flask, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from pathlib import Path

app = Flask(__name__)

# Store the SQLite database in the project's instance folder.
Path(app.instance_path).mkdir(parents=True, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///tcg_deck_builder.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Expansion(db.Model):
    __tablename__ = "expansions"

    # Bushiroad's product ID, such as "194"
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

    # Cards belonging to this expansion
    cards = db.relationship("Card", back_populates="expansion")



class Card(db.Model):
    __tablename__ = "cards"

    # Internal database ID.
    id = db.Column(db.Integer, primary_key=True)

    # Bushiroad's original card ID.
    source_id = db.Column(db.Integer, unique=True, index=True)

    # Official card identifier. Used for uniqueness and default sorting.
    card_number = db.Column(db.String(50), unique=True, nullable=False, index=True)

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


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "running",
        "database": "connected"
    })


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
