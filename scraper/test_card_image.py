
import requests

API_URL = "https://en.cf-vanguard.com/manage/en-api/cards"

headers = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://en.cf-vanguard.com/cardlist/"
}

params = {
    "regulation": "D",
    "keyword": "Shiranui",
    "page": 1,
    "per_page": 60
}

response = requests.get(
    API_URL,
    params=params,
    headers=headers,
    timeout=30
)

response.raise_for_status()

cards = response.json().get("items", [])

if not cards:
    print("No cards returned.")
    raise SystemExit

for card in cards[:5]:
    picture = card.get("picture")

    print("\nCard:", card.get("card_name"))
    print("Card number:", card.get("card_number"))
    print("Picture field:", picture)

    if not picture:
        print("No image available.")
        continue

    if picture.startswith(("http://", "https://", "/")):
        image_url = (
            picture if picture.startswith(("http://", "https://"))
            else "https://en.cf-vanguard.com" + picture
        )
    else:
        image_url = (
            "https://en.cf-vanguard.com/"
            "wordpress/wp-content/images/cardlist/"
            + picture
        )

    image_response = requests.get(
        image_url,
        headers=headers,
        timeout=30
    )

    print("Image URL:", image_url)
    print("Image status:", image_response.status_code)
    print("Content type:", image_response.headers.get("Content-Type"))
