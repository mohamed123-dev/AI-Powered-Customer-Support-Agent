import os
from flask import request, abort


def require_api_key():
    expected = os.getenv("API_KEY")
    if not expected:
        return  # no auth configured
    provided = request.headers.get("X-API-Key") or request.args.get("api_key")
    if provided != expected:
        abort(401)
