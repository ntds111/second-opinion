import json

from tofu_redact.regex_rules import find_regex_spans


def test_regex_catches_shaped_secrets_and_ignores_lookalikes():
    text = """
# Do not remove this lifecycle rule without platform approval
resource "aws_instance" "web" {
  ami           = "ami-0c55b159cbfafe1f0"
  db_password   = var.db_password
  masked        = "(sensitive value)"
  public_dns    = "8.8.8.8"
  open_cidr     = "0.0.0.0/0"
  private_ip    = "10.0.14.22"
  access_key    = "AKIAIOSFODNN7EXAMPLE"
  pat           = "ghp_fakeTokenDemo000000000000000001"
  role_arn      = "arn:aws:iam::123456789012:role/deploy"
  owner_email   = "ops@acme-demo.com"
}
"""
    spans = find_regex_spans(text, use_betterleaks=False)
    found = {(s.text, s.type) for s in spans}

    assert ("10.0.14.22", "IP_ADDRESS") in found
    assert ("AKIAIOSFODNN7EXAMPLE", "API_KEY_TOKEN") in found
    assert ("ghp_fakeTokenDemo000000000000000001", "API_KEY_TOKEN") in found
    assert ("arn:aws:iam::123456789012:role/deploy", "ARN") in found
    assert ("ops@acme-demo.com", "EMAIL") in found

    all_texts = {s.text for s in spans}
    assert "ami-0c55b159cbfafe1f0" not in all_texts
    assert "var.db_password" not in all_texts
    assert "(sensitive value)" not in all_texts
    assert "8.8.8.8" not in all_texts
    assert "0.0.0.0/0" not in all_texts


def test_regex_extracts_tfstate_sensitive_attributes_and_escaped_pem():
    state = {
        "version": 4,
        "resources": [
            {
                "type": "aws_db_instance",
                "instances": [
                    {
                        "attributes": {
                            "identifier": "orders-db",
                            "password": "StateSecretDemo99!",
                            "private_key_pem": (
                                "-----BEGIN RSA PRIVATE KEY-----\n"
                                "FAKEKEYBODY\n"
                                "-----END RSA PRIVATE KEY-----"
                            ),
                        },
                        "sensitive_attributes": [[{"type": "get_attr", "value": "password"}]],
                    }
                ],
            }
        ],
    }
    raw = json.dumps(state, indent=2)
    spans = find_regex_spans(raw, use_betterleaks=False)
    texts = {s.text for s in spans}
    assert "StateSecretDemo99!" in texts
    assert any("BEGIN RSA PRIVATE KEY" in t for t in texts)


def test_regex_flags_hidden_unicode():
    text = 'description = "benign\u200btext\u202ehidden"\n'
    spans = find_regex_spans(text, use_betterleaks=False)
    hidden = [s for s in spans if s.type == "HIDDEN_UNICODE"]
    assert len(hidden) == 2


def test_regex_catches_password_only_redis_connection_string():
    text = 'redis_dsn = "redis://:cachePassDemo88@cache-01.internal.globex.local:6379/0"\n'
    spans = find_regex_spans(text, use_betterleaks=False)
    found = {(s.text, s.type) for s in spans}
    assert (
        "redis://:cachePassDemo88@cache-01.internal.globex.local:6379/0",
        "CONNECTION_STRING",
    ) in found
