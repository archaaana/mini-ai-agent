"""All Gemini-specific code lives here, so the rest of the project doesn't care
which AI provider is behind it."""

import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
MAX_ATTEMPTS = 5

# timeout: give up on one attempt after 30s. attempts=1: we do our own retrying below.
client = genai.Client(
    http_options=types.HttpOptions(
        timeout=30000,
        retry_options=types.HttpRetryOptions(attempts=1),
    )
)


def ask_gemini(history, system_prompt, tools=None):
    """Send the conversation to Gemini and return its response.

    history       -- list of messages so far (oldest first)
    system_prompt -- instructions that shape the model's behaviour
    tools         -- list of types.Tool describing functions Gemini may request
    """
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        tools=tools,
        # The SDK can run functions for us automatically. We DISABLE that, because
        # we want to write (and understand) the agent loop ourselves.
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return client.models.generate_content(
                model=MODEL, contents=history, config=config
            )
        except errors.ServerError as e:  # 5xx = Google's problem, worth retrying
            if attempt == MAX_ATTEMPTS:
                raise
            wait = 2 ** attempt
            print(f"  [server error {e.code}, retry {attempt}/{MAX_ATTEMPTS - 1} in {wait}s...]")
            time.sleep(wait)
