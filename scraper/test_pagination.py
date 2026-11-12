
import requests

API_URL = "https://en.cf-vanguard.com/manage/en-api/cards"

HEADERS = {
    "User-Agent": "TCGDeckBuilderStudentProject/1.0",
    "Referer": "https://en.cf-vanguard.com/cardlist/"
}

for page in [1, 79, 80, 81, 82, 100, 120, 134]:
    params = {
        "regulation": "D",
        "sort": "no",
        "page": page,
        "per_page": 100
    }

    response = requests.get(
        API_URL,
        params=params,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()
    data = response.json()

    cards = data.get("items", [])

    print(f"\nPage: {page}")
    print(f"API total: {data.get('total')}")
    print(f"Cards returned: {len(cards)}")

    if cards:
        print("First card:", cards[0].get("card_number"))
        print("Last card:", cards[-1].get("card_number"))
