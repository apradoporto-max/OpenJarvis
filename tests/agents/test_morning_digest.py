"""Tests for MorningDigestAgent."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from openjarvis.agents._stubs import AgentResult
from openjarvis.core.registry import AgentRegistry
from openjarvis.core.types import ToolResult


def test_morning_digest_registered():
    from openjarvis.agents.morning_digest import MorningDigestAgent

    AgentRegistry.register_value("morning_digest", MorningDigestAgent)
    assert AgentRegistry.contains("morning_digest")


def test_morning_digest_run(tmp_path):
    from openjarvis.agents.morning_digest import MorningDigestAgent

    mock_engine = MagicMock()
    mock_engine.generate.return_value = {
        "content": "Good morning sir. AtlasDB 1.0 was released.",
        "finish_reason": "stop",
        "usage": {},
    }

    # Mock collect result
    mock_collect_result = ToolResult(
        tool_name="digest_collect",
        content="=== WORLD ===\n[hackernews] AtlasDB 1.0 Released — 241 points\n",
        success=True,
        metadata={"total_items": 2},
    )

    # Mock TTS result
    mock_tts_result = ToolResult(
        tool_name="text_to_speech",
        content=str(tmp_path / "digest.mp3"),
        success=True,
        metadata={"audio_path": str(tmp_path / "digest.mp3")},
    )

    agent = MorningDigestAgent(
        mock_engine,
        "test-model",
        tools=[],
        persona="jarvis",
        sections=["world"],
        section_sources={"world": ["hackernews", "news_rss"]},
        digest_store_path=str(tmp_path / "digest.db"),
    )

    with patch.object(
        agent._executor,
        "execute",
        side_effect=[mock_collect_result, mock_tts_result],
    ):
        result = agent.run("Generate morning digest")

    assert isinstance(result, AgentResult)
    assert "Good morning" in result.content
    assert result.turns == 1
    assert len(result.tool_results) == 2
    assert set(result.metadata["sources_used"]) == {"hackernews", "news_rss"}
    prompt = "\n".join(
        message.text for message in mock_engine.generate.call_args.args[0]
    ).casefold()
    assert "world —" in prompt
    for forbidden in (
        "messages —|calendar —|health —|rebuttal|dinner at|group chat|"
        "slack|next meeting|readiness|hrv|weather"
    ).split("|"):
        assert forbidden not in prompt


def test_load_persona():
    from openjarvis.agents.morning_digest import _load_persona

    # Nonexistent persona returns empty string
    result = _load_persona("nonexistent_persona_xyz")
    assert result == ""


def test_portuguese_prompt_uses_pt_persona_and_date(tmp_path):
    from openjarvis.agents.morning_digest import MorningDigestAgent

    agent = MorningDigestAgent(
        MagicMock(),
        "test-model",
        tools=[],
        persona="jarvis",
        language="pt",
        honorific="Antônio",
        sections=["messages", "calendar"],
        digest_store_path=str(tmp_path / "digest.db"),
    )
    prompt = agent._build_system_prompt()
    assert "português do Brasil" in prompt
    assert "Antônio" in prompt
    assert "AGENDA" in prompt
    assert "Today is" not in prompt


def test_english_prompt_unchanged_by_default(tmp_path):
    from openjarvis.agents.morning_digest import MorningDigestAgent

    agent = MorningDigestAgent(
        MagicMock(),
        "test-model",
        tools=[],
        digest_store_path=str(tmp_path / "digest.db"),
    )
    assert "Today is" in agent._build_system_prompt()


def test_portuguese_user_prompt_and_persona_found_from_other_folder(
    tmp_path, monkeypatch
):
    from openjarvis.agents.morning_digest import MorningDigestAgent

    monkeypatch.chdir(tmp_path)  # fora do repositório
    mock_engine = MagicMock()
    mock_engine.generate.return_value = {
        "content": "Bom dia, Antônio.",
        "finish_reason": "stop",
        "usage": {},
    }
    agent = MorningDigestAgent(
        mock_engine,
        "test-model",
        tools=[],
        language="pt",
        honorific="Antônio",
        sections=["messages"],
        digest_store_path=str(tmp_path / "digest.db"),
    )
    collect = ToolResult(tool_name="digest_collect", content="x", success=True)
    tts = ToolResult(tool_name="text_to_speech", content="", success=False)
    with patch.object(agent._executor, "execute", side_effect=[collect, tts]):
        agent.run("Gerar briefing")
    system, user = (m.content for m in mock_engine.generate.call_args.args[0][:2])
    assert "Você é o Jarvis" in system
    assert "português do Brasil" in user
    assert "Use configured" not in user
