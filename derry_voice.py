"""
더리(Derry) 목소리 생성기.

파이프라인:
    입력 텍스트
        -> 감정/문장 길이 분석
        -> 뜻 없는 더리어 음절로 변환
        -> 짧은 톤 생성 (사인파 + 비브라토)
        -> 피치 시프트 (감정별)
        -> 에코 + 리버브
        -> .wav 저장

사용 예:
    python derry_voice.py
    >>> 더리가 표현할 문장을 입력하세요: 여기 먼지가 너무 많아!
    >>> 감정 (normal/happy/sad/surprised/request): happy
"""

from __future__ import annotations

import os
import random
from dataclasses import dataclass

import numpy as np
import soundfile as sf

SAMPLE_RATE = 44100


# ---------------------------------------------------------------------------
# 1. 감정 프리셋
# ---------------------------------------------------------------------------

@dataclass
class VoiceSettings:
    pitch_shift: float       # 주파수 배율 (1.0 = 그대로)
    speed: float             # 음절 길이 배율 (작을수록 빠름)
    echo_decay: float        # 에코 감쇠 (0~1)
    echo_delay: float        # 에코 지연(초)
    vibrato_depth: float     # 비브라토 깊이(±비율)


EMOTION_PRESETS: dict[str, VoiceSettings] = {
    "normal":    VoiceSettings(pitch_shift=1.00, speed=1.00, echo_decay=0.40, echo_delay=0.12, vibrato_depth=0.015),
    "happy":     VoiceSettings(pitch_shift=1.20, speed=0.80, echo_decay=0.35, echo_delay=0.11, vibrato_depth=0.020),
    "sad":       VoiceSettings(pitch_shift=0.80, speed=1.30, echo_decay=0.55, echo_delay=0.16, vibrato_depth=0.010),
    "surprised": VoiceSettings(pitch_shift=1.40, speed=0.60, echo_decay=0.25, echo_delay=0.09, vibrato_depth=0.025),
    "request":   VoiceSettings(pitch_shift=1.10, speed=0.95, echo_decay=0.45, echo_delay=0.13, vibrato_depth=0.015),
}


def get_voice_settings(emotion: str) -> VoiceSettings:
    return EMOTION_PRESETS.get(emotion, EMOTION_PRESETS["normal"])


# ---------------------------------------------------------------------------
# 2. 더리어(Derry-eo) 사전
# ---------------------------------------------------------------------------

# 캐릭터 이름 "더리"를 살린 추천 세트.
DEFAULT_SYLLABLES: list[str] = [
    "du", "ri", "duru", "mya", "ppo",
    "rong", "nyu", "bbo", "mori", "yaa",
]

BASE_FREQS: dict[str, float] = {
    "mi":   760,
    "mya":  820,
    "po":   680,
    "ppo":  700,
    "ro":   720,
    "du":   620,
    "ri":   900,
    "ba":   640,
    "bbo":  700,
    "nyu":  840,
    "ya":   880,
    "yaa":  880,
    "lo":   660,
    "rong": 740,
    "duru": 660,
    "mori": 720,
}


# ---------------------------------------------------------------------------
# 3. 텍스트 -> 더리어 음절
# ---------------------------------------------------------------------------

def text_to_derry_syllables(
    text: str,
    syllables: list[str] | None = None,
    seed: int | None = None,
) -> list[str]:
    """입력 텍스트를 뜻 없는 더리어 음절 시퀀스로 변환한다.

    - 한글/영문 글자: 사전에서 음절을 하나 골라낸다 (순서 + 약간의 랜덤성).
    - `!`: excited 토큰.
    - `?`: question 토큰.
    - 공백/마침표/`...`: pause 토큰.
    """
    if syllables is None:
        syllables = DEFAULT_SYLLABLES

    rng = random.Random(seed)
    result: list[str] = []

    for i, ch in enumerate(text):
        if ch.strip() == "":
            result.append("pause")
        elif ch in ("!", "！"):
            result.append("excited")
        elif ch in ("?", "？"):
            result.append("question")
        elif ch in (".", "。"):
            result.append("pause")
        else:
            # 순서 기반 + 약간의 변주로 단조로움을 줄임.
            idx = (i + rng.randint(0, 1)) % len(syllables)
            result.append(syllables[idx])

    return result


# ---------------------------------------------------------------------------
# 4. 톤 / 음절 생성
# ---------------------------------------------------------------------------

def generate_tone(
    freq: float,
    duration: float,
    volume: float = 0.3,
    vibrato_depth: float = 0.015,
) -> np.ndarray:
    """비브라토가 들어간 사인파 톤을 만든다."""
    n = max(int(SAMPLE_RATE * duration), 1)
    t = np.linspace(0, duration, n, endpoint=False)

    vibrato = vibrato_depth * np.sin(2 * np.pi * 7 * t)
    wave = np.sin(2 * np.pi * freq * (1 + vibrato) * t)

    # 양 끝 페이드로 클릭 노이즈 제거.
    envelope = np.ones_like(wave)
    fade_len = min(int(SAMPLE_RATE * 0.02), n // 2)
    if fade_len > 0:
        envelope[:fade_len] = np.linspace(0, 1, fade_len)
        envelope[-fade_len:] = np.linspace(1, 0, fade_len)

    return wave * envelope * volume


def syllable_to_sound(syllable: str, settings: VoiceSettings) -> np.ndarray:
    """하나의 더리어 음절을 짧은 음성 파형으로 변환한다."""
    pitch = settings.pitch_shift
    speed = settings.speed
    vib = settings.vibrato_depth

    if syllable == "pause":
        return np.zeros(int(SAMPLE_RATE * 0.12 * speed))

    if syllable == "excited":
        freqs = [880, 1040, 1280]
        duration = 0.07 * speed
    elif syllable == "question":
        freqs = [650, 780, 950]
        duration = 0.09 * speed
    else:
        base = BASE_FREQS.get(syllable, 720)
        freqs = [base]
        duration = 0.09 * speed

    chunks = [
        generate_tone(freq * pitch, duration, vibrato_depth=vib) for freq in freqs
    ]
    return np.concatenate(chunks)


# ---------------------------------------------------------------------------
# 5. 이펙트 (에코, 리버브)
# ---------------------------------------------------------------------------

def add_echo(wave: np.ndarray, delay: float = 0.12, decay: float = 0.35) -> np.ndarray:
    """2탭 에코를 더한다."""
    delay_samples = int(SAMPLE_RATE * delay)
    out = np.zeros(len(wave) + delay_samples * 2)
    out[: len(wave)] += wave
    out[delay_samples : delay_samples + len(wave)] += wave * decay
    out[delay_samples * 2 : delay_samples * 2 + len(wave)] += wave * decay * 0.5
    return out


def add_reverb(wave: np.ndarray) -> np.ndarray:
    """간단한 임펄스 응답 기반 리버브."""
    impulse = np.zeros(int(SAMPLE_RATE * 0.35))
    impulse[0] = 1.0
    for i in range(1, 12):
        d = int(i * SAMPLE_RATE * 0.025)
        if d < len(impulse):
            impulse[d] = 0.5 / i

    reverb = np.convolve(wave, impulse, mode="full")
    reverb = reverb / (np.max(np.abs(reverb)) + 1e-9)
    return reverb * 0.8


# ---------------------------------------------------------------------------
# 6. 메인 파이프라인
# ---------------------------------------------------------------------------

def make_derry_voice(
    text: str,
    emotion: str = "normal",
    output_path: str = "derry_voice.wav",
    syllables: list[str] | None = None,
    seed: int | None = None,
) -> str:
    """텍스트 + 감정으로 더리 목소리 wav를 생성한다.

    Returns:
        저장된 파일 경로.
    """
    settings = get_voice_settings(emotion)

    derry_syllables = text_to_derry_syllables(text, syllables=syllables, seed=seed)

    sounds: list[np.ndarray] = []
    inter_gap = np.zeros(int(SAMPLE_RATE * 0.025 * settings.speed))
    for syl in derry_syllables:
        sounds.append(syllable_to_sound(syl, settings))
        sounds.append(inter_gap)

    if not sounds:
        sounds = [np.zeros(int(SAMPLE_RATE * 0.1))]

    wave = np.concatenate(sounds)
    wave = add_echo(wave, delay=settings.echo_delay, decay=settings.echo_decay)
    wave = add_reverb(wave)

    # 클리핑 방지 + 살짝 헤드룸 확보.
    peak = np.max(np.abs(wave)) + 1e-9
    wave = (wave / peak) * 0.95

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    sf.write(output_path, wave.astype(np.float32), SAMPLE_RATE)
    print(f"완료! 저장됨: {output_path}  (감정={emotion}, 음절수={len(derry_syllables)})")
    return output_path


# ---------------------------------------------------------------------------
# 7. CLI 진입점
# ---------------------------------------------------------------------------

def _prompt_cli() -> None:
    text = input("더리가 표현할 문장을 입력하세요: ").strip()
    if not text:
        print("문장이 비어 있어요.")
        return

    emotion = input(
        "감정 (normal/happy/sad/surprised/request) [normal]: "
    ).strip() or "normal"
    if emotion not in EMOTION_PRESETS:
        print(f"알 수 없는 감정 '{emotion}', normal로 대체합니다.")
        emotion = "normal"

    make_derry_voice(text, emotion=emotion, output_path="out/derry_voice.wav")


if __name__ == "__main__":
    _prompt_cli()
