"""Request guards: body size, per-client rate limit, busy queue, no-disk multipart parsing."""

from __future__ import annotations

import threading
import time
from collections import deque

from starlette.formparsers import MultiPartParser
from starlette.types import ASGIApp, Receive, Scope, Send

ENVELOPE_OVERHEAD = 256 * 1024  # multipart headers and form fields


def keep_multipart_in_memory(max_bytes: int) -> None:
    """Starlette spools uploads over 1 MB to a temp file. Raise the threshold above the
    maximum allowed upload so the audio never reaches the disk."""
    MultiPartParser.spool_max_size = max_bytes + ENVELOPE_OVERHEAD


class RateLimiter:
    def __init__(self, per_minute: int):
        self.limit = per_minute
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            dq = self._hits.setdefault(key, deque())
            while dq and now - dq[0] > 60:
                dq.popleft()
            if len(dq) >= self.limit:
                return False
            dq.append(now)
            if len(self._hits) > 10000:
                for k in [k for k, v in self._hits.items() if not v]:
                    del self._hits[k]
            return True


class BodySizeLimit:
    """Reject a POST /v1/check whose declared body is too big, before it is read."""

    def __init__(self, app: ASGIApp, max_bytes: int, path: str = "/v1/check"):
        self.app = app
        self.limit = max_bytes + ENVELOPE_OVERHEAD
        self.path = path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] == "POST" and scope["path"] == self.path:
            headers = dict(scope["headers"])
            length = headers.get(b"content-length")
            if length is None or not length.isdigit():
                return await _json_reply(send, 411, "length_required", "أرسل حجم الملف مع الطلب.")
            if int(length) > self.limit:
                return await _json_reply(send, 413, "file_too_large", "الملف أكبر من الحد المسموح.")
        await self.app(scope, receive, send)


async def _json_reply(send: Send, status: int, code: str, message: str) -> None:
    import json

    body = json.dumps({"error": code, "message": message}, ensure_ascii=False).encode("utf-8")
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json; charset=utf-8"),
                            (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})
