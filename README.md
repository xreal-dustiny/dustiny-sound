# dustiny-sound

Dustiny의 청결요정 캐릭터 **더리(Durry)** 의 목소리를 만드는 레포지토리.

> 더리는 말은 못 하지만, 감정은 전달되어야 한다.
> 입력한 문장의 **뜻**은 버리고, **길이와 감정**만 살린 더리어(Durry-eo) 음성을 .wav로 만든다.

자세한 컨셉과 디자인은 [`DESIGN.md`](./DESIGN.md) 참고.

---

## 파이프라인

```
입력 텍스트
   ↓
감정 / 문장 길이 분석
   ↓
뜻 없는 더리어 음절로 변환
   ↓
짧은 톤 생성 (사인파 + 비브라토)
   ↓
피치 시프트 (감정별)
   ↓
에코 + 리버브
   ↓
.wav 저장
```

---

## 설치

```bash
git clone <this-repo>
cd dustiny-sound

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

---

## 사용법

### 1. 한 문장만 인터랙티브하게 생성

```bash
python durry_voice.py
```

```
더리가 표현할 문장을 입력하세요: 여기 먼지가 너무 많아!
감정 (normal/happy/sad/surprised/request) [normal]: surprised
완료! 저장됨: out/durry_voice.wav  (감정=surprised, 음절수=12)
```

### 2. 코드에서 직접 호출

```python
from durry_voice import make_durry_voice

make_durry_voice("와! 깨끗해졌어!", emotion="happy",     output_path="out/clear.wav")
make_durry_voice("먼지가 너무 많아...", emotion="sad",    output_path="out/tired.wav")
make_durry_voice("앗! 저기 봐!",       emotion="surprised", output_path="out/find.wav")
```

지원 감정: `normal`, `happy`, `sad`, `surprised`, `request`, `angry` (낮고 거친 으르렁 — 무서운 더리)

문장 안에 특수문자를 섞으면 그 자리만 톤이 바뀐다:

| 입력 | 효과 |
|---|---|
| `~` | 즐거움 — 끝이 살짝 올라감 |
| `^^` | 기분좋음 — 짧은 톡톡 두 번 |
| `ㅠㅠ` / `ㅜㅜ` | 슬픔 — 흐느끼며 낮게 떨어짐 |
| `@@` | 어지러움 — 위아래로 휘청 |
| `!` | 흥분 |
| `?` | 의문 (끝 올림) |

### 3. Dustiny 추천 보이스 세트 일괄 생성

```bash
python generate_presets.py
```

`out/` 폴더에 10개 .wav가 만들어진다.

```
out/Durry_Start_01.wav        # 청소 시작
out/Durry_FindDust_01.wav     # 먼지 발견
out/Durry_RequestClean_01.wav # 청소 요청
out/Durry_Happy_01.wav        # 기쁨
out/Durry_LevelUp_01.wav      # 레벨업
out/Durry_Sad_01.wav          # 슬픔
out/Durry_Clear_01.wav        # 청소 완료
out/Durry_Reward_01.wav       # 보상
out/Durry_Waiting_01.wav      # 대기
out/Durry_GoodJob_01.wav      # 칭찬
out/Durry_Angry_01.wav        # 화남 (무서운 으르렁 톤)
```

---

## 디렉토리 구조

```
dustiny-sound/
├─ durry_voice.py         # 더리 목소리 생성기 (메인 라이브러리 + CLI)
├─ generate_presets.py    # Dustiny 추천 보이스 세트 일괄 생성
├─ requirements.txt       # 파이썬 의존성
├─ DESIGN.md              # 컨셉 / 파이프라인 / 감정 매핑 디자인 문서
├─ README.md
└─ out/                   # 생성된 .wav 출력 폴더 (자동 생성)
```

---

## 튜닝 가이드 (요약)

| 원하는 변화 | 어디를 만지나 |
|---|---|
| 더 귀엽게 (더 작은 목소리) | `durry_voice.py`의 `BASE_FREQS` 전체 +20~25% |
| 더 울려퍼지게 | `EMOTION_PRESETS`의 `echo_decay` ↑, `echo_delay` ↑ |
| 더 "못 알아듣는 말"처럼 | `DEFAULT_SYLLABLES`를 더 이상한 음절로 교체 |
| 더 떨리는 목소리 | `vibrato_depth` ↑ (0.015 → 0.025) |
| 캐릭터성 강조 | 음절에 `du`, `ri`, `duru`, `mori` 비율 ↑ |

전체 디자인 가이드는 [`DESIGN.md`](./DESIGN.md)를 참고.

---

## 다음 단계

1. 위 스크립트로 전자 요정 톤의 베이스 보이스 세트 확보.
2. Unity의 `Assets/Dustiny/Audio/Voice/`에 .wav를 그대로 투입, `AudioSource.PlayOneShot`으로 재생.
3. 전자음이 거슬리면 본인 목소리로 `mi / mya / du / ri / ppo / rong` 음절을 직접 녹음한 뒤, 샘플 기반 합성으로 교체.
