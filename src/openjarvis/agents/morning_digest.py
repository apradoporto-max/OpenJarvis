"""Morning Digest Agent — synthesizes a daily briefing from multiple sources.

Thin orchestrator that delegates to digest_collect (data fetching),
the LLM (narrative synthesis), and text_to_speech (audio generation).
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, List, Optional

from openjarvis.agents._stubs import AgentContext, AgentResult, ToolUsingAgent
from openjarvis.agents.digest_store import DigestArtifact, DigestStore
from openjarvis.core.paths import get_config_dir
from openjarvis.core.registry import AgentRegistry
from openjarvis.core.types import Message, Role, ToolCall

_SECTION_PROMPTS = {
    "messages": "MESSAGES — Prioritize provided messages or tasks needing action.",
    "calendar": "CALENDAR — Cover only provided upcoming events.",
    "health": "HEALTH — Describe only supported trends; omit raw measurements.",
    "world": "WORLD — Summarize only provided world items.",
    "music": "MUSIC — Summarize only provided listening information.",
}


_SECTION_PROMPTS_PT = {
    "messages": "MENSAGENS — Priorize e-mails e tarefas que exigem ação.",
    "calendar": "AGENDA — Cubra apenas os próximos compromissos fornecidos.",
    "health": "SAÚDE — Descreva só tendências comprovadas; omita números brutos.",
    "world": "MUNDO — Resuma apenas os itens fornecidos.",
    "music": "MÚSICA — Resuma apenas o que foi ouvido, conforme os dados.",
}

_WEEKDAYS_PT = (
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
)
_MONTHS_PT = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


def _is_portuguese(language: str) -> bool:
    return str(language or "").strip().lower().startswith("pt")


def _load_persona(persona_name: str) -> str:
    """Load a persona prompt file by name."""
    repo_root = Path(__file__).resolve().parents[3]
    search_paths = [
        Path("configs/openjarvis/prompts/personas") / f"{persona_name}.md",
        get_config_dir() / "prompts" / "personas" / f"{persona_name}.md",
        # Source checkout: still found when jarvis is run from another folder.
        repo_root / "configs/openjarvis/prompts/personas" / f"{persona_name}.md",
    ]
    for p in search_paths:
        if p.exists():
            return p.read_text(encoding="utf-8")
    return ""


@AgentRegistry.register("morning_digest")
class MorningDigestAgent(ToolUsingAgent):
    """Pre-compute a daily digest from configured data sources."""

    agent_id = "morning_digest"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # Extract digest-specific kwargs before passing to parent
        self._persona = kwargs.pop("persona", "jarvis")
        self._sections = kwargs.pop(
            "sections", ["messages", "calendar", "health", "world"]
        )
        self._section_sources = kwargs.pop("section_sources", {})
        self._timezone = kwargs.pop("timezone", "America/Los_Angeles")
        self._voice_id = kwargs.pop("voice_id", "")
        self._voice_speed = kwargs.pop("voice_speed", 1.0)
        self._tts_backend = kwargs.pop("tts_backend", "cartesia")
        self._digest_store_path = kwargs.pop("digest_store_path", "")
        self._honorific = kwargs.pop("honorific", "sir")
        self._language = kwargs.pop("language", "en")
        super().__init__(*args, **kwargs)

    def _build_system_prompt(self) -> str:
        """Assemble the system prompt from persona + briefing structure."""
        persona_name = self._persona
        if _is_portuguese(getattr(self, "_language", "en")):
            # Prefer the Portuguese variant (e.g. jarvis_pt.md) when it exists.
            if _load_persona(f"{persona_name}_pt"):
                persona_name = f"{persona_name}_pt"
        persona_text = _load_persona(persona_name)
        now = datetime.now()
        honorific = getattr(self, "_honorific", "sir")
        sections = dict.fromkeys(
            str(section).strip().casefold()
            for section in self._sections
            if str(section).strip()
        )
        if _is_portuguese(getattr(self, "_language", "en")):
            section_block = "\n".join(
                f"- {_SECTION_PROMPTS_PT.get(section, section.upper())}"
                for section in sections
            )
            return self._build_system_prompt_pt(
                persona_text, now, honorific, section_block
            )
        section_block = "\n".join(
            f"- {_SECTION_PROMPTS.get(section, section.upper())}"
            for section in sections
        )

        return (
            f"{persona_text}\n\n"
            f"Today is {now.strftime('%A, %B %d, %Y')}. "
            f"The time is {now.strftime('%I:%M %p')} in {self._timezone}.\n"
            f"The user's preferred honorific is: {honorific}\n\n"
            "You receive structured data from the user's connected services. "
            "The data has ALREADY been collected — it appears in the user "
            "message. You do NOT fetch anything yourself.\n\n"
            "Produce a concise spoken briefing in decreasing order of importance. "
            "Cover only the configured sections below and only when the collected "
            "data supports them. Silently omit absent data and sources.\n\n"
            f"CONFIGURED SECTIONS:\n{section_block or '- None'}\n\n"
            "Open briefly with the honorific and end after the last supported item. "
            "Do not add conversational offers or personal asides.\n\n"
            "ABSOLUTE RULES (violations are unacceptable):\n"
            "- ONLY facts from the data. Zero hallucination.\n"
            "- NEVER mention disconnected or unavailable sources.\n"
            "- NEVER invent personal context or claim, offer, or suggest actions.\n"
            "- Acknowledge every source that returned data, even briefly.\n"
            "- No markdown, emojis, bullets, or headers.\n"
            "- STRICT LIMIT: 200 words. Be concise."
        )

    def _build_system_prompt_pt(
        self, persona_text: str, now: datetime, honorific: str, section_block: str
    ) -> str:
        """Portuguese (Brazil) version of the briefing prompt."""
        date_text = (
            f"{_WEEKDAYS_PT[now.weekday()]}, {now.day} de "
            f"{_MONTHS_PT[now.month - 1]} de {now.year}"
        )
        return (
            f"{persona_text}\n\n"
            f"Hoje é {date_text}. São {now.strftime('%H:%M')} em {self._timezone}.\n"
            f"Trate o usuário por: {honorific}\n\n"
            "Você recebe dados estruturados dos serviços conectados do usuário. "
            "Os dados JÁ foram coletados e aparecem na mensagem do usuário. "
            "Você NÃO busca nada por conta própria.\n\n"
            "Escreva um briefing falado e conciso, em português do Brasil, em "
            "ordem decrescente de importância. Cubra apenas as seções abaixo e "
            "somente quando os dados as sustentarem. Omita em silêncio o que "
            "estiver ausente.\n\n"
            f"SEÇÕES CONFIGURADAS:\n{section_block or '- Nenhuma'}\n\n"
            "Abra brevemente com o tratamento e termine após o último item. "
            "Não faça ofertas de ajuda nem comentários pessoais.\n\n"
            "REGRAS ABSOLUTAS (violações são inaceitáveis):\n"
            "- SOMENTE fatos presentes nos dados. Nada inventado.\n"
            "- NUNCA mencione fontes desconectadas ou indisponíveis.\n"
            "- NUNCA invente contexto pessoal nem sugira ações.\n"
            "- Mencione toda fonte que trouxe dados, mesmo que brevemente.\n"
            "- Sem markdown, emojis, listas ou títulos.\n"
            "- LIMITE RÍGIDO: 200 palavras. Seja conciso."
        )

    def _build_user_prompt(self, collected_data: str) -> str:
        """User turn carrying the collected data, in the briefing language."""
        if _is_portuguese(getattr(self, "_language", "en")):
            return (
                "Os dados coletados abaixo são a única evidência factual do "
                f"briefing:\n\n<collected_data>\n{collected_data}\n"
                "</collected_data>\n\nUse somente as seções configuradas. Omita "
                "dados e fontes ausentes. Não acrescente contexto pessoal nem "
                "atividades. Use o tratamento no máximo três vezes e mantenha o "
                "briefing abaixo de 200 palavras, em português do Brasil."
            )
        return (
            "The following collected data is the only factual evidence for "
            f"the briefing:\n\n<collected_data>\n{collected_data}\n"
            "</collected_data>\n\nUse configured sections only. Omit missing "
            "data and sources. Do not add personal context or activities. "
            "Use the honorific no more than three times and keep the "
            "briefing under 200 words."
        )

    def _resolve_sources(self) -> List[str]:
        """Get the list of connector IDs to query."""
        default_source_map = {
            "messages": [
                "gmail",
                "slack",
                "google_tasks",
                "imessage",
                "github_notifications",
            ],
            "calendar": ["gcalendar"],
            "health": ["oura", "apple_health"],
            "world": ["weather", "hackernews", "news_rss"],
            "music": ["spotify", "apple_music"],
        }
        sources = set()
        for section in self._sections:
            section_sources = self._section_sources.get(
                section, default_source_map.get(section, [])
            )
            sources.update(section_sources)
        return list(sources)

    def run(
        self,
        input: str,
        context: Optional[AgentContext] = None,
        **kwargs: Any,
    ) -> AgentResult:
        self._emit_turn_start(input)

        # Step 1: Collect data from connectors
        sources = self._resolve_sources()
        collect_call = ToolCall(
            id="digest-collect-1",
            name="digest_collect",
            arguments=json.dumps({"sources": sources, "hours_back": 24}),
        )
        collect_result = self._executor.execute(collect_call)
        collected_data = collect_result.content

        # Step 2: Synthesize narrative via LLM
        system_prompt = self._build_system_prompt()
        messages = [
            Message(role=Role.SYSTEM, content=system_prompt),
            Message(role=Role.USER, content=self._build_user_prompt(collected_data)),
        ]

        result = self._generate(messages)
        narrative = self._strip_think_tags(result.get("content", ""))

        # Step 2b: Self-evaluate and optionally regenerate
        quality_score = 0.0
        evaluator_feedback = ""
        try:
            from openjarvis.agents.digest_evaluator import DigestEvaluator

            evaluator = DigestEvaluator(self._engine, self._model)
            quality_score, evaluator_feedback = evaluator.evaluate(
                collected_data, narrative
            )

            if quality_score < 7.0 and evaluator_feedback:
                # Regenerate with feedback
                messages.append(
                    Message(
                        role=Role.USER,
                        content=(
                            f"Your briefing scored {quality_score:.1f}/10. "
                            f"Feedback: {evaluator_feedback}\n"
                            f"Please revise the briefing addressing this feedback."
                        ),
                    )
                )
                result = self._generate(messages)
                narrative = self._strip_think_tags(result.get("content", ""))
        except Exception:  # noqa: BLE001
            pass  # Evaluator failure shouldn't block digest delivery

        # Step 3: Generate audio via TTS
        # Strip any markdown that slipped through (##, *, -, etc.)
        import re

        tts_text = re.sub(r"^#{1,6}\s+", "", narrative, flags=re.MULTILINE)
        tts_text = re.sub(r"^\s*[-*•]\s+", "", tts_text, flags=re.MULTILINE)
        tts_text = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", tts_text)
        tts_text = tts_text.strip()

        output_dir = str(get_config_dir() / "digests")
        tts_call = ToolCall(
            id="digest-tts-1",
            name="text_to_speech",
            arguments=json.dumps(
                {
                    "text": tts_text,
                    "voice_id": self._voice_id,
                    "backend": self._tts_backend,
                    "speed": self._voice_speed,
                    "output_dir": output_dir,
                }
            ),
        )
        tts_result = self._executor.execute(tts_call)
        audio_path = (
            tts_result.metadata.get("audio_path", "") if tts_result.success else ""
        )

        # Step 4: Store the artifact
        artifact = DigestArtifact(
            text=narrative,
            audio_path=Path(audio_path) if audio_path else Path(""),
            sections={},
            sources_used=sources,
            generated_at=datetime.now(),
            model_used=self._model,
            voice_used=self._voice_id,
            quality_score=quality_score,
            evaluator_feedback=evaluator_feedback,
        )

        store = DigestStore(db_path=self._digest_store_path)
        store.save(artifact)
        store.close()

        self._emit_turn_end(turns=1)
        return AgentResult(
            content=narrative,
            tool_results=[collect_result, tts_result],
            turns=1,
            metadata={
                "audio_path": audio_path,
                "sources_used": sources,
            },
        )
