
import requests

API_URL = "https://en.cf-vanguard.com/manage/en-api/cards"

headers = {
    "User-Agent": "TCGDeckBuilderStudentProject/1.0",
    "Referer": "https://en.cf-vanguard.com/cardlist/"
}

# Test one newer D-series product and one older G-series product.
expansion_ids = ["194", "99"]

for expansion_id in expansion_ids:
    params = {
        "expansion": expansion_id,
        "regulation": "D",
        "sort": "no",
        "page": 1,
        "per_page": 1
    }

    response = requests.get(
        API_URL,
        params=params,
        headers=headers,
        timeout=30
    )

    print("Expansion:", expansion_id)
    print("HTTP status:", response.status_code)

    response.raise_for_status()
    data = response.json()

    print("Standard cards:", data.get("total"))
    print("-" * 40)
