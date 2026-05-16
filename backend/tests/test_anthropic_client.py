from app.services.agents.anthropic_client import _extract_json_payload


def test_extract_json_payload_removes_markdown_fences():
    payload = _extract_json_payload('```json\n{"ok": true}\n```')
    assert payload == '{"ok": true}'


def test_extract_json_payload_finds_embedded_json_object():
    payload = _extract_json_payload('Here is the result:\n{"ok": true}\nThanks.')
    assert payload == '{"ok": true}'
