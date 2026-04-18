"""Browser-mic STT + TTS helpers used by the Streamlit voice chat.

STT: SpeechRecognition -> Google's free web speech endpoint (no key required,
rate-limited but fine for demos).
TTS: gTTS -> Google Translate TTS (no key required, returns MP3 bytes).
"""
from io import BytesIO

import speech_recognition as sr
from gtts import gTTS


def transcribe(audio_bytes: bytes) -> str:
    """Transcribe WAV bytes from st.audio_input into text."""
    recognizer = sr.Recognizer()
    with sr.AudioFile(BytesIO(audio_bytes)) as source:
        audio = recognizer.record(source)
    try:
        return recognizer.recognize_google(audio).strip()
    except sr.UnknownValueError:
        return ""
    except sr.RequestError:
        return ""


def synthesize(text: str, lang: str = "en") -> bytes:
    """Turn text into MP3 bytes suitable for st.audio."""
    if not text:
        return b""
    buf = BytesIO()
    gTTS(text=text, lang=lang).write_to_fp(buf)
    buf.seek(0)
    return buf.read()
