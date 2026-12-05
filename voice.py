
import os
import io
import re
import wave
import numpy as np
from groq import Groq
from gtts import gTTS
from dotenv import load_dotenv

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


# Detect silence and low-volume audio
def has_voice(audio_bytes):

    with wave.open(io.BytesIO(audio_bytes), "rb") as wav:
        frames = wav.readframes(wav.getnframes())

        samples = np.frombuffer(
            frames, dtype=np.int16
        ).astype(np.float32)

        if samples.size == 0:
            return False

        rms = np.sqrt(np.mean(samples ** 2))

        return rms > 500


# Speech to Text
def speech_to_text(audio_file):

    audio_bytes = audio_file.getvalue()

    if not has_voice(audio_bytes):
        return ""

    transcription = client.audio.transcriptions.create(
        file=("recording.wav", audio_bytes),
        model="whisper-large-v3",
        language="en",
        temperature=0.0,
        response_format="json"
    )

    text = transcription.text.strip()

    if not re.search(r"[a-zA-Z]", text):
        return ""

    return text


# Text to Speech
def text_to_speech(text, language="en"):

    clean_text = re.sub(r"[*#`]", "", text)

    tts = gTTS(
        text=clean_text,
        lang=language,
        tld="co.in",
        slow=False
    )

    audio_buffer = io.BytesIO()

    tts.write_to_fp(audio_buffer)

    audio_buffer.seek(0)

    return audio_buffer
