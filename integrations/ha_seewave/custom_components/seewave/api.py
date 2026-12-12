"""Tiny async client for the SeeWave HTTP API."""
from __future__ import annotations

import aiohttp


class SeeWaveError(Exception):
    pass


class SeeWaveApi:
    def __init__(self, session: aiohttp.ClientSession, host: str, port: int, token: str | None = None):
        self._s, self._base, self._token = session, f"http://{host}:{port}", token or None

    def _headers(self, post: bool = False) -> dict:
        h = {"X-SeeWave": "1", "Content-Type": "application/json"} if post else {}
        if self._token:
            h["Authorization"] = f"Bearer {self._token}"
        return h

    async def _req(self, method: str, path: str, body: dict | None = None):
        try:
            async with self._s.request(method, self._base + path, json=body if method == "POST" else None,
                                       headers=self._headers(method == "POST"),
                                       timeout=aiohttp.ClientTimeout(total=15)) as r:
                data = await r.json(content_type=None)
                if r.status >= 400:
                    raise SeeWaveError(f"{path}: {r.status} {data.get('error') if isinstance(data, dict) else data}")
                return data
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise SeeWaveError(f"{path}: {exc}") from exc

    async def version(self) -> dict:
        return await self._req("GET", "/api/version")

    async def analysis(self) -> dict:
        return await self._req("GET", "/api/analysis")

    async def start(self, url: str) -> None:
        await self._req("POST", "/api/live/start", {"url": url})

    async def stop(self) -> None:
        await self._req("POST", "/api/live/stop", {})
