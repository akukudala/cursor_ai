"""Google ADK speech-to-text / text-to-speech wrappers.

Falls back to passthrough when credentials are missing so the rest of the loop
can still run end-to-end in mock mode.
"""
from pathlib import Path

from app.config import settings


def transcribe(audio_path: str | None) -> str:
    if not audio_path:
        return ""
    if settings.mock_mode or not settings.google_application_credentials:
        return f"[mock transcription of {Path(audio_path).name}]"

    from google.cloud import speech

    client = speech.SpeechClient()
    with open(audio_path, "rb") as f:
        content = f.read()

    audio = speech.RecognitionAudio(content=content)
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=16000,
        language_code="en-US",
        enable_automatic_punctuation=True,
    )
    response = client.recognize(config=config, audio=audio)
    return " ".join(r.alternatives[0].transcript for r in response.results if r.alternatives).strip()


def synthesize(text: str, out_path: str = "/tmp/mentor_reply.wav") -> str | None:
    if not text:
        return None
    if settings.mock_mode or not settings.google_application_credentials:
        return None

    from google.cloud import texttospeech

    client = texttospeech.TextToSpeechClient()
    synthesis_input = texttospeech.SynthesisInput(text=text)
    voice = texttospeech.VoiceSelectionParams(
        language_code="en-US",
        ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL,
    )
    audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.LINEAR16)
    response = client.synthesize_speech(
        input=synthesis_input, voice=voice, audio_config=audio_config
    )
    Path(out_path).write_bytes(response.audio_content)
    return out_path
