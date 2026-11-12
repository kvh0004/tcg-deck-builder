
import requests
import json

API_URL = "https://en.cf-vanguard.com/manage/en-api/products"

headers = {
    "User-Agent": "TCGDeckBuilderStudentProject/1.0",
    "Referer": "https://en.cf-vanguard.com/cardlist/"
}

response = requests.get(
    API_URL,
    headers=headers,
    timeout=30
)

print("Status:", response.status_code)
response.raise_for_status()

data = response.json()

print("\nResponse fields:", list(data.keys()))
print("Number of products:", len(data.get("items", [])))

print("\nFirst 10 products:")

for product in data.get("items", [])[:10]:
    print(json.dumps(product, indent=4, ensure_ascii=False))

with open(
    "scraper/sample_products.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(data, file, indent=4, ensure_ascii=False)

print("\nSaved to scraper/sample_products.json")
