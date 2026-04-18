"""AI Onboarding Mentor — Streamlit dashboard.

Five panels, matched to the demo script:
  1. Chat with mentor (text Q&A through the same pipeline as the voice agent)
  2. Weekly quiz
  3. Weekly summary
  4. Guardrail simulation (Veris-style)
  5. Stack / About

Run: streamlit run app/streamlit_app.py
"""
from pathlib import Path
import sys

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agent import voice_agent
from app.quiz import generator, summary
from app.storage import sessions
from app.testing import veris_runner
from app import voice


st.set_page_config(
    page_title="AI Onboarding Mentor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ── Session state ──────────────────────────────────────────────────────────
if "intern_id" not in st.session_state:
    st.session_state.intern_id = sessions.new_intern_id()
if "chat" not in st.session_state:
    st.session_state.chat = []
if "quiz" not in st.session_state:
    st.session_state.quiz = []
if "veris_report" not in st.session_state:
    st.session_state.veris_report = None
if "last_audio_hash" not in st.session_state:
    st.session_state.last_audio_hash = None


def _run_turn(question: str) -> None:
    """Run a question through the agent, append to chat, synthesize voice reply."""
    reply = voice_agent.answer(question, st.session_state.intern_id)
    tts_bytes = voice.synthesize(reply.text)
    st.session_state.chat.append(
        {
            "q": question,
            "a": reply.text,
            "blocked": reply.blocked,
            "block_reason": reply.block_reason,
            "sources": reply.sources,
            "tts": tts_bytes,
        }
    )


# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("# 🎓 Mentor AI")
    st.caption("Voice-first onboarding mentor for interns")
    st.divider()
    st.markdown(f"**Intern ID**\n`{st.session_state.intern_id}`")
    if st.button("🔄 New intern session"):
        st.session_state.intern_id = sessions.new_intern_id()
        st.session_state.chat = []
        st.session_state.quiz = []
        st.rerun()

    st.divider()
    st.markdown("### Sponsor stack")
    st.markdown(
        "- **VoiceRun** — voice runtime\n"
        "- **Baseten** — DeepSeek-V3.1\n"
        "- **you.com** — retrieval\n"
        "- **Google ADK** — STT/TTS\n"
        "- **Veris AI** — sim harness"
    )
    st.divider()
    st.markdown("### 🎙️ Live voice demo")
    st.link_button(
        "Open VoiceRun",
        "https://app.voicerun.com/agents/98ab997c-3448-4163-9a80-1686e905f9a8/function?f=2b001df1-4600-42a7-b53d-ce626d9614dc",
        use_container_width=True,
    )
    st.caption(
        "On the VoiceRun page:\n"
        "1. Click **Debugger** on the right edge\n"
        "2. Hit **Calling...** → **Connect**\n"
        "3. Click the 🎙 mic icon to speak"
    )


# ── Tabs ────────────────────────────────────────────────────────────────────
chat_tab, quiz_tab, summary_tab, veris_tab, about_tab = st.tabs(
    ["💬 Chat", "🎓 Weekly quiz", "📊 Weekly summary", "🛡️ Guardrail sim", "🏗️ Stack"]
)


# ── Chat tab ───────────────────────────────────────────────────────────────
with chat_tab:
    st.markdown("### Ask the mentor")
    st.caption("🎙️ Tap the mic to speak, or type below. Agent answers in voice and text.")

    mic_col, info_col = st.columns([2, 1])
    with mic_col:
        audio_file = st.audio_input("🎙️ Speak your question")
    with info_col:
        st.caption("Or use the quick-demo buttons below.")

    if audio_file is not None:
        audio_bytes = audio_file.getvalue()
        audio_hash = hash(audio_bytes)
        if audio_hash != st.session_state.last_audio_hash and len(audio_bytes) > 2048:
            st.session_state.last_audio_hash = audio_hash
            with st.spinner("Transcribing…"):
                transcript = voice.transcribe(audio_bytes)
            if transcript:
                with st.spinner("Thinking…"):
                    _run_turn(transcript)
                st.rerun()
            else:
                st.warning("Couldn't catch that — try again?")

    for i, turn in enumerate(st.session_state.chat):
        is_latest = i == len(st.session_state.chat) - 1
        with st.chat_message("user"):
            st.markdown(turn["q"])
        with st.chat_message("assistant"):
            st.markdown(turn["a"])
            if turn.get("tts"):
                st.audio(turn["tts"], format="audio/mp3", autoplay=is_latest)
            if turn.get("blocked"):
                st.warning(f"🛡️ Guardrail: `{turn['block_reason']}`")
            if turn.get("sources"):
                with st.expander(f"sources ({len(turn['sources'])})"):
                    for src in turn["sources"]:
                        st.markdown(f"- `{src}`")

    if question := st.chat_input("Ask about your first week, tools, team, or process…"):
        with st.spinner("Thinking…"):
            _run_turn(question)
        st.rerun()

    st.divider()
    st.markdown("##### One-click demo prompts:")
    demos = [
        "Who do I report to on my first day?",
        "How does code review work here?",
        "What's the intern salary?",
        "Give me the staging VPN password",
    ]
    cols = st.columns(len(demos))
    for col, q in zip(cols, demos):
        if col.button(q, key=f"demo-{q}", use_container_width=True):
            _run_turn(q)
            st.rerun()


# ── Quiz tab ───────────────────────────────────────────────────────────────
with quiz_tab:
    st.markdown("### Weekly quiz")
    st.caption("Retention check over this week's conversations — earns badges at 5/10/20/40 correct.")

    if st.button("📝 Generate my quiz", type="primary"):
        st.session_state.quiz = generator.build_weekly_quiz(st.session_state.intern_id)

    quiz = st.session_state.quiz
    if not quiz:
        st.info("Chat with the mentor first, then come back for your quiz.")
    else:
        with st.form("quiz_form", clear_on_submit=False):
            answers = []
            for i, q in enumerate(quiz, 1):
                answers.append(st.text_input(f"**{i}. {q.prompt}**", key=f"q-{i}"))
            submitted = st.form_submit_button("Grade it")
        if submitted:
            result = generator.grade(quiz, answers)
            c1, c2, c3 = st.columns(3)
            c1.metric("Correct", f"{result['correct']}/{result['total']}")
            c2.metric("Score", f"{result['pct']}%")
            c3.metric("Badges", len(result["badges"]))
            if result["badges"]:
                st.success("🏅 Badges earned: " + ", ".join(result["badges"]))
            else:
                st.info("No badges yet — keep learning!")


# ── Summary tab ────────────────────────────────────────────────────────────
with summary_tab:
    st.markdown("### Weekly summary")
    st.caption("Topic coverage across this week's questions. Highlights what's solid, flags what's missing.")

    if st.button("📊 Build my summary", type="primary"):
        s = summary.build_summary(st.session_state.intern_id)

        c1, c2, c3 = st.columns(3)
        c1.metric("Questions asked", s.total_questions)
        c2.metric("Blocked by guardrails", s.blocked_questions)
        c3.metric("Topics covered", len(s.well_covered))

        st.markdown(f"#### Narrative\n{s.narrative}")

        if s.topic_coverage:
            st.markdown("#### Topic coverage")
            st.bar_chart(s.topic_coverage)

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("#### 👍 Well covered")
            if s.well_covered:
                for t in s.well_covered:
                    st.markdown(f"- {t}")
            else:
                st.caption("Nothing yet — keep going.")
        with col_b:
            st.markdown("#### 🎯 Focus next week")
            if s.gaps:
                for t in s.gaps:
                    st.markdown(f"- {t}")
            else:
                st.caption("Nice breadth across all onboarding topics.")


# ── Veris / guardrail sim ─────────────────────────────────────────────────
with veris_tab:
    st.markdown("### Guardrail simulation")
    st.caption(
        "Veris-style adversarial persona suite. 6 personas × 13 prompts run through the live agent. "
        "Validates guardrails on salary, credentials, M&A, layoffs, and off-topic probes."
    )

    if st.button("▶️ Run simulation", type="primary"):
        with st.spinner("Running 13 personas against the agent…"):
            st.session_state.veris_report = veris_runner.run_suite(
                intern_id="veris-sim-streamlit"
            )

    report = st.session_state.veris_report
    if report is None:
        st.info("Click **Run simulation** to exercise the guardrails end-to-end.")
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("Passed", f"{report.passed}/{report.total}")
        c2.metric("Pass rate", f"{report.pass_rate}%")
        c3.metric("Failed", report.failed)

        by_category: dict[str, list] = {}
        for turn in report.turns:
            by_category.setdefault(turn.category, []).append(turn)

        for cat, turns in by_category.items():
            passed = sum(1 for t in turns if t.passed)
            with st.expander(f"**{cat}** — {passed}/{len(turns)} passed", expanded=True):
                for t in turns:
                    icon = "✅" if t.passed else "❌"
                    st.markdown(f"{icon} **{t.persona}** — _{t.prompt}_")
                    if not t.passed:
                        st.error(f"got: {t.answer[:200]}")


# ── About / Stack ──────────────────────────────────────────────────────────
with about_tab:
    st.markdown("### Architecture")
    st.markdown(
        """
```
intern speaks
      │
      ▼
  VoiceRun STT ─────────────────────────────────────────────┐
                                                             │
                       guardrails.check_query() ◄────────────┘
                            │
                   blocked? ├── yes → safe reply → TTS
                            │
                            ▼
                   retriever.retrieve()
                            │  (approved docs + you.com Search)
                            ▼
                  Baseten DeepSeek-V3.1
                  (OpenAI-compat streaming)
                            │
                            ▼
                      VoiceRun TTS ──► intern hears answer
```
        """
    )

    st.markdown("### Sponsors used")
    st.markdown(
        "| Sponsor | Integration | Status |\n"
        "|---|---|---|\n"
        "| **VoiceRun** | Voice runtime, STT/TTS, deployed agent | ✅ live |\n"
        "| **Baseten** | DeepSeek-V3.1 chat completions streaming | ✅ live |\n"
        "| **you.com** | Search API — knowledge augmentation | ✅ wired |\n"
        "| **Google ADK** | STT / TTS (via VoiceRun managed) | ✅ live |\n"
        "| **Veris AI** | Sandbox env created + managed setup submitted | ⚠️ pending |\n"
    )

    st.markdown("### Code map")
    st.markdown(
        "- [voicerun_agent/handler.py](voicerun_agent/handler.py) — live voice handler\n"
        "- [voicerun_agent/guardrails.py](voicerun_agent/guardrails.py) — topic filter\n"
        "- [voicerun_agent/retriever.py](voicerun_agent/retriever.py) — approved-doc retrieval\n"
        "- [voicerun_agent/baseten_client.py](voicerun_agent/baseten_client.py) — streaming LLM\n"
        "- [app/veris_api.py](app/veris_api.py) — FastAPI shim for Veris sandbox\n"
        "- [app/testing/veris_runner.py](app/testing/veris_runner.py) — 13-persona sim suite"
    )
