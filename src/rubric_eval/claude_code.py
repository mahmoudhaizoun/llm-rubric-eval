"""Inspect model provider that answers through a signed-in Claude Code, without an API key.

    inspect eval src/rubric_eval/task.py --model claude-code/claude-haiku-5-5

Tools, settings, hooks and CLAUDE.md are turned off. Claude Code still adds a short note about
the machine, the date and the signed-in account to the system prompt, so answers can differ a
little from the plain API.
"""

from __future__ import annotations

import asyncio
import json
import os
import tempfile

from inspect_ai.model import ModelAPI, ModelOutput, ModelUsage, modelapi

SYSTEM_PROMPT = "You are a helpful assistant."


def command(model: str) -> list[str]:
    return [
        "claude", "-p", "--model", model, "--system-prompt", SYSTEM_PROMPT,
        "--tools", "", "--safe-mode", "--strict-mcp-config", "--setting-sources", "",
        "--no-session-persistence", "--output-format", "json",
    ]


def parse_reply(model: str, stdout: str) -> ModelOutput:
    data = json.loads(stdout)
    if data.get("is_error") or not data.get("result"):
        raise RuntimeError(f"Claude Code returned no answer: {str(data.get('result'))[:200]}")
    used = data.get("modelUsage", {})
    if model not in used:
        raise RuntimeError(f"asked for {model}, got {sorted(used)}")
    u = used[model]
    tokens_in = sum(
        u.get(k, 0) for k in ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")
    )
    tokens_out = u.get("outputTokens", 0)
    out = ModelOutput.from_content(model, data["result"])
    out.usage = ModelUsage(input_tokens=tokens_in, output_tokens=tokens_out,
                           total_tokens=tokens_in + tokens_out)
    return out


@modelapi(name="claude-code")
class ClaudeCodeAPI(ModelAPI):
    async def generate(self, input, tools, tool_choice, config) -> ModelOutput:
        if tools or len(input) != 1 or input[0].role != "user":
            raise ValueError("claude-code supports a single user message and no tools")
        # A fresh folder, and no sign that this runs inside another Claude Code session.
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")
               and k != "CLAUDE_CODE_ENTRYPOINT"}
        with tempfile.TemporaryDirectory() as cwd:
            proc = await asyncio.create_subprocess_exec(
                *command(self.model_name), cwd=cwd, env=env,
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(input[0].text.encode()), timeout=300
                )
            finally:
                if proc.returncode is None:
                    proc.kill()
        if proc.returncode != 0:
            raise RuntimeError(f"claude exited {proc.returncode}: {stderr.decode()[:200]}")
        return parse_reply(self.model_name, stdout.decode())

    def max_connections(self) -> int:
        return 4
