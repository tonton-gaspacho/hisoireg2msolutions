from __future__ import annotations

import json
import math
import os
import re
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Literal

from hisoire.models import VoiceBlock

VOICES_CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "voices_kokoro.json"


def load_audio_config() -> dict:
    return json.loads(VOICES_CONFIG_PATH.read_text(encoding="utf-8"))


def split_into_sentences(text: str, max_chars: int = 320) -> list[str]:
    """Découpe exactement comme Marxnight : sur ponctuation forte, repli sur ,;: si > max_chars."""
    raw = re.split(r"(?<=[.!?…])\s+", text.strip())
    sentences: list[str] = []
    for chunk in raw:
        chunk = chunk.strip()
        if not chunk:
            continue
        if len(chunk) <= max_chars:
            sentences.append(chunk)
        else:
            sub_parts = re.split(r"(?<=[,;:])\s+", chunk)
            for sp in sub_parts:
                sp = sp.strip()
                if sp:
                    sentences.append(sp[:max_chars])
    return sentences or [text.strip()]


def _write_demo_wav_with_timestamps(
    blocks: list[VoiceBlock],
    out_path: Path,
    duo_mode: bool = False,
    sample_rate: int = 24000,
) -> tuple[Path, list[dict]]:
    """Génère un WAV de démo valide avec des timestamps exacts par paragraphe (startMs / endMs)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    notes = [261.63, 329.63, 392.00, 523.25]
    para_pause_samples = int(sample_rate * 0.600)

    frames = bytearray()
    cursor_samples = 0
    timestamps: list[dict] = []

    for idx, block in enumerate(blocks):
        # Durée proportionnelle à la longueur du texte (min 2.5s)
        dur_sec = max(2.5, min(6.0, len(block.texte) * 0.045))
        if duo_mode and block.voix == "ENFANT":
            dur_sec = 4.0  # Pause dédiée à la lecture de l'enfant sur le papier

        n_samples = int(dur_sec * sample_rate)
        start_ms = round(cursor_samples * 1000 / sample_rate)
        base_freq = notes[idx % len(notes)]

        for i in range(n_samples):
            t = i / sample_rate
            if duo_mode and block.voix == "ENFANT":
                # Petit carillon au début puis silence pour laisser l'enfant lire
                env = 0.18 * math.exp(-t * 3.5) if t < 1.2 else 0.0
                freq = 587.33
            else:
                env = 0.12 * math.exp(-((t % 1.2) * 1.6))
                freq = base_freq
            sample = int(32767 * env * math.sin(2 * math.pi * freq * t))
            frames.extend(struct.pack("<h", sample))

        cursor_samples += n_samples
        end_ms = round(cursor_samples * 1000 / sample_rate)
        timestamps.append(
            {
                "index": idx,
                "voix": block.voix,
                "texte": block.texte,
                "startMs": start_ms,
                "endMs": end_ms,
            }
        )

        if idx < len(blocks) - 1:
            frames.extend(b"\x00\x00" * para_pause_samples)
            cursor_samples += para_pause_samples

    with wave.open(str(out_path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))

    return out_path, timestamps


def _compress_ogg_if_available(wav_path: Path) -> Path:
    """Compresse en OGG Opus 32kbps mono (comme Marxnight) si ffmpeg est installé."""
    if shutil.which("ffmpeg") is None:
        return wav_path
    ogg_path = wav_path.with_suffix(".ogg")
    cmd = [
        "ffmpeg", "-y", "-i", str(wav_path),
        "-ac", "1", "-codec:a", "libopus", "-b:a", "32k", "-application", "audio",
        str(ogg_path),
    ]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode == 0 and ogg_path.exists():
        return ogg_path
    return wav_path


def synthesize_chapter_audio(
    blocks: list[VoiceBlock],
    voice_key: Literal["Fr_male", "Fr_female"] = "Fr_female",
    speed: float = 0.90,
    duo_mode: bool = False,
    out_path: Path | None = None,
) -> tuple[Path, str, list[dict]]:
    """
    Synthétise l'audio du chapitre selon l'architecture Marxnight :
    - Fr_female : kokoro-onnx (ff_siwis)
    - Fr_male : Piper TTS (fr_FR-tom-medium.onnx)
    - Timestamps exacts (startMs, endMs) par paragraphe via cursor_samples.
    """
    if out_path is None:
        out_path = Path("output/audio/chapter_latest.wav")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cfg = load_audio_config()
    sr = int(cfg["kokoro"]["sample_rate"])
    voice_cfg = cfg["voices"].get(voice_key, cfg["voices"]["Fr_female"])

    try:
        import numpy as np
        import soundfile as sf

        sent_pause = np.zeros(int(sr * (cfg["pauses_ms"]["sentence"] / 1000.0)), dtype=np.float32)
        para_pause = np.zeros(int(sr * (cfg["pauses_ms"]["paragraph"] / 1000.0)), dtype=np.float32)
        duo_pause = np.zeros(int(sr * (cfg["pauses_ms"]["duo_child"] / 1000.0)), dtype=np.float32)

        backend_used = voice_cfg["backend"]
        kokoro = None
        piper_voice = None

        if backend_used == "kokoro":
            from kokoro_onnx import Kokoro

            model_p = os.getenv("KOKORO_MODEL_PATH", cfg["kokoro"]["model_path"])
            voices_p = os.getenv("KOKORO_VOICES_PATH", cfg["kokoro"]["voices_path"])
            kokoro = Kokoro(model_p, voices_p)
        else:
            from piper.voice import PiperVoice

            piper_p = os.getenv("PIPER_MODEL_PATH", cfg["piper"]["model_path"])
            piper_voice = PiperVoice.load(piper_p)
            sr = piper_voice.config.sample_rate

        cursor = 0
        segments: list[np.ndarray] = []
        timestamps: list[dict] = []

        for idx, block in enumerate(blocks):
            if duo_mode and block.voix == "ENFANT":
                p_wav = duo_pause
            else:
                parts: list[np.ndarray] = []
                sents = split_into_sentences(block.texte, max_chars=320)
                for j, sent in enumerate(sents):
                    if kokoro is not None:
                        wav, _ = kokoro.create(
                            sent,
                            voice=voice_cfg["voice"],
                            speed=speed,
                            lang=cfg["kokoro"]["lang"],
                        )
                        parts.append(wav.astype(np.float32))
                    elif piper_voice is not None:
                        raw_chunks = [
                            np.frombuffer(chunk.audio_int16_bytes, dtype=np.int16).astype(np.float32) / 32768.0
                            for chunk in piper_voice.synthesize(sent)
                        ]
                        parts.append(np.concatenate(raw_chunks) if raw_chunks else np.zeros(sr // 2, dtype=np.float32))
                    if j < len(sents) - 1:
                        parts.append(sent_pause)
                p_wav = np.concatenate(parts)

            start_ms = round(cursor * 1000 / sr)
            cursor += len(p_wav)
            end_ms = round(cursor * 1000 / sr)
            segments.append(p_wav)
            timestamps.append(
                {
                    "index": idx,
                    "voix": block.voix,
                    "texte": block.texte,
                    "startMs": start_ms,
                    "endMs": end_ms,
                }
            )
            if idx < len(blocks) - 1:
                segments.append(para_pause)
                cursor += len(para_pause)

        full_wav = np.concatenate(segments)
        sf.write(str(out_path), full_wav, sr)
        final_path = _compress_ogg_if_available(out_path)
        return final_path, backend_used, timestamps
    except Exception:
        wav_path, timestamps = _write_demo_wav_with_timestamps(
            blocks=blocks,
            out_path=out_path,
            duo_mode=duo_mode,
            sample_rate=sr,
        )
        final_path = _compress_ogg_if_available(wav_path)
        return final_path, "demo_wav", timestamps
