
import requests
import json

API_URL = "https://en.cf-vanguard.com/manage/en-api/cards"

headers = {
    "User-Agent": "TCGDeckBuilderStudentProject/1.0",
    "Referer": "https://en.cf-vanguard.com/cardlist/"
}

# Match the website's request format.
params = [
    ("regulation", "D"),
    ("sort", "no"),
    ("page", "1"),
    ("per_page", "3")
]

print("Requesting three Standard cards...")

try:
    response = requests.get(
        API_URL,
        params=params,
        headers=headers,
        timeout=30
    )

    print("\nStatus:", response.status_code)
    print("URL:", response.url)

    response.raise_for_status()

    data = response.json()

    print("\n--- RESPONSE SUMMARY ---")
    print("Total matching cards:", data.get("total"))
    print("Cards returned:", len(data.get("items", [])))
    print("Response fields:", list(data.keys()))

    print("\n--- SAMPLE CARD RECORDS ---")

    for card in data.get("items", []):
        print("\nCard number:", card.get("card_number"))
        print("Card name:", card.get("card_name"))
        print("Available fields:", list(card.keys()))

    # Save the test response for later inspection.
    with open(
        "scraper/sample_cards.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    print("\nSaved response to scraper/sample_cards.json")

except requests.RequestException as error:
    print("Request failed:", error)

except ValueError as error:
    print("Could not parse JSON response:", error)
