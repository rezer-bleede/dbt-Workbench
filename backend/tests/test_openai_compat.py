from app.services.ai.providers.openai_compat import apply_tools, parse_message


def test_apply_tools_only_when_tools_exist() -> None:
    payload: dict = {}
    apply_tools(payload, [])
    assert "tools" not in payload

    apply_tools(payload, [{"type": "function", "function": {"name": "list_models"}}])
    assert payload["tools"][0]["function"]["name"] == "list_models"
    assert payload["tool_choice"] == "auto"


def test_parse_message_extracts_tool_calls() -> None:
    events, text = parse_message(
        {
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "list_models", "arguments": "{}"},
                }
            ],
        }
    )

    assert text == ""
    assert len(events) == 1
    assert events[0].event == "tool_call"
    assert events[0].data == {"id": "call_1", "name": "list_models", "arguments": "{}"}


def test_parse_plain_text_message() -> None:
    events, text = parse_message({"content": "hello"})
    assert events == []
    assert text == "hello"
