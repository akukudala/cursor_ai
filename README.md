# AI Onboarding Mentor — Voice Agent

Voice-first onboarding mentor for interns. Answers questions about company processes,
roles, org structure, and workflows — grounded in pre-approved company docs.

## Stack

- **VoiceRun** — voice agent orchestration
- **Baseten** — LLM inference
- **Google ADK** — speech-to-text / text-to-speech
- **you.com API** — retrieval over approved company docs
- **Veris AI** — simulation sandbox for guardrail testing
- Python 3.11+, FastAPI, Gradio (voice demo UI)

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # fill in keys
python -m app.main         # launches Gradio voice UI on localhost:7860
```

## Layout

```
app/
  agent/        voice loop, LLM client, STT/TTS, guardrails
  knowledge/    you.com retrieval over approved docs
  quiz/         weekly quiz + summary report
  testing/      Veris AI simulation harness
  storage/      session logs + intern progress
data/
  approved_docs/   pre-approved company docs (source of truth)
  sessions/        session transcripts for summaries
scripts/
  run_veris_tests.py   run Veris simulation suite
```

## Demo flow

1. Intern opens the Gradio UI, speaks a question
2. Google ADK transcribes → guardrails check → you.com retrieves context
3. Baseten LLM answers, grounded in retrieved context
4. Google ADK speaks the answer
5. Session logged; weekly quiz + summary generated from logs
6. Veris harness validates guardrails against adversarial personas
