from tofu_redact.chunker import LONG_LINE_OVERLAP, MAX_CHARS, MAX_LINES, chunk_text


def _covers(text: str, chunks) -> None:
    for c in chunks:
        assert text[c.offset : c.offset + len(c.text)] == c.text


def test_empty_text_has_no_chunks():
    assert chunk_text("a.tf", "") == []


def test_line_limit_and_line_numbers():
    text = "".join(f"line {i}\n" for i in range(1, 101))
    chunks = chunk_text("a.tf", text)
    assert [(c.start_line, c.end_line) for c in chunks] == [(1, 40), (41, 80), (81, 100)]
    assert all(c.file == "a.tf" for c in chunks)
    assert "".join(c.text for c in chunks) == text
    _covers(text, chunks)
    assert chunks[1].text.startswith("line 41\n")


def test_char_limit():
    line = "x" * 99 + "\n"  # 100 chars
    text = line * 40
    chunks = chunk_text("ci.log", text)
    assert all(len(c.text) <= MAX_CHARS for c in chunks)
    assert all(c.end_line - c.start_line + 1 <= MAX_LINES for c in chunks)
    assert [c.end_line - c.start_line + 1 for c in chunks] == [15, 15, 10]
    _covers(text, chunks)


def test_long_line_is_split_with_overlap():
    text = "short\n" + "y" * 4000 + "\nend\n"
    chunks = chunk_text("state.json", text)
    long_parts = [c for c in chunks if c.start_line == 2]
    assert len(long_parts) == 3
    assert all(len(c.text) <= MAX_CHARS for c in long_parts)
    for a, b in zip(long_parts, long_parts[1:], strict=False):
        assert a.offset + len(a.text) - b.offset == LONG_LINE_OVERLAP
    assert long_parts[-1].offset + len(long_parts[-1].text) == len("short\n") + 4001
    assert chunks[-1].text == "end\n" and chunks[-1].start_line == 3
    _covers(text, chunks)


def test_last_line_without_newline():
    chunks = chunk_text("a", "one\ntwo")
    assert len(chunks) == 1 and chunks[0].text == "one\ntwo" and chunks[0].end_line == 2
