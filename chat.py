import os
import sys
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

# The system prompt: instructions that shape the model's behaviour.
SYSTEM_PROMPT = (
    "You are a friendly personal assistant helping a beginner programmer. "
    "Keep answers short (max 3 sentences) and clear."
)

# If you run "python chat.py --no-history", we forget everything after each turn.
USE_HISTORY = "--no-history" not in sys.argv

# timeout: give up on one attempt after 30s. attempts=1: turn off the SDK's hidden
# retries, because we handle retrying ourselves below (so we can see and control it).
client = genai.Client(
    http_options=types.HttpOptions(
        timeout=30000,
        retry_options=types.HttpRetryOptions(attempts=1),
    )
)

MAX_ATTEMPTS = 5


def ask_gemini(history):
    """Send the history to Gemini. Retry with growing waits if the SERVER fails."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return client.models.generate_content(
                model=MODEL,
                contents=history,
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            )
        except errors.ServerError as e:  # 5xx = Google's problem, worth retrying
            if attempt == MAX_ATTEMPTS:
                raise
            wait = 2 ** attempt  # 2s, 4s, 8s, 16s
            print(f"  [server error {e.code}, retry {attempt}/{MAX_ATTEMPTS - 1} in {wait}s...]")
            time.sleep(wait)
        # Any other error (like 404 or 400) is OUR mistake, so we let it crash.


# The conversation history: a list of messages, oldest first.
# Each message has a role ("user" or "model") and some text.
history = []

print(f"Model: {MODEL} | history: {'ON' if USE_HISTORY else 'OFF'} | type 'quit' to exit")

while True:
    try:
        user_text = input("\nYou: ").strip()
    except EOFError:  # happens when input runs out (e.g. piped input)
        break
    if user_text.lower() in ("quit", "exit"):
        break
    if not user_text:
        continue

    # 1. Add the user's message to the history
    history.append(types.Content(role="user", parts=[types.Part(text=user_text)]))

    # 2. Send the ENTIRE history (plus the system prompt) to Gemini
    started = time.time()
    response = ask_gemini(history)
    seconds = time.time() - started

    # 3. Add the model's reply to the history, so the next turn can see it
    reply = response.text
    history.append(types.Content(role="model", parts=[types.Part(text=reply)]))

    usage = response.usage_metadata
    print(f"\nAssistant: {reply}")
    print(
        f"  [{seconds:.1f}s | tokens in: {usage.prompt_token_count}, "
        f"out: {usage.candidates_token_count} | messages sent: {len(history) - 1}]"
    )

    # With --no-history we wipe the memory, so every turn is a fresh start
    if not USE_HISTORY:
        history.clear()
