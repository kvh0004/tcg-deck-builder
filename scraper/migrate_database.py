
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import app, db
from sqlalchemy import inspect

with app.app_context():
    inspector = inspect(db.engine)

    # Remove the obsolete table if it exists.
    if "card" in inspector.get_table_names():
        db.session.execute(db.text("DROP TABLE card"))
        db.session.commit()
        print("Removed obsolete 'card' table.")

    # Add the new relationship column if it doesn't exist.
    columns = [
        column["name"]
        for column in inspect(db.engine).get_columns("cards")
    ]

    if "expansion_id" not in columns:
        with db.engine.begin() as connection:
            connection.execute(db.text(
                "ALTER TABLE cards "
                "ADD COLUMN expansion_id VARCHAR(50) "
                "REFERENCES expansions(id)"
            ))
        print("Added expansion_id column.")
    else:
        print("expansion_id column already exists.")

    print("\nMigration complete.")

    # Verify the results.
    inspector = inspect(db.engine)
    print("Tables:", inspector.get_table_names())
    print(
        "Card columns:",
        [column["name"] for column in inspector.get_columns("cards")]
    )

    count = db.session.execute(
        db.text("SELECT COUNT(*) FROM cards")
    ).scalar()

    print("Existing cards preserved:", count)
