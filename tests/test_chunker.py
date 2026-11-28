from pathlib import Path

from tofu_redact.chunker import chunk_file, chunk_text, infer_source_type


def test_chunk_text_round_trip_preserves_verbatim_content():
    lines = [f'variable "v_{i}" {{ default = "val-{i}" }}\n' for i in range(95)]
    text = "".join(lines)
    chunks = chunk_text(text, file="main.tf", max_lines=40, max_chars=1500)

    assert len(chunks) >= 3
    assert "".join(c.text for c in chunks) == text
    assert chunks[0].start_line == 1
    assert chunks[0].end_line <= 40
    assert all(c.source == "hcl" for c in chunks)


def test_chunk_text_keeps_pem_block_together():
    prefix = "".join(f"# comment {i}\n" for i in range(38))
    pem = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA0FakeDemoKeyLine1\n"
        "MIIEowIBAAKCAQEA0FakeDemoKeyLine2\n"
        "-----END RSA PRIVATE KEY-----\n"
    )
    chunks = chunk_text(prefix + pem, file="key.tf", max_lines=40, max_chars=1500)
    pem_chunks = [c for c in chunks if "BEGIN RSA PRIVATE KEY" in c.text]
    assert len(pem_chunks) == 1
    assert "END RSA PRIVATE KEY" in pem_chunks[0].text


def test_infer_source_type_and_chunk_file(tmp_path: Path):
    tfstate = tmp_path / "client.tfstate"
    tfstate.write_text('{"version": 4, "resources": []}\n', encoding="utf-8")
    chunks = chunk_file(tfstate)
    assert len(chunks) == 1
    assert chunks[0].source == "tfstate"
    assert infer_source_type("notes/ticket.md") == "notes"
    assert infer_source_type("prod.tfvars") == "tfvars"
