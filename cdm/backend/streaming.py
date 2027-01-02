"""Streamed files whose source is released as soon as the reader goes away."""

from collections.abc import Generator

from anyio import CancelScope
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from starlette.types import Receive, Scope, Send


class FileStream(StreamingResponse):
    def __init__(self, parts: Generator[str], *, name: str, media_type: str) -> None:
        super().__init__(
            parts, media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )
        self._parts = parts

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            with CancelScope(shield=True):
                await run_in_threadpool(self._parts.close)
