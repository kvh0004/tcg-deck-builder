
from dotenv import load_dotenv
from openai import OpenAI

# Load the API key from .env
load_dotenv()

# Initialize OpenAI
client = OpenAI()

try:
    print("Testing OpenAI connection...")

    response = client.responses.create(
        model="gpt-6-luna",
        input="Reply with exactly: API connection successful.",
        max_output_tokens=30
    )

    print("\nOpenAI response:")
    print(response.output_text)

    print("\nConnection successful!")

except Exception as error:
    print("\nOpenAI connection failed:")
    print(error)
