from docsbot.bot import split_message


def test_split_respects_limit_and_lines():
    text = "\n".join(f"line {i} " + "x" * 50 for i in range(200))
    parts = split_message(text, limit=500)
    assert all(len(p) <= 500 for p in parts)
    assert "\n".join(parts) == text


def test_split_very_long_line():
    parts = split_message("y" * 1200, limit=500)
    assert [len(p) for p in parts] == [500, 500, 200]
