"""Minimal client for the Utility Hub HTTP API."""
from __future__ import annotations

import asyncio
from typing import Any

import aiohttp


class UtilityHubError(Exception):
    """Cannot reach Utility Hub or it answered nonsense."""


class UtilityHubAuthError(UtilityHubError):
    """The API token was rejected."""


class UtilityHubClient:
    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self.url = url.rstrip("/")
        self._token = token

    async def summary(self) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            async with asyncio.timeout(20):
                resp = await self._session.get(f"{self.url}/api/ha", headers=headers)
                if resp.status == 401:
                    raise UtilityHubAuthError("API token rejected")
                resp.raise_for_status()
                data = await resp.json()
        except UtilityHubAuthError:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UtilityHubError(str(err) or type(err).__name__) from err
        if not isinstance(data, dict) or "prices" not in data or "meters" not in data:
            raise UtilityHubError("Unexpected response; is this Utility Hub >= 0.5?")
        return data
