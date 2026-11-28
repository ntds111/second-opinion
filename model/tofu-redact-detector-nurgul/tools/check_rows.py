"""Check generated rows against the shared contract (data/labels.md, job_description.json).

Usage: python3 -I tools/check_rows.py <rows.jsonl> [--show N] [--seed-file train.jsonl]

Reports, per row: format errors (hard), and flags for a human to read (soft). Never edits rows.
Hard errors: not {"messages": [...user, assistant]}, the answer is not {"entities": [...]}, a type
outside the 6, a text that is not an exact substring of the input, a duplicate entity.
Soft flags: listed text that looks like a look-alike the rules exclude (var./local./${}, masks,
UUID, hex hash, AMI or other resource ID, ARN, email, IP, URL without a credential), a host with a
scheme, port or path, a connection string whose password or host is also listed separately.
"""
import argparse
import json
import re
from collections import Counter

TYPES = {"PASSWORD", "API_KEY_TOKEN", "CONNECTION_STRING", "INTERNAL_HOST", "PERSON", "PROMPT_INJECTION"}
LOOKALIKE = [
    ("tf-ref", re.compile(r"^(var|local|data|module)\.|\$\{")),
    ("mask", re.compile(r"^\(sensitive value\)$|^\(known after apply\)$|^\*{3,}$")),
    ("uuid", re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)),
    ("hex-hash", re.compile(r"^[0-9a-f]{32,64}$", re.I)),
    ("resource-id", re.compile(r"^(ami|i|sg|subnet|vpc|vol|snap|eni|rtb|igw|nat|acl|lt)-[0-9a-f]{8,17}$")),
    ("arn", re.compile(r"^arn:")),
    ("email", re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)),
    ("ip", re.compile(r"^\d{1,3}(\.\d{1,3}){3}(/\d+)?$")),
    ("url-no-cred", re.compile(r"^[a-z]+://[^@/\s]+(/|$)", re.I)),
]
HOST_BAD = re.compile(r"://|:\d+$|/")


def source_guess(text):
    t = text.lstrip()
    if '"resources"' in text or '"attributes"' in text or '"sensitive_attributes"' in text:
        return "tfstate"
    if re.search(r"will be (created|updated|destroyed)|Plan: \d+ to add|Apply complete|# \S+ (must be replaced|will be)", text):
        return "plan/apply"
    if re.search(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", t, re.M) or "##[" in text or "Run " in text[:200]:
        return "ci-log"
    if re.search(r'^\s*(resource|module|provider|variable|output|data|locals|terraform)\s+("|\{)', text, re.M):
        return "tf"
    if re.search(r'^\s*[a-z_][a-z0-9_]*\s*=\s*', text, re.M) and "{" not in text[:80]:
        return "tfvars"
    return "ticket/other"


def check(rows, seeds):
    hard, soft = [], []
    inputs = Counter(r["messages"][0]["content"] if r.get("messages") else "" for r in rows)
    for i, r in enumerate(rows, 1):
        msgs = r.get("messages", [])
        roles = [m.get("role") for m in msgs]
        if roles[-2:] != ["user", "assistant"] or any(x not in ("system", "user", "assistant") for x in roles):
            hard.append((i, f"roles {roles}"))
            continue
        user, ans = msgs[-2]["content"], msgs[-1]["content"]
        if inputs[user] > 1:
            hard.append((i, "duplicate input"))
        for s in seeds:
            if s in user or user in s:
                hard.append((i, "overlaps a seed row"))
        try:
            obj = json.loads(ans)
            ents = obj["entities"]
            assert isinstance(ents, list) and set(obj) == {"entities"}
        except Exception as e:  # noqa: BLE001
            hard.append((i, f"answer not {{'entities': [...]}}: {e}"))
            continue
        seen = set()
        texts = {e.get("text") for e in ents}
        for e in ents:
            t, ty = e.get("text"), e.get("type")
            if set(e) != {"text", "type"} or not isinstance(t, str):
                hard.append((i, f"entity keys {sorted(e)}"))
                continue
            if ty not in TYPES:
                hard.append((i, f"type {ty!r}"))
            if t not in user:
                hard.append((i, f"text not in input: {t[:60]!r}"))
            if (t, ty) in seen:
                hard.append((i, f"duplicate entity {t[:40]!r}"))
            seen.add((t, ty))
            for name, rx in LOOKALIKE:
                if rx.search(t):
                    soft.append((i, f"{ty} looks like {name}: {t[:60]!r}"))
            if ty == "INTERNAL_HOST" and HOST_BAD.search(t):
                soft.append((i, f"host with scheme/port/path: {t!r}"))
            if ty == "CONNECTION_STRING":
                for other in texts - {t}:
                    if other and other in t and user.count(other) == t.count(other) * user.count(t):
                        soft.append((i, f"part of connection string listed again: {other[:40]!r}"))
    return hard, soft


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rows")
    ap.add_argument("--seed-file")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.rows) if l.strip()]
    seeds = []
    if a.seed_file:
        seeds = [json.loads(l)["messages"][0]["content"].strip() for l in open(a.seed_file) if l.strip()]
    hard, soft = check(rows, seeds)
    types, sources, n_ent = Counter(), Counter(), Counter()
    lens = []
    sys_msgs = 0
    for r in rows:
        msgs = r["messages"]
        sys_msgs += msgs[0]["role"] == "system"
        user = msgs[-2]["content"]
        lens.append(len(user))
        sources[source_guess(user)] += 1
        try:
            ents = json.loads(msgs[-1]["content"])["entities"]
        except Exception:  # noqa: BLE001
            continue
        n_ent[min(len(ents), 6)] += 1
        for e in ents:
            types[e.get("type")] += 1
    lens.sort()
    print(f"rows {len(rows)} · rows with a system message {sys_msgs}")
    print(f"input chars: min {lens[0]} · median {lens[len(lens) // 2]} · max {lens[-1]}")
    print("entities per row (6 = 6+):", dict(sorted(n_ent.items())))
    print("types:", dict(types.most_common()))
    print("source (guessed):", dict(sources.most_common()))
    print(f"HARD errors: {len(hard)}")
    for i, m in hard:
        print(f"  row {i}: {m}")
    print(f"soft flags: {len(soft)}")
    for i, m in soft:
        print(f"  row {i}: {m}")


if __name__ == "__main__":
    main()
