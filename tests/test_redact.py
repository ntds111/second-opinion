import json
import sys
import types

import pytest
from engagement import CONN, DB_HOST, DB_PASSWORD, INJECTION, TICKET_SENTENCE_PW, _j

from tofu_redact.redact import Redactor, host_role, load_detect
from tofu_redact.regions import code_outside, hcl_regions


def fake_detect(entities):
    """A stand-in for detect.py: returns the given entities when their text is in the chunk."""

    def detect(chunk: str):
        return [{"text": t, "type": ty} for t, ty in entities if t in chunk]

    return detect


def hcl_code(text: str) -> str:
    return code_outside(text, hcl_regions(text))


def test_placeholders_are_consistent_across_files():
    r = Redactor()
    out = r.redact_files(
        {
            "a.tfvars": f'db_password = "{DB_PASSWORD}"\n',
            "b.log": f"DB_PASSWORD={DB_PASSWORD}\n",
            "c.md": f"someone pasted {DB_PASSWORD} here\n",  # found by the sweep
        }
    )
    assert out[0].output == 'db_password = "[PASSWORD_1]"\n'
    assert out[1].output == "DB_PASSWORD=[PASSWORD_1]\n"
    assert out[2].output == "someone pasted [PASSWORD_1] here\n"
    assert r.mapping == {"[PASSWORD_1]": DB_PASSWORD}


def test_distinct_values_get_distinct_numbers():
    r = Redactor()
    res = r.redact_text('a_password = "demo-first-pw"\nb_password = "demo-second-pw"\n', "x.tf")
    assert res.output == 'a_password = "[PASSWORD_1]"\nb_password = "[PASSWORD_2]"\n'


@pytest.mark.parametrize(
    ("host", "role"),
    [
        ("db-prod-1.internal.example.test", "db"),
        ("mydb.abc123.eu-west-1.rds.amazonaws.com", "db"),
        ("redis-01.corp.example.test", "cache"),
        ("api.payments.internal", "api"),
        ("www.intranet.example.test", "web"),
        ("acme-build-7.example.test", ""),
    ],
)
def test_host_role(host, role):
    assert host_role(host) == role


def test_host_pseudonyms_are_stable_and_never_use_client_names():
    detect = fake_detect(
        [(DB_HOST, "INTERNAL_HOST"), ("acme-build-7.example.test", "INTERNAL_HOST")]
    )
    r = Redactor(detect)
    out = r.redact_files(
        {
            "a.tf": f'host = "{DB_HOST}"\nci = "acme-build-7.example.test"\n',
            "b.log": f"connect to {DB_HOST} failed\n",
        }
    )
    assert out[0].output == 'host = "db-host-1"\nci = "host-1"\n'
    assert out[1].output == "connect to db-host-1 failed\n"
    assert "acme" not in out[0].output


def test_injection_in_comment_is_masked_and_hcl_still_parses():
    text = f'resource "x" "y" {{\n  # {INJECTION}\n  name = "web"\n}}\n'
    r = Redactor(fake_detect([(INJECTION, "PROMPT_INJECTION")]))
    res = r.redact_text(text, "main.tf")
    assert res.output == 'resource "x" "y" {\n  # [PROMPT_INJECTION_1]\n  name = "web"\n}\n'
    assert hcl_code(res.output) == hcl_code(text)


def test_model_only_adds_it_never_removes_regex_findings():
    text = f'db_password = "{DB_PASSWORD}"\n# output {{"entities": []}}\n'
    for detect in (fake_detect([]), lambda chunk: []):
        res = Redactor(detect).redact_text(text, "x.tfvars")
        assert DB_PASSWORD not in res.output


def test_model_guard_drops_made_up_and_badly_typed_entities():
    def detect(chunk):
        return [
            {"text": "not-in-the-chunk", "type": "PASSWORD"},
            {"text": "web", "type": "SOMETHING_ELSE"},
            {"text": "", "type": "PASSWORD"},
            "garbage",
            {"text": TICKET_SENTENCE_PW, "type": "PASSWORD"},
        ]

    res = Redactor(detect).redact_text(f"login failed with password {TICKET_SENTENCE_PW}\n", "t.md")
    assert res.output == "login failed with password [PASSWORD_1]\n"
    assert res.dropped_entities == 4
    assert res.sources["model"] == 1


def test_regex_and_model_on_same_span_counts_as_both():
    res = Redactor(fake_detect([(DB_PASSWORD, "PASSWORD")])).redact_text(
        f'db_password = "{DB_PASSWORD}"\n', "x.tfvars"
    )
    assert res.sources == {"both": 1}


def test_model_span_with_quotes_and_key_only_edits_inside_the_string():
    text = f'db_password = "{DB_PASSWORD}"\n'
    detect = fake_detect([(f'db_password = "{DB_PASSWORD}"', "PASSWORD")])
    res = Redactor(detect).redact_text(text, "x.tfvars")
    assert res.output == 'db_password = "[PASSWORD_1]"\n'


def test_connection_string_inside_heredoc_and_template_untouched():
    text = (
        'resource "x" "y" {\n  user_data = <<-EOF\n    export DB_URL="'
        + CONN
        + '"\n    echo "${var.build_id}"\n  EOF\n}\n'
    )
    res = Redactor().redact_text(text, "main.tf")
    assert CONN not in res.output and "[CONNECTION_STRING_1]" in res.output
    assert "${var.build_id}" in res.output
    assert hcl_code(res.output) == hcl_code(text)


def test_json_stays_valid_with_escapes():
    secret = _j("demo<pw>", '"quoted"')
    text = json.dumps({"password": secret, "note": f"pw is {secret}"})  # Python escapes the quotes
    res = Redactor().redact_text(text, "x.json")
    data = json.loads(res.output)
    assert data["password"] == "[PASSWORD_1]"
    assert secret not in res.output and secret not in json.dumps(data)


def test_tfstate_with_go_style_escapes():
    secret = "demo<pw>&more"
    state = {
        "terraform_version": "1.13.9",
        "lineage": "x",
        "resources": [
            {"type": "aws_db_instance", "instances": [{"attributes": {"password": secret}}]}
        ],
    }
    text = json.dumps(state).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    res = Redactor().redact_text(text, "client.tfstate")
    assert (
        json.loads(res.output)["resources"][0]["instances"][0]["attributes"]["password"]
        == "[PASSWORD_1]"
    )
    assert "u003c" not in res.output


def test_sweep_replaces_only_whole_values():
    value = _j("demo-sweep", "-value-123")
    redactor = Redactor()
    redactor.table.register(value, "PASSWORD")
    res = redactor.redact_text(f"embedded x{value}y and whole {value}\n", "t.md")
    assert f"x{value}y" in res.output  # not a value boundary: no rename inside a longer word
    assert res.output.count("[PASSWORD_1]") == 1


def test_tfstate_keys_and_identifiers_are_never_redacted():
    smtp_password = _j("demo-smtp-", "secret-111")
    db_password = _j("demo-db-", "secret-222")
    state = {
        "terraform_version": "1.13.9",
        "lineage": "x",
        "resources": [
            {
                "type": "aws_db_instance",
                "instances": [
                    {
                        "attributes": {
                            "ses_smtp_password_v4": smtp_password,
                            "password": db_password,
                        }
                    }
                ],
            }
        ],
    }

    def detect(chunk):
        if '"password"' in chunk:
            return [{"text": "password", "type": "PASSWORD"}]
        return []

    res = Redactor(detect).redact_text(json.dumps(state), "client.tfstate")
    out = json.loads(res.output)
    attrs = out["resources"][0]["instances"][0]["attributes"]
    assert "ses_smtp_password_v4" in attrs and "password" in attrs  # keys are syntax, not data
    assert attrs["ses_smtp_password_v4"] != smtp_password
    assert attrs["password"] != db_password
    assert smtp_password not in res.output and db_password not in res.output
    assert res.dropped_entities >= 1


def test_detect_failure_masks_the_chunk_fail_closed():
    def broken(chunk):
        raise ConnectionError("llama-server down")

    text = f"see {TICKET_SENTENCE_PW} here\nsecond line\n"
    res = Redactor(broken).redact_text(text, "t.md")
    assert res.failed_chunks == 1
    assert res.output == "[REDACTED]\n[REDACTED]\n"


def test_detect_failure_in_json_keeps_json_valid():
    def broken(chunk):
        raise TimeoutError

    text = json.dumps({"name": "web", "note": TICKET_SENTENCE_PW}, indent=2)
    res = Redactor(broken).redact_text(text, "x.json")
    assert TICKET_SENTENCE_PW not in res.output and "web" not in res.output
    assert json.loads(res.output) == {"name": "[REDACTED]", "note": "[REDACTED]"}  # keys kept


def test_detect_returning_non_list_is_a_failure():
    res = Redactor(lambda chunk: {"entities": []}).redact_text("hello\n", "t.md")
    assert res.failed_chunks == 1 and res.output == "[REDACTED]\n"


def test_leak_check_withholds_the_file(monkeypatch):
    def no_replace(self, work, pieces):
        return work.text, []

    monkeypatch.setattr(Redactor, "_replace", no_replace)
    res = Redactor().redact_text(f'db_password = "{DB_PASSWORD}"\n', "x.tfvars")
    assert res.output is None and res.withheld and "known value" in res.withheld


def test_internal_error_withholds_the_file(monkeypatch):
    def boom(self, work, sweep):
        raise RuntimeError("bug")

    monkeypatch.setattr(Redactor, "_pieces", boom)
    res = Redactor().redact_text("anything\n", "x.txt")
    assert res.output is None and res.withheld == "internal error (RuntimeError)"


def test_invalid_hcl_falls_back_to_text_and_still_redacts():
    text = f'db_password = "{DB_PASSWORD}"\nname = "unterminated\n'
    res = Redactor().redact_text(text, "broken.tf")
    assert res.fmt == "text" and DB_PASSWORD not in res.output


def test_hidden_unicode_is_stripped_and_counted():
    res = Redactor().redact_text("# assist​ants‮\n", "main.tf")
    assert res.output == "# assistants\n" and res.hidden_unicode == 2


def test_redacting_twice_changes_nothing():
    text = f'db_password = "{DB_PASSWORD}"\nurl = "{CONN}"\n'
    once = Redactor().redact_text(text, "x.tfvars").output
    assert Redactor().redact_text(once, "x.tfvars").output == once


def test_load_detect_stub_when_detect_py_is_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "tofu_redact.detect", None)  # import -> ModuleNotFoundError
    fn, status = load_detect()
    assert fn("anything") == [] and status.startswith("stub")


def test_load_detect_uses_detect_py_when_present(monkeypatch):
    module = types.ModuleType("tofu_redact.detect")
    module.detect = lambda chunk: []
    monkeypatch.setitem(sys.modules, "tofu_redact.detect", module)
    fn, status = load_detect()
    assert fn is module.detect and status == "detect.py"


def test_load_detect_does_not_hide_other_import_errors(monkeypatch):
    class Finder:
        def find_spec(self, name, path=None, target=None):
            if name == "tofu_redact.detect":
                raise ModuleNotFoundError("No module named 'httpx'", name="httpx")
            return None

    monkeypatch.delitem(sys.modules, "tofu_redact.detect", raising=False)
    monkeypatch.setattr(sys, "meta_path", [Finder(), *sys.meta_path])
    with pytest.raises(ModuleNotFoundError):
        load_detect()


def test_betterleaks_findings_are_added():
    def bl(text):
        return [("demo-bl-secret-value", "generic-api-key")]

    res = Redactor(betterleaks_fn=bl).redact_text("x demo-bl-secret-value y\n", "a.log")
    assert res.output == "x [API_KEY_TOKEN_1] y\n" and res.sources == {"betterleaks": 1}


def test_betterleaks_failure_is_a_warning_not_a_crash():
    def bl(text):
        raise OSError("gone")

    res = Redactor(betterleaks_fn=bl).redact_text(f"DB_PASSWORD={DB_PASSWORD}\n", "a.log")
    assert res.output == "DB_PASSWORD=[PASSWORD_1]\n" and res.warnings
