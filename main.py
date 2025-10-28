"""Thin shim that re-exports the Cloud Function entrypoint.

This file keeps the original import path (`agents.agent1.main`) and
function name (`process_user_prompt`) for backwards compatibility with
existing deployments. The implementation is delegated to
`agents.agent1.handler.process_user_prompt`.
"""

from .handler import process_user_prompt

# Expose process_user_prompt at module level for Cloud Functions entrypoint.
__all__ = ["process_user_prompt"]