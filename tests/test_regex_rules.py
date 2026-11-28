import json

import pytest
from engagement import (
    AWS_KEY_ID,
    AWS_SECRET,
    BEARER,
    DB_PASSWORD,
    GITHUB_PAT,
    RANDOM_PASSWORD,
    SMTP_PASSWORD,
    _j,
    tfstate,
)

from tofu_redact.regex_rules import (
    find,
    find_spans,
    strip_hidden_json_escapes,
    strip_hidden_unicode,
    tfstate_spans,
    tfstate_values,
)

# Assembled at runtime so secret scanners don't flag this file.
JWT = _j("eyJ", "hbGciOiJIUzI1NiJ9", ".", "eyJ", "zdWIiOiJkZW1vIn0", ".", "ZmFrZS1zaWduYXR1cmU")
PEM = _j("-----BEGIN RSA ", "PRIVATE KEY-----\nMIIfake\nfake\n-----END RSA ", "PRIVATE KEY-----")
SLACK = _j("xox", "b-", "0000-demo-not-a-token")
GOOGLE = _j("AIza", "Sy", "D" * 33)
STRIPE = _j("sk_", "test_", "FAKEdemo0000000000")


def found(text: str) -> set[tuple[str, str]]:
    return {(text[s.start : s.end], s.type) for s in find_spans(text)}


def test_find_has_the_shared_detect_shape():
    text = f'db_password = "{DB_PASSWORD}"\n'
    results = find(text)
    assert {"text": DB_PASSWORD, "type": "PASSWORD"} in results
    assert all(set(e) == {"text", "type"} for e in results)


@pytest.mark.parametrize(
    ("text", "value", "type_"),
    [
        (f"export AWS_ACCESS_KEY_ID={AWS_KEY_ID}", AWS_KEY_ID, "API_KEY_TOKEN"),
        (f"aws_secret_access_key = {AWS_SECRET}", AWS_SECRET, "API_KEY_TOKEN"),
        (f"token: {GITHUB_PAT}", GITHUB_PAT, "API_KEY_TOKEN"),
        (f"Authorization: Bearer {BEARER}", BEARER, "API_KEY_TOKEN"),
        (f"slack = {SLACK}", SLACK, "API_KEY_TOKEN"),
        (f'key = "{GOOGLE}"', GOOGLE, "API_KEY_TOKEN"),
        (f"STRIPE={STRIPE}", STRIPE, "API_KEY_TOKEN"),
        (f"jwt {JWT} end", JWT, "API_KEY_TOKEN"),
        (f"private_key_pem = <<EOF\n{PEM}\nEOF", PEM, "PRIVATE_KEY"),
        ('db_auth = "Summer2024!"', "Summer2024!", "PASSWORD"),
        ('master_password = "Hunter2Demo"', "Hunter2Demo", "PASSWORD"),
        ('"password": "demo-json-pw"', "demo-json-pw", "PASSWORD"),
        ("DB_PASSWORD=hunter2demo", "hunter2demo", "PASSWORD"),
        ("password: hunter2demo", "hunter2demo", "PASSWORD"),
        ("mysql --password=Hunter2Demo -h db", "Hunter2Demo", "PASSWORD"),
        ('webhook_secret = "whsec-demo-4b3a2c1d"', "whsec-demo-4b3a2c1d", "API_KEY_TOKEN"),
        (
            "url=postgres://admin:demo-pw-1@db-prod-1.internal:5432/app,",
            "postgres://admin:demo-pw-1@db-prod-1.internal:5432/app",
            "CONNECTION_STRING",
        ),
        ("owner jane.doe@example.test wrote", "jane.doe@example.test", "EMAIL"),
        ('cidr = "10.20.0.0/16"', "10.20.0.0", "IP_ADDRESS"),
        ("host 192.168.1.20 down", "192.168.1.20", "IP_ADDRESS"),
        ("ip 172.16.4.5", "172.16.4.5", "IP_ADDRESS"),
        ("arn:aws:iam::123456789012:role/deploy", "123456789012", "AWS_ACCOUNT_ID"),
        ('account_id = "123456789012"', "123456789012", "AWS_ACCOUNT_ID"),
    ],
)
def test_rule_fires(text, value, type_):
    assert (value, type_) in found(text)


@pytest.mark.parametrize(
    "text",
    [
        "password = var.db_password",
        'password = "${var.db_password}"',
        "password = random_password.db.result",
        "+ password = (sensitive value)",
        'password = "(sensitive value)"',
        "password: ********",
        'password = "[PASSWORD_1]"',  # already redacted: idempotent
        "password_length = 16",
        "Error: password authentication failed for user",
        "token = base64encode(var.raw)",
        "secret_name = db-creds",
        'ami = "ami-0abcdef1234567890"',
        'trace = "0b9c2f9e-3c4a-4d1e-9f8a-2a6b7c8d9e0f"',
        "commit 3f786850e387550fdab836ed7e6dc881de23001b",
        "# Do not remove this lifecycle rule without platform approval",
        "uses bearer authentication",
        "public ip 8.8.8.8 and 172.32.0.1",
        "git@github.com:acme-demo/infra.git",
        "https://registry.terraform.io/providers/hashicorp/aws",
        "postgres://admin:${var.pw}@db:5432/app",
        "bypass = true",
    ],
)
def test_hard_negatives_are_not_found(text):
    assert found(text) == set()


def test_strip_hidden_unicode_raw():
    clean, n = strip_hidden_unicode("assist​ants ‮evil‬ \U000e0041\U000e0042 ok")
    assert clean == "assistants evil  ok" and n == 5


def test_strip_hidden_unicode_json_escapes():
    text = json.dumps({"description": "assist​ants"})  # written as ​
    clean, n = strip_hidden_json_escapes(text)
    assert n == 1 and json.loads(clean) == {"description": "assistants"}
    assert strip_hidden_json_escapes(r'{"a": "\\u200b"}') == (r'{"a": "\\u200b"}', 0)


def test_tfstate_values_from_fixture():
    values = tfstate_values(tfstate())
    assert values[DB_PASSWORD] == "PASSWORD"
    assert values[AWS_SECRET] == "API_KEY_TOKEN"
    assert values[SMTP_PASSWORD] == "PASSWORD"
    assert values[RANDOM_PASSWORD] == "PASSWORD"
    assert AWS_KEY_ID not in values  # the key id is found by the AKIA pattern instead
    assert "postgres" not in values and "app" not in values


def test_tfstate_terraform_data_wrapper():
    # Format seen in a real `tofu apply` (OpenTofu 1.13.9) of terraform_data with sensitive() input.
    state = {
        "version": 4,
        "terraform_version": "1.13.9",
        "lineage": "x",
        "outputs": {},
        "resources": [
            {
                "type": "terraform_data",
                "instances": [
                    {
                        "attributes": {
                            "input": {
                                "value": {"password": "demo-wrapped-pw", "username": "demo-admin"},
                                "type": ["object", {"password": "string", "username": "string"}],
                            }
                        },
                        "sensitive_attributes": [
                            [
                                {"type": "get_attr", "value": "input"},
                                {"type": "get_attr", "value": "password"},
                            ]
                        ],
                    }
                ],
            }
        ],
    }
    values = tfstate_values(state)
    assert values == {"demo-wrapped-pw": "PASSWORD"}  # not "string"/"object" from the type


def test_tfstate_unresolvable_path_redacts_deepest_node():
    state = {
        "terraform_version": "1.13.9",
        "resources": [
            {
                "type": "x",
                "instances": [
                    {
                        "attributes": {"settings": {"a": "demo-val-a", "b": "demo-val-b"}},
                        "sensitive_attributes": [
                            [
                                {"type": "get_attr", "value": "settings"},
                                {"type": "get_attr", "value": "missing"},
                            ]
                        ],
                    }
                ],
            }
        ],
    }
    assert set(tfstate_values(state)) == {"demo-val-a", "demo-val-b"}


def test_tfstate_spans_cover_literal_contents():
    text = json.dumps(tfstate(), indent=2)
    spans = tfstate_spans(text)
    values = {text[s.start : s.end] for s in spans}
    assert {DB_PASSWORD, AWS_SECRET, SMTP_PASSWORD, RANDOM_PASSWORD} <= values
    for s in spans:
        assert text[s.start - 1] == '"' and text[s.end] == '"'


def test_not_a_state_gives_nothing():
    assert tfstate_values({"resources": "nope"}) == {}
    assert tfstate_spans('{"password": 1}') == []
    assert tfstate_spans("not json") == []
