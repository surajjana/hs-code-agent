## Overview

This module exposes a single HTTP entrypoint `process_user_prompt(request)` intended for Google Cloud Functions (HTTP-triggered). It accepts a JSON request containing a `prompt` string, forwards a system instruction and the user input to Google's Gemini LLM via the `google.genai` client, and returns the model's JSON output directly to the caller!!

Design goals:
- Keep the module framework-agnostic: it does not import Flask/GCF types, so it can be unit-tested or run in multiple environments.
- Return JSON objects consistently (including errors) rather than raw stack traces or HTML pages.
- Avoid failing at import-time if environment variables are missing; instead return structured errors at runtime.

## Files

- `main.py` — thin compatibility shim that re-exports the original
  `process_user_prompt` entrypoint. Keeps backwards compatibility with
  existing deployments that import `agents.agent1.main`.
- `config.py` — centralises environment and Gemini client construction
  (`GEMINI_API_KEY`) and exposes `client` and `logger` for other modules.
- `llm.py` — LLM orchestration and prompt construction. Contains
  `get_prompt_response(prompt_text)` and the `SYSTEM_INSTRUCTION` used
  to drive the model output.
- `handler.py` — HTTP request parsing / validation and the Cloud
  Function handler `process_user_prompt(request)` which delegates to
  `llm.get_prompt_response`.
- `README.md` — this documentation

## Environment

Environment variable used:

- `GEMINI_API_KEY` (required to make real LLM calls)
  - If this variable is missing the module will not raise on import. Instead calls to `get_prompt_response` will return the JSON object `{"status": "error", "message": "GEMINI_API_KEY not configured"}`.

Note: set `GEMINI_API_KEY` in production for Gemini usage. Local development can proceed without it; the function will return the error object described above.

## Public API

Two main functions:

### get_prompt_response(prompt_text: str) -> JSON-serializable object

- Purpose: Build the system instruction + user prompt, send it to the Gemini model, parse the returned JSON and return the parsed object.
- Inputs:
  - `prompt_text` (str): user-supplied prompt text.
  This package implements an HTTP-triggered Cloud Function entrypoint that
  forwards a user prompt to the Gemini LLM and returns a JSON response.

  The project was refactored into small modules to improve maintainability
  and testability. The original `main.py` entrypoint is retained as a thin
  shim to preserve backwards compatibility.
  - JSON-serializable Python object. On success, expected to contain a `status` key; on errors returns objects like `{"status": "error", ...}`.
- Error modes:
  - Uses `client.models.generate_content` with `model='gemini-2.0-flash-001'` and `response_mime_type='application/json'`.
  - The `SYSTEM_INSTRUCTION` in the module is explicit and requests the model to only output JSON in a specific structured schema (see the "Agent contract & expected schema" section below).
   - `main.py` — thin compatibility shim that re-exports the original
    `process_user_prompt` entrypoint. Keeps backwards compatibility with
    existing deployments that import `agents.agent1.main`.
   - `config.py` — centralises environment and Gemini client construction
    (`GEMINI_API_KEY`) and exposes `client` and `logger` for other modules.
   - `llm.py` — LLM orchestration and prompt construction. Contains
    `get_prompt_response(prompt_text)` and the `SYSTEM_INSTRUCTION` used
    to drive the model output.
   - `handler.py` — HTTP request parsing / validation and the Cloud
    Function handler `process_user_prompt(request)` which delegates to
    `llm.get_prompt_response`.
   - `README.md` — this documentation
- Purpose: Cloud Functions HTTP entrypoint. Accepts a `request` object (GCF/Flask-style) and returns a triple: (body, status_code, headers).
- Expected request body (JSON): `{"prompt": "user input string"}`
- Validation:
- Flow:
  - Normalize the prompt to `str` and call `get_prompt_response(prompt_text)`.
  - Return a 200 response with the JSON result from the LLM (or error object returned by `get_prompt_response`).
- Error handling:
  - Unexpected exceptions return HTTP 500 with a JSON body `{"status": "error", "message": "<exception string>"}` and the server logs the traceback.

## Agent contract & expected schema

  - `trade_direction` ("import" / "export")
  - `hs_code` (string) — if provided
  - `to_country` (string)
  - `from_country` (string)
  - `from_country_code` (2-letter code, string)
  - `preferential_origin` (boolean true/false)
  - `tool` (string) — decision: `hs_code_agent` when product description used, `quad_api` when valid HS code provided
```json
```


```json
{ "status": "error", "error_code": 1002, "message": "This agent is not equipped to handle this request." }
```
## Example requests and responses

Example 1 — Successful product import request (expected LLM output schema simplified):

Request body:

```json
{ "prompt": "I want to import fresh apples from Spain" }
```
Hypothetical LLM JSON response:

```json
{
  "status": "success",
  "trade_direction": "import",
  "product": "fresh apples",
  "from_country": "spain",
  "from_country_code": "es",
  "preferential_origin": false,
  "tool": "hs_code_agent"
}
```

Example 2 — Missing `prompt` in request:

HTTP 400 response body:

```json
{ "status": "error", "error_code": 1002, "message": "Missing 'prompt' in request body" }
```

Example 3 — GEMINI API key missing (local dev):

If `get_prompt_response` is called while `GEMINI_API_KEY` is unset, the return value will be:

```json
{ "status": "error", "message": "GEMINI_API_KEY not configured" }
```

Example 4 — Model returns invalid HS code error (as requested by the system prompt):

```json
{ "status": "error", "error_code": 1001, "message": "Provided HS code is not a valid UK HS code." }
```

## Deployment (Google Cloud Functions — HTTP trigger)

1. Ensure `GEMINI_API_KEY` is available in the runtime environment (set as a secret or env var).
2. Deploy the function with the entrypoint `process_user_prompt`.
   - Example gcloud command (adapt the runtime and paths for your project):

```bash
# Example: adjust runtime and source/package settings
gcloud functions deploy hs-agent-process-prompt \
  --entry-point process_user_prompt \
  --runtime python312 \
  --trigger-http \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY="<your_key_here>"
```

3. The deployed function will accept POST requests with JSON bodies containing `{"prompt": "..."}` and return JSON.

## Troubleshooting

- If you see `{"status": "error", "message": "GEMINI_API_KEY not configured"}` while running on Cloud Functions, confirm the environment variable is set in the deployed function.
- If the model returns non-JSON or parsing fails, the function will log a traceback and return `{"status": "error", "message": "<exception>"}`. Check logs for the full payload the model returned.
  The package was refactored into three small modules. You can still test the
  original entrypoint by importing the shim at `agents.agent1.main` or call
  the lower-level modules directly for more focused tests.

  Minimal example to test `process_user_prompt` locally (no external LLM calls):

  ```python
  
- Retries and timeouts: Consider adding retry/backoff logic and request timeouts around `client.models.generate_content` to handle transient API failures.
- Logging: Current logs provide stack traces on exception. Consider structured logging with correlation IDs for production.

