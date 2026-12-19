import json

import pytest

from rubric_eval.claude_code import command, parse_reply


def reply(**kw):
    return json.dumps({"is_error": False, "result": "hi",
                       "modelUsage": {"m": {"inputTokens": 2, "outputTokens": 3}}, **kw})


def test_tools_and_local_settings_are_off():
    cmd = command("m")
    assert cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert "--safe-mode" in cmd


def test_parse_reply():
    out = parse_reply("m", reply())
    assert out.completion == "hi"
    assert out.usage.total_tokens == 5


@pytest.mark.parametrize("bad", [{"is_error": True}, {"result": ""}, {"modelUsage": {"other": {}}}])
def test_errors_and_model_swaps_are_not_scored(bad):
    with pytest.raises(RuntimeError):
        parse_reply("m", reply(**bad))
