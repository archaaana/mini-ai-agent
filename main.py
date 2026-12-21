import os

from dotenv import load_dotenv
from google import genai

# 1. Read the .env file and put its lines into environment variables
load_dotenv()

# 2. Which model to use. Falls back to a default if GEMINI_MODEL isn't set.
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

# 3. Create the client. It automatically finds GEMINI_API_KEY in the environment.
client = genai.Client()

# 4. Send ONE message and wait for the reply
response = client.models.generate_content(
    model=MODEL,
    contents="In two sentences, what is an AI agent?",
)

# 5. Print the text of the reply
print(response.text)
