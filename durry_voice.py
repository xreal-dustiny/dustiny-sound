"""
더리(Durry) 목소리 생성기.

파이프라인:
    입력 텍스트
        -> 감정/문장 길이 분석
        -> 뜻 없는 더리어 음절로 변환
        -> 짧은 톤 생성 (사인파 + 비브라토)
        -> 피치 시프트 (감정별)
        -> 에코 + 리버브
        -> .wav 저장

사용 예:
    python durry_voice.py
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
    waveform: str = "sine"   # "sine" | "growl" (거친 으르렁 톤)
    syllables: list[str] | None = None  # 이 감정 전용 음절 사전 (None이면 DEFAULT)


# angry 전용 으르렁 음절 사전. 낮은 주파수 + growl 파형과 함께 사용.
ANGRY_SYLLABLES: list[str] = [
    "grr", "grur", "ggar", "rrk", "krrr", "ddrk",
    "du", "ri", "mori",
]


EMOTION_PRESETS: dict[str, VoiceSettings] = {
    "normal":    VoiceSettings(pitch_shift=1.00, speed=1.00, echo_decay=0.40, echo_delay=0.12, vibrato_depth=0.015),
    "happy":     VoiceSettings(pitch_shift=1.20, speed=0.80, echo_decay=0.35, echo_delay=0.11, vibrato_depth=0.020),
    "sad":       VoiceSettings(pitch_shift=0.80, speed=1.30, echo_decay=0.55, echo_delay=0.16, vibrato_depth=0.010),
    "surprised": VoiceSettings(pitch_shift=1.40, speed=0.60, echo_decay=0.25, echo_delay=0.09, vibrato_depth=0.025),
    "request":   VoiceSettings(pitch_shift=1.10, speed=0.95, echo_decay=0.45, echo_delay=0.13, vibrato_depth=0.015),
    # 낮고 거친 으르렁. 톱니파 + AM 모듈레이션 + 노이즈로 위협적인 톤을 만든다.
    "angry":     VoiceSettings(
        pitch_shift=0.85, speed=0.75, echo_decay=0.30, echo_delay=0.07, vibrato_depth=0.040,
        waveform="growl", syllables=ANGRY_SYLLABLES,
    ),
}


def get_voice_settings(emotion: str) -> VoiceSettings:
    return EMOTION_PRESETS.get(emotion, EMOTION_PRESETS["normal"])


# ---------------------------------------------------------------------------
# 2. 더리어(Durry-eo) 사전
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
    # angry용 낮고 거친 으르렁 음절.
    "grr":  220,
    "grur": 250,
    "ggar": 300,
    "rrk":  200,
    "krrr": 180,
    "ddrk": 280,
}


# ---------------------------------------------------------------------------
# 3. 텍스트 -> 더리어 음절
# ---------------------------------------------------------------------------

# 문장 안에서 즉시 톤을 바꾸는 멀티-문자 특수 토큰.
# (긴 토큰부터 매칭되어야 하므로 dict 순서가 중요)
MULTI_CHAR_TOKENS: dict[str, str] = {
    "^^":   "cheerful",   # 기분 좋은 — 짧고 높은 톡톡 두 번
    "ㅠㅠ": "tearful",    # 슬픈 — 낮게 떨어지며 흐느낌
    "ㅜㅜ": "tearful",    # 'ㅜㅜ'도 같은 의미
    "@@":   "dizzy",      # 어지러운 — 빠르게 위아래 휘청
}


def text_to_durry_syllables(
    text: str,
    syllables: list[str] | None = None,
    seed: int | None = None,
) -> list[str]:
    """입력 텍스트를 뜻 없는 더리어 음절 시퀀스로 변환한다.

    특수 토큰:
        `!`      -> excited
        `?`      -> question
        `~`      -> joy       (즐거운 — 끝이 살짝 올라감)
        `^^`     -> cheerful  (기분 좋은 — 톡톡 두 번)
        `ㅠㅠ`   -> tearful   (슬픈 — 흐느끼며 떨어짐)
        `@@`     -> dizzy     (어지러운 — 휘청휘청)
        공백/`.` -> pause
    """
    if syllables is None:
        syllables = DEFAULT_SYLLABLES

    rng = random.Random(seed)
    result: list[str] = []

    i = 0
    syl_idx = 0  # 일반 음절 사전 순회용 인덱스 (특수 토큰은 카운트하지 않음).
    while i < len(text):
        # 멀티-문자 토큰 우선 매칭.
        matched_multi = False
        for tok, sound in MULTI_CHAR_TOKENS.items():
            if text.startswith(tok, i):
                result.append(sound)
                i += len(tok)
                matched_multi = True
                break
        if matched_multi:
            continue

        ch = text[i]
        if ch.strip() == "":
            result.append("pause")
        elif ch in ("!", "！"):
            result.append("excited")
        elif ch in ("?", "？"):
            result.append("question")
        elif ch == "~":
            result.append("joy")
        elif ch in (".", "。"):
            result.append("pause")
        else:
            idx = (syl_idx + rng.randint(0, 1)) % len(syllables)
            result.append(syllables[idx])
            syl_idx += 1
        i += 1

    return result


# ---------------------------------------------------------------------------
# 4. 톤 / 음절 생성
# ---------------------------------------------------------------------------

def _apply_envelope(wave: np.ndarray) -> np.ndarray:
    """양 끝 20ms 페이드로 클릭 노이즈 제거."""
    n = len(wave)
    envelope = np.ones(n)
    fade_len = min(int(SAMPLE_RATE * 0.02), n // 2)
    if fade_len > 0:
        envelope[:fade_len] = np.linspace(0, 1, fade_len)
        envelope[-fade_len:] = np.linspace(1, 0, fade_len)
    return wave * envelope


def generate_sweep_tone(
    freq_points: list[float],
    duration: float,
    volume: float = 0.3,
    vibrato_depth: float = 0.015,
    vibrato_rate: float = 7.0,
    waveform: str = "sine",
) -> np.ndarray:
    """freq_points 사이를 부드럽게 글리산도하는 톤.

    예: [800, 1100, 950] -> 시작 800Hz -> 중간 1100Hz -> 끝 950Hz로 미끄러진다.
    """
    n = max(int(SAMPLE_RATE * duration), 1)
    t = np.linspace(0, duration, n, endpoint=False)

    # 균등 시간 분할 위에 freq_points를 놓고 선형 보간.
    times = np.linspace(0, duration, len(freq_points))
    freq_t = np.interp(t, times, freq_points)

    vibrato = vibrato_depth * np.sin(2 * np.pi * vibrato_rate * t)
    inst_freq = freq_t * (1 + vibrato)

    # 순간 주파수를 적분해서 위상 누적.
    dt = duration / n
    phase = 2 * np.pi * np.cumsum(inst_freq) * dt

    if waveform == "growl":
        sin_wave = np.sin(phase)
        saw_wave = 2.0 * ((phase / (2 * np.pi)) % 1.0) - 1.0
        am = 1.0 + 0.45 * np.sin(2 * np.pi * 60 * t)
        wave = (0.55 * sin_wave + 0.45 * saw_wave) * am
        wave = wave + 0.18 * np.random.uniform(-1.0, 1.0, n)
        wave = np.tanh(wave * 1.6)
    else:
        wave = np.sin(phase)

    return _apply_envelope(wave) * volume


def generate_tone(
    freq: float,
    duration: float,
    volume: float = 0.3,
    vibrato_depth: float = 0.015,
    waveform: str = "sine",
) -> np.ndarray:
    """비브라토가 들어간 톤을 만든다.

    waveform:
        "sine":  깨끗한 사인파 (요정 톤)
        "growl": 사인+톱니+AM+노이즈+tanh 클리핑 — 거칠고 위협적인 으르렁
    """
    n = max(int(SAMPLE_RATE * duration), 1)
    t = np.linspace(0, duration, n, endpoint=False)

    vibrato = vibrato_depth * np.sin(2 * np.pi * 7 * t)
    phase = 2 * np.pi * freq * (1 + vibrato) * t

    if waveform == "growl":
        sin_wave = np.sin(phase)
        # 위상으로부터 톱니파 만들기 (-1~+1).
        saw_wave = 2.0 * ((phase / (2 * np.pi)) % 1.0) - 1.0
        # 60Hz AM 모듈레이션 -> 거칠게 떨리는 으르렁.
        am = 1.0 + 0.45 * np.sin(2 * np.pi * 60 * t)
        wave = (0.55 * sin_wave + 0.45 * saw_wave) * am
        # 살짝 노이즈로 거친 질감.
        wave = wave + 0.18 * np.random.uniform(-1.0, 1.0, n)
        # 부드러운 디스토션(soft clip).
        wave = np.tanh(wave * 1.6)
    else:
        wave = np.sin(phase)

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
    wf = settings.waveform

    if syllable == "pause":
        return np.zeros(int(SAMPLE_RATE * 0.12 * speed))

    # --- 표현형 글리산도 토큰 (문장 안의 미세 표정) ---

    if syllable == "joy":  # '~' — 끝이 살짝 올라가는 짧은 즐거움
        return generate_sweep_tone(
            [780 * pitch, 1050 * pitch, 980 * pitch],
            duration=0.13 * speed,
            vibrato_depth=vib * 1.5,
            vibrato_rate=7.0,
            waveform=wf,
        )

    if syllable == "cheerful":  # '^^' — 짧고 높은 톡톡 두 번 (반짝)
        d = 0.05 * speed
        gap = np.zeros(int(SAMPLE_RATE * 0.03 * speed))
        a = generate_tone(1050 * pitch, d, vibrato_depth=vib, waveform=wf)
        b = generate_tone(1250 * pitch, d, vibrato_depth=vib, waveform=wf)
        return np.concatenate([a, gap, b])

    if syllable == "tearful":  # 'ㅠㅠ' — 흐느끼며 떨어짐 (떨림 강함)
        return generate_sweep_tone(
            [700 * pitch, 580 * pitch, 480 * pitch, 420 * pitch],
            duration=0.20 * speed,
            vibrato_depth=vib * 3.0,
            vibrato_rate=5.5,
            waveform=wf,
        )

    if syllable == "dizzy":  # '@@' — 빠르게 위아래 휘청
        return generate_sweep_tone(
            [600 * pitch, 900 * pitch, 540 * pitch, 880 * pitch, 600 * pitch],
            duration=0.22 * speed,
            vibrato_depth=vib * 2.0,
            vibrato_rate=12.0,
            waveform=wf,
        )

    # --- 기존 단일-주파수 토큰 ---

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
        generate_tone(freq * pitch, duration, vibrato_depth=vib, waveform=wf)
        for freq in freqs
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

def make_durry_voice(
    text: str,
    emotion: str = "normal",
    output_path: str = "durry_voice.wav",
    syllables: list[str] | None = None,
    seed: int | None = None,
) -> str:
    """텍스트 + 감정으로 더리 목소리 wav를 생성한다.

    Returns:
        저장된 파일 경로.
    """
    settings = get_voice_settings(emotion)

    # 명시적으로 syllables가 들어오면 그걸, 아니면 감정 전용 사전 -> DEFAULT 순.
    used_syllables = syllables if syllables is not None else settings.syllables
    durry_syllables = text_to_durry_syllables(text, syllables=used_syllables, seed=seed)

    sounds: list[np.ndarray] = []
    inter_gap = np.zeros(int(SAMPLE_RATE * 0.025 * settings.speed))
    for syl in durry_syllables:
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
    print(f"완료! 저장됨: {output_path}  (감정={emotion}, 음절수={len(durry_syllables)})")
    return output_path


# ---------------------------------------------------------------------------
# 7. CLI 진입점
# ---------------------------------------------------------------------------

def _prompt_cli() -> None:
    print("힌트: 문장 안에 ~ 즐거움 / ^^ 기분좋음 / ㅠㅠ 슬픔 / @@ 어지러움 을 섞으면 그 자리 톤이 바뀌어요.")
    text = input("더리가 표현할 문장을 입력하세요: ").strip()
    if not text:
        print("문장이 비어 있어요.")
        return

    emotion = input(
        "감정 (normal/happy/sad/surprised/request/angry) [normal]: "
    ).strip() or "normal"
    if emotion not in EMOTION_PRESETS:
        print(f"알 수 없는 감정 '{emotion}', normal로 대체합니다.")
        emotion = "normal"

    make_durry_voice(text, emotion=emotion, output_path="out/durry_voice.wav")


if __name__ == "__main__":
    _prompt_cli()
