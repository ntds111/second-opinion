"""Vonage Verify v2, used by `just check-vonage` and by `tofu_redact.vault.reveal`.

One implementation of the API calls: plain `httpx` (no Vonage SDK), Basic auth from .env.
Never prints the key, the secret or the full phone number.
API: https://developer.vonage.com/en/api/verify.v2
"""

from __future__ import annotations

import os
import sys
from typing import Any

import httpx

API = "https://api.nexmo.com/v2/verify"


def _auth() -> httpx.BasicAuth:
    try:
        key, secret = os.environ["VONAGE_API_KEY"], os.environ["VONAGE_API_SECRET"]
    except KeyError as e:
        raise RuntimeError("VONAGE_API_KEY / VONAGE_API_SECRET are missing from .env") from e
    return httpx.BasicAuth(key, secret)


def call(
    method: str, url: str, body: dict[str, Any] | None = None, *, client: httpx.Client | None = None
) -> tuple[int, dict[str, Any]]:
    """Return (status, JSON body). Network failures come back as status 0, never as an exception."""
    auth = _auth()
    if client is None:
        with httpx.Client(timeout=20.0) as own:
            return _request(own, method, url, body, auth)
    return _request(client, method, url, body, auth)


def _request(
    client: httpx.Client,
    method: str,
    url: str,
    body: dict[str, Any] | None,
    auth: httpx.BasicAuth,
) -> tuple[int, dict[str, Any]]:
    try:
        response = client.request(method, url, json=body, auth=auth)
    except httpx.HTTPError as e:
        return 0, {"detail": f"network error: {type(e).__name__}"}
    try:
        data = response.json() if response.content else {}
    except ValueError:
        data = {}
    return response.status_code, data if isinstance(data, dict) else {}


def normalize_number(raw: str) -> str:
    """E.164 digits only; reject the common leading-zero mistake."""
    to = (raw or "").strip().replace(" ", "").replace("-", "")
    to = to[1:] if to.startswith("+") else to[2:] if to.startswith("00") else to
    if not to.isdigit():
        raise ValueError("phone number must be in E.164 form, e.g. 4915112345678")
    if to.startswith("0"):
        raise ValueError("leading 0: replace it with your country code (Germany: 0151 -> 49151)")
    return to


def start_verify(to: str, *, client: httpx.Client | None = None) -> tuple[int, dict[str, Any]]:
    return call(
        "POST",
        API,
        {"brand": "tofu-redact", "code_length": 6, "workflow": [{"channel": "sms", "to": to}]},
        client=client,
    )


def check_verify(
    request_id: str, code: str, *, client: httpx.Client | None = None
) -> tuple[int, dict[str, Any]]:
    return call("POST", f"{API}/{request_id}", {"code": code}, client=client)


def explain(status: int, data: dict[str, Any]) -> str:
    detail = " ".join(str(x) for x in (data.get("title"), data.get("detail")) if x)
    bad = [p.get("name") for p in data.get("invalid_parameters", []) if isinstance(p, dict)]
    if bad:
        detail += f" Invalid fields: {', '.join(n for n in bad if n)}."
    if status == 0:
        return f"Vonage unreachable. {detail}"
    if status == 401:
        return f"401 unauthorized: check VONAGE_API_KEY / VONAGE_API_SECRET in .env. {detail}"
    if status == 429:
        return f"429 rate limit or spend cap: wait, or ask a human to raise the cap. {detail}"
    return f"HTTP {status}: {detail}"


def main() -> None:
    try:
        to = normalize_number(os.environ["VONAGE_VERIFY_TO"])
    except KeyError:
        sys.exit("VONAGE_VERIFY_TO is missing from .env (see .env.example).")
    except ValueError as e:
        sys.exit(str(e))
    status, data = start_verify(to)
    if status not in (200, 202) or "request_id" not in data:
        sys.exit("Start failed. " + explain(status, data))
    print(f"Code sent by SMS to the number ending in ...{to[-2:]}.")
    code = input("Type the code: ").strip()
    status, data = check_verify(str(data["request_id"]), code)
    if status == 200 and data.get("status") == "completed":
        print("Vonage OK: code verified, access would be GRANTED.")
    else:
        sys.exit("Verification failed, access would be DENIED. " + explain(status, data))


if __name__ == "__main__":
    main()
