
import requests
from bs4 import BeautifulSoup

PAGE_URL = "https://en.cf-vanguard.com/cardlist/cardsearch/"

headers = {
    "User-Agent": "Mozilla/5.0"
}

# Download the official card search page.
response = requests.get(PAGE_URL, headers=headers, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# Find the official JavaScript file.
script_url = None

for script in soup.find_all("script", src=True):
    if "en-cf-vanguard-public.js" in script["src"]:
        script_url = script["src"]
        break

if not script_url:
    print("Could not find the official JavaScript file.")
    raise SystemExit

if script_url.startswith("/"):
    script_url = "https://en.cf-vanguard.com" + script_url
elif not script_url.startswith("http"):
    script_url = "https://en.cf-vanguard.com/" + script_url

print("JavaScript URL:", script_url)

# Download the JavaScript.
js_response = requests.get(script_url, headers=headers, timeout=30)
js_response.raise_for_status()

javascript = js_response.text

# Find references to card image paths.
keywords = ["picture", "cardImage", "image"]

for keyword in keywords:
    print("\n" + "=" * 60)
    print("Searching for:", keyword)

    position = 0
    found = False

    while True:
        position = javascript.lower().find(keyword.lower(), position)

        if position == -1:
            break

        found = True
        print("\n", javascript[max(0, position - 200):position + 300])

        position += len(keyword)

    if not found:
        print("No matches found.")
