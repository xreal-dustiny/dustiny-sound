"""
Dustiny에 들어갈 더리 보이스 프리셋을 일괄 생성한다.

사용:
    python generate_presets.py

결과:
    out/Derry_Start_01.wav
    out/Derry_FindDust_01.wav
    out/Derry_RequestClean_01.wav
    out/Derry_Happy_01.wav
    out/Derry_LevelUp_01.wav
    out/Derry_Sad_01.wav
    out/Derry_Clear_01.wav
    out/Derry_Reward_01.wav
    out/Derry_Waiting_01.wav
    out/Derry_GoodJob_01.wav
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from derry_voice import make_derry_voice


@dataclass
class VoicePreset:
    filename: str       # 출력 파일명 (확장자 포함)
    text: str           # 더리가 "표현"할 원문 (실제로는 더리어로 변환됨)
    emotion: str        # normal / happy / sad / surprised / request
    seed: int | None = None  # 재현성을 위한 시드 (None이면 매번 다른 결과)


PRESETS: list[VoicePreset] = [
    VoicePreset("Derry_Start_01.wav",         "여기부터 치워보자!",            "happy",     seed=1),
    VoicePreset("Derry_FindDust_01.wav",      "앗! 먼지가 있어!",              "surprised", seed=2),
    VoicePreset("Derry_RequestClean_01.wav",  "이거 좀 치워줄래?",             "request",   seed=3),
    VoicePreset("Derry_Happy_01.wav",         "기분이 좋아!",                  "happy",     seed=4),
    VoicePreset("Derry_LevelUp_01.wav",       "더 강해졌어!",                  "happy",     seed=5),
    VoicePreset("Derry_Sad_01.wav",           "나 아직 힘이 없어...",          "sad",       seed=6),
    VoicePreset("Derry_Clear_01.wav",         "깨끗해졌어!",                   "happy",     seed=7),
    VoicePreset("Derry_Reward_01.wav",        "야호! 선물이야!",               "happy",     seed=8),
    VoicePreset("Derry_Waiting_01.wav",       "음... 뭐 할까?",                "normal",    seed=9),
    VoicePreset("Derry_GoodJob_01.wav",       "잘했어!",                       "happy",     seed=10),
]


def generate_all(out_dir: str = "out") -> None:
    os.makedirs(out_dir, exist_ok=True)
    for preset in PRESETS:
        path = os.path.join(out_dir, preset.filename)
        make_derry_voice(
            preset.text,
            emotion=preset.emotion,
            output_path=path,
            seed=preset.seed,
        )
    print(f"\n총 {len(PRESETS)}개 보이스 생성 완료 -> {out_dir}/")


if __name__ == "__main__":
    generate_all()
