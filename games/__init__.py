"""Registry for game-specific deck rules. Add a module and register it here for another TCG."""
from .vanguard import validate_standard as validate_vanguard_standard

GAMES = {
    "vanguard": {
        "label": "Cardfight!! Vanguard",
        "formats": ["standard"],
        "format_labels": {"standard": "Standard – Nation Fight"},
        "validators": {"standard": validate_vanguard_standard},
        "nations": ["Dragon Empire", "Dark States", "Brandt Gate", "Keter Sanctuary", "Stoicheia", "Lyrical Monasterio"],
    }
}

def get_game(key):
    return GAMES.get(key)

def available_games():
    return [{"id": key, "label": value["label"], "formats": value["format_labels"], "nations": value.get("nations", [])} for key, value in GAMES.items()]
