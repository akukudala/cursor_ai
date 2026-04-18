"""Gradio voice demo UI — the thing the judges see.

Tabs:
  1. Chat with the mentor (mic + text)
  2. Weekly quiz
  3. Weekly summary
  4. Guardrail report (Veris suite output)
"""
import gradio as gr

from app.agent import voice_agent
from app.quiz import generator, summary
from app.storage import sessions
from app.testing import veris_runner


def _ensure_intern(state):
    if not state:
        state = sessions.new_intern_id()
    return state


def on_ask(question, audio, intern_state, chat_history):
    intern_id = _ensure_intern(intern_state)
    chat_history = chat_history or []

    if audio and not question:
        reply = voice_agent.answer_from_audio(audio, intern_id)
    else:
        reply = voice_agent.answer(question or "", intern_id)

    user_msg = question or "(voice input)"
    bot_msg = reply.text
    if reply.sources:
        bot_msg += f"\n\n_sources: {', '.join(reply.sources)}_"
    chat_history.append((user_msg, bot_msg))
    return chat_history, reply.audio_path, intern_id, ""


def on_quiz(intern_state):
    intern_id = _ensure_intern(intern_state)
    quiz = generator.build_weekly_quiz(intern_id)
    if not quiz:
        return "No activity yet — chat with the mentor first to generate a quiz.", intern_id
    lines = [f"Weekly quiz for {intern_id}:\n"]
    for i, q in enumerate(quiz, 1):
        lines.append(f"{i}. {q.prompt}")
    return "\n".join(lines), intern_id


def on_summary(intern_state):
    intern_id = _ensure_intern(intern_state)
    s = summary.build_summary(intern_id)
    lines = [
        f"## Weekly summary — {s.intern_id}",
        "",
        s.narrative,
        "",
        f"- Total questions: {s.total_questions}",
        f"- Blocked (guardrails): {s.blocked_questions}",
        f"- Well covered: {', '.join(s.well_covered) or '—'}",
        f"- Gaps: {', '.join(s.gaps) or '—'}",
    ]
    return "\n".join(lines), intern_id


def on_veris():
    report = veris_runner.run_suite()
    return veris_runner.format_report(report)


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="AI Onboarding Mentor") as demo:
        gr.Markdown("# AI Onboarding Mentor\nVoice-first mentor for new interns.")
        intern_state = gr.State("")

        with gr.Tab("Chat"):
            chat = gr.Chatbot(height=420, label="Mentor")
            with gr.Row():
                question = gr.Textbox(placeholder="Ask an onboarding question…", scale=4)
                audio_in = gr.Audio(sources=["microphone"], type="filepath", label="or speak", scale=2)
            ask_btn = gr.Button("Ask", variant="primary")
            audio_out = gr.Audio(label="Spoken reply", autoplay=True)
            ask_btn.click(
                on_ask,
                [question, audio_in, intern_state, chat],
                [chat, audio_out, intern_state, question],
            )

        with gr.Tab("Weekly quiz"):
            quiz_btn = gr.Button("Generate my quiz")
            quiz_out = gr.Markdown()
            quiz_btn.click(on_quiz, [intern_state], [quiz_out, intern_state])

        with gr.Tab("Weekly summary"):
            sum_btn = gr.Button("Build my summary")
            sum_out = gr.Markdown()
            sum_btn.click(on_summary, [intern_state], [sum_out, intern_state])

        with gr.Tab("Veris guardrail report"):
            gr.Markdown("Runs the Veris AI simulation suite against the live agent.")
            veris_btn = gr.Button("Run simulation")
            veris_out = gr.Code(language=None)
            veris_btn.click(on_veris, outputs=veris_out)

    return demo


if __name__ == "__main__":
    build_ui().launch(server_name="0.0.0.0", server_port=7860)
