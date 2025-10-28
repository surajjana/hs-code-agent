"""Configuration and client construction for the Gemini LLM client.

This module centralises environment/config loading and exposes a
`client` variable which may be `None` when `GEMINI_API_KEY` is not set.
Other modules import `client` and `logger` from here to keep a single
place for configuration concerns.
"""

import os
import logging

from google import genai

logger = logging.getLogger(__name__)

# Read API key from environment. We purposely do not raise on import so
# that tests or local inspections can import the package without secrets.
api_key = os.getenv('GEMINI_API_KEY')

if not api_key:
    logger.warning('GEMINI_API_KEY not set; Gemini calls will likely fail')
    client = None
else:
    # Create and expose a genai client for callers.
    client = genai.Client(api_key=api_key)
