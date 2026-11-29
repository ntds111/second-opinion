"""Check the Vonage Verify v2 connection with a real 2FA round trip.

Run: just check-vonage
Sends a verification code by SMS to VONAGE_VERIFY_TO, asks you to type it, and checks it.
That is the same flow `tofu-redact reveal` will use. Uses Basic auth (API key + secret), which
Verify v2 supports for synchronous calls. Standard library only. Never prints the key, the
secret or the full phone number.
API: https://developer.vonage.com/en/api/verify.v2
"""

import base64
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.nexmo.com/v2/verify"


def call(method: str, url: str, body: dict | None = None) -> tuple[int, dict]:
    token = base64.b64encode(
        f"{os.environ['VONAGE_API_KEY']}:{os.environ['VONAGE_API_SECRET']}".encode()
    ).decode()
    req = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            return e.code, {}


def explain(status: int, data: dict) -> str:
    detail = " ".join(str(x) for x in (data.get("title"), data.get("detail")) if x)
    bad = [p.get("name") for p in data.get("invalid_parameters", []) if isinstance(p, dict)]
    if bad:
        detail += f" Invalid fields: {', '.join(n for n in bad if n)}."
    if status == 401:
        return f"401 unauthorized: check VONAGE_API_KEY / VONAGE_API_SECRET in .env. {detail}"
    if status == 429:
        return f"429 rate limit or spend cap: wait, or ask a human to raise the cap. {detail}"
    return f"HTTP {status}: {detail}"


to = os.environ["VONAGE_VERIFY_TO"].strip().replace(" ", "")
to = to[1:] if to.startswith("+") else to[2:] if to.startswith("00") else to
if not to.isdigit():
    sys.exit("VONAGE_VERIFY_TO must be a phone number in E.164 form, e.g. 4915112345678")
if to.startswith("0"):
    sys.exit(
        "VONAGE_VERIFY_TO starts with 0: replace the leading 0 with your country code "
        "(Germany: 0151... becomes 49151...)."
    )

status, data = call(
    "POST",
    API,
    {
        "brand": "tofu-redact",
        "code_length": 6,
        "workflow": [{"channel": "sms", "to": to}],
    },
)
if status not in (200, 202) or "request_id" not in data:
    sys.exit("Start failed. " + explain(status, data))
print(f"Code sent by SMS to the number ending in ...{to[-2:]}.")

code = input("Type the code: ").strip()
status, data = call("POST", f"{API}/{data['request_id']}", {"code": code})
if status == 200 and data.get("status") == "completed":
    print("Vonage OK: code verified, access would be GRANTED.")
else:
    sys.exit("Verification failed, access would be DENIED. " + explain(status, data))
