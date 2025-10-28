"""LLM orchestration utilities.

This module contains the logic that constructs the system instruction and
calls the Gemini client. It exposes `get_prompt_response` maintaining the
original behaviour and error messages.
"""

import json
import logging
from google.genai import types

from .config import client, logger


SYSTEM_INSTRUCTION = """
You are a trade assistant that extracts structured data from trade-related prompts.
If HS code is provided, validate if it is a valid UK/GB HS code.
Add status success to successful responses.

If valid user prompt not provided, then respond with error code 1002 as mentioned below.

If valid HS code not provided, then respond with error code 1001 as mentioned below.

Don't extract anything of error status responses.

Supported types:
- I want to import <product> from <country>
- Help me with compliance requirements for <hs_code>
- import <product> from <country>, same as preferential origin

Extract, convert all extracted data to lower case except boolean:
- trade_direction (import/export)
- product (name or description)
- hs_code (if present)
- to_country
- to_country_code (Generate 2 letter country code for the to_country)
- from_country
- from_country_code (Generate 2 letter country code for the from_country)
- preferential_origin (true/false)
- Decide tool: use 'hs_code_agent' if product/description, 'quad_api' if valid HS code

Only respond with JSON.

If HS code is not valid, respond with:
{ "status": "error", "error_code": 1001, "message": "Provided HS code is not a valid UK HS code." }

If prompt is not supported, respond with:
{ "status": "error", "error_code": 1002, "message": "This agent is not equipped to handle this request." }
"""


def get_prompt_response(prompt_text: str):
    """Create and send the LLM prompt, returning parsed JSON.

    Preserves original external behaviour and error messages.
    """
    if not client:
        return {"status": "error", "message": "GEMINI_API_KEY not configured"}

    prompt = f'{SYSTEM_INSTRUCTION}\n\nUser input: {prompt_text}'

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash-001',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=1.0,
                response_mime_type='application/json',
            )
        )

        return json.loads(response.text)

    except Exception as e:
        logger.exception('Error generating or parsing Gemini response')
        return {"status": "error", "message": str(e)}
