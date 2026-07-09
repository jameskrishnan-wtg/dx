"""DX — a small synchronous inline transformer for an Apache NiFi pipeline.

NiFi POSTs a JSON payload to ``/transform``; DX appends ``_DX`` to every
product's ``ClientCode`` and returns the full modified payload in the same
HTTP response so NiFi can forward it onward to a target API.
"""

from __future__ import annotations

import logging
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.models.schemas import HealthResponse, TransformRequest


logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("dx")

app = FastAPI(title="DX Transformer", version="1.0.0")

# Suffix appended to each ClientCode value.
DX_SUFFIX = "_DX"

# Header NiFi forwards carrying the original request method (GET/POST).
# A GET means the message needs no mapping and is passed through untouched.
METHOD_HEADER = "X-Target-Method"

# Folder holding the single-page transaction-flow UI.
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

# In-memory ring buffer of recent transactions for the UI to display.
MAX_TRANSACTIONS = 50
_transactions: deque[dict[str, Any]] = deque(maxlen=MAX_TRANSACTIONS)
_transaction_counter = 0


@app.middleware("http")
async def request_logger(request: Request, call_next):
    """Log each incoming request with timestamp, method, and path."""
    timestamp = datetime.now(timezone.utc).isoformat()
    logger.info("%s | %s %s", timestamp, request.method, request.url.path)
    return await call_next(request)


def transform_payload(payload: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Append ``_DX`` to every product's ``ClientCode`` (idempotently).

    All other fields, structure, and key order are preserved. Edge cases
    (missing ``Products``, non-list ``Products``, non-dict product, missing or
    non-string ``ClientCode``) are skipped rather than raising.

    Returns the (possibly) modified payload along with a list of the
    ClientCode changes made, for display in the transaction-flow UI.
    """
    changes: list[dict[str, str]] = []

    products = payload.get("Products")
    if not isinstance(products, list):
        return payload, changes

    for product in products:
        if not isinstance(product, dict):
            continue
        client_code = product.get("ClientCode")
        if not isinstance(client_code, str):
            continue
        if not client_code.endswith(DX_SUFFIX):
            new_code = client_code + DX_SUFFIX
            product["ClientCode"] = new_code
            changes.append({"from": client_code, "to": new_code})
        else:
            changes.append({"from": client_code, "to": client_code})

    return payload, changes


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Simple health endpoint for NiFi health checks."""
    return HealthResponse(status="ok", timestamp=datetime.now(timezone.utc).isoformat())


@app.post("/transform", response_model=None)
async def transform(payload: TransformRequest, request: Request) -> dict[str, Any]:
    """Transform ``ClientCode`` values, or pass the payload through untouched.

    NiFi forwards the original request method via the ``X-Target-Method``
    header. When that method is ``GET`` the message needs no mapping and is
    echoed back unchanged; otherwise ``_DX`` is appended to every ClientCode.
    """
    global _transaction_counter

    original_method = request.headers.get(METHOD_HEADER, "POST").upper()
    passthrough = original_method == "GET"

    # Preserve incoming field order and all extra fields.
    incoming = payload.model_dump()
    logger.info("IN  /transform (%s): %s", original_method, incoming)

    if passthrough:
        # No mapping required — return the payload exactly as received.
        modified = payload.model_dump()
        changes: list[dict[str, str]] = []
        logger.info("OUT /transform: pass-through (no mapping)")
    else:
        # Transform a fresh copy so the recorded "before" snapshot stays untouched.
        modified, changes = transform_payload(payload.model_dump())
        logger.info("OUT /transform: %s", modified)

    # Record the transaction for the flow UI.
    _transaction_counter += 1
    _transactions.appendleft(
        {
            "id": _transaction_counter,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "method": original_method,
            "passthrough": passthrough,
            "changes": changes,
            "incoming": incoming,
            "outgoing": modified,
        }
    )

    return modified


@app.get("/transactions")
async def list_transactions() -> dict[str, Any]:
    """Return recent transactions for the transaction-flow UI."""
    return {"count": len(_transactions), "transactions": list(_transactions)}


@app.get("/ui", include_in_schema=False)
async def serve_ui() -> FileResponse:
    """Serve the single-page transaction-flow UI."""
    return FileResponse(STATIC_DIR / "index.html")


# Mount static assets under /static.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
