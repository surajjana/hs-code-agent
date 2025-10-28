"""HTTP request handling for the agent.

This module contains `process_user_prompt` which is the Cloud Function
entrypoint. It handles parsing the incoming request, basic validation,
and delegates to the LLM orchestration in `llm.get_prompt_response`.
"""

import json
import logging

from .llm import get_prompt_response

logger = logging.getLogger(__name__)


def process_user_prompt(request):
    """Cloud Function HTTP entrypoint.

    Expected input (JSON body): { "prompt": "user input string" }

    Returns an HTTP-compatible tuple (body, status_code, headers).
    """
    # Define CORS headers
    cors_headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization',
        'Access-Control-Max-Age': '3600'
    }
    
    # Handle preflight OPTIONS request
    if request.method == 'OPTIONS':
        return ('', 204, cors_headers)
    
    try:
        data = None
        try:
            data = request.get_json(silent=True)
        except Exception:
            try:
                raw = request.data
                if raw:
                    data = json.loads(raw)
            except Exception:
                data = None

        if not data or 'prompt' not in data:
            body = json.dumps({"status": "error", "error_code": 1002, "message": "Missing 'prompt' in request body"})
            headers = {'Content-Type': 'application/json'}
            headers.update(cors_headers)
            return (body, 400, headers)

        prompt_text = str(data['prompt']).strip()

        result = get_prompt_response(prompt_text)

        headers = {'Content-Type': 'application/json'}
        headers.update(cors_headers)
        return (json.dumps(result), 200, headers)

    except Exception as exc:
        logger.exception('Unhandled error in Cloud Function')
        headers = {'Content-Type': 'application/json'}
        headers.update(cors_headers)
        return (json.dumps({"status": "error", "message": str(exc)}), 500, headers)
