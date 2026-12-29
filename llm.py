"""All Gemini-specific code lives here, so the rest of the project doesn't care
which AI provider is behind it."""

import os
import random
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
        except Exception as e:
            if not _worth_retrying(e) or attempt == MAX_ATTEMPTS:
                raise
            wait = 2 ** attempt + random.random()  # a little randomness avoids retrying in lockstep
            print(f"  [{type(e).__name__}, retry {attempt}/{MAX_ATTEMPTS - 1} in {wait:.1f}s...]")
            time.sleep(wait)


# 429 = "too many requests" (common on the free tier), 5xx = Google's servers had a problem.
RETRY_CODES = {429, 500, 502, 503, 504}


# Network hiccups: Gemini took longer than 30s, or the connection failed.
# We check the error's class NAMES because Google's library has used two different
# HTTP libraries over time (httpx, then httpx2), and both use these names.
NETWORK_ERRORS = {"TimeoutException", "ConnectError"}


def _worth_retrying(error):
    """Errors that may go away if we simply wait and try again."""
    if any(cls.__name__ in NETWORK_ERRORS for cls in type(error).__mro__):
        return True
    return isinstance(error, errors.APIError) and error.code in RETRY_CODES
