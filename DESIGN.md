# 더리(Durry) 목소리 디자인

> Dustiny의 청결요정 캐릭터 "더리"의 목소리를 만들기 위한 설계 문서.
> 더리는 말은 못 하지만, 감정은 전달되어야 한다.

---

## 0. 컨셉 한 줄

> "먼지에서 태어난 보송한 청결요정. 말은 못 알아듣지만 감정은 100% 전해진다."

- 작고 높은 목소리
- 솜뭉치처럼 부드러운 시작음
- 말끝이 "롱~", "링~", "리리~" 하고 울림
- 기쁠 때는 반짝이는 듯한 짧은 음
- 슬플 때는 낮게 꺼지는 음
- 먼지 발견 시 "먀?!"처럼 튀는 음

---

## 1. 처리 파이프라인

```
입력 텍스트
   ↓
감정 / 문장 길이 분석
   ↓
뜻 없는 더리어(Durry-eo) 음절로 변환
   ↓
짧은 삐약/웅얼/목소리 톤 생성
   ↓
피치 올리기 (감정에 따라)
   ↓
에코 + 리버브 + 약간의 떨림(비브라토)
   ↓
.wav 파일로 저장
```

### 핵심 규칙

- 입력 문장의 **뜻을 말하지 않는다.** 길이와 감정만 반영한다.
- 더리어는 닫힌 음절 집합에서 골라낸다. (`mi`, `mya`, `po`, `ro`, `du`, `ri`, `rong` …)
- 항상 끝에 잔향이 남아야 한다. (요정 같은 느낌)

### 예시 변환

| 입력 문장 | 더리어 출력 (한글 느낌) | 음성 느낌 |
|---|---|---|
| 여기 먼지가 너무 많아! | 뽀로롱... 미먀먀! 뚜리리~ | mi-mya... po-ro-rong! du-ri-ri~ |
| 깨끗해졌어! | 미먀미먀! 두리리롱~ | 빠르고 높게, 반짝이는 잔향 |
| 앗! 먼지가 있어! | 먀?! 뽀뽀롱! | 짧고 튀는 놀란 음 |
| 나 아직 힘이 없어... | 무우... 두리... 로롱... | 낮고 느리고, 긴 리버브 |

---

## 2. 더리어(Durry-eo) 음절 사전

캐릭터 이름이 "더리"인 점을 살려서 `du`, `ri`, `duru`, `mori`가 반복되도록 한다.

### 기본 세트

```
mi, mya, po, ro, du, ri,
ba, bbo, nyu, ya, lo, rong
```

### 더 "못 알아듣는 말" 느낌 세트

```
mii, poyo, riri, nunu, bwa,
duru, nyam, lolo, moru, ppyu
```

### 캐릭터성 강한 세트 (추천)

```
du, ri, duru, mya, ppo,
rong, nyu, bbo, mori, yaa
```

→ `du-ri`, `duru`, `mori`가 반복되어 "더리" 캐릭터 정체성이 드러난다.

### `angry` 전용 으르렁 세트

```
grr, grur, ggar, rrk, krrr, ddrk,
du, ri, mori
```

낮은 주파수(180~300Hz)에서 `growl` 파형과 함께 사용 → 위협적/거친 톤.

### 특수 토큰

문장 안에 이런 특수문자가 들어가면 그 자리의 톤만 즉시 바뀐다 (감정 프리셋과 독립).

| 입력 | 토큰 | 톤 디자인 |
|---|---|---|
| 공백 / `.` / `。` | `pause` | 짧은 무음 (≈120ms) |
| `!` | `excited` | 높고 빠른 3음 (880→1040→1280Hz) |
| `?` | `question` | 끝이 올라가는 3음 (650→780→950Hz) |
| `~` | `joy` | 즐거운 짧은 글리산도 (780→1050→980Hz), 끝이 살짝 올라감 |
| `^^` | `cheerful` | 기분 좋은 톡톡 두 번 (1050Hz · 1250Hz), 짧은 간격 |
| `ㅠㅠ` (또는 `ㅜㅜ`) | `tearful` | 흐느끼며 떨어지는 글리산도 (700→580→480→420Hz), 비브라토 ×3 |
| `@@` | `dizzy` | 위아래로 휘청 (600→900→540→880→600Hz), 12Hz 빠른 떨림 |

> `joy`/`cheerful`/`tearful`/`dizzy`는 글리산도(주파수 스윕) 합성을 사용한다 (`generate_sweep_tone`).
> 일반 음절 인덱스는 특수 토큰을 카운트하지 않으므로, 사이에 특수문자를 넣어도 더리어 음절 순서는 그대로 흘러간다.

---

## 3. 음절 → 주파수 매핑

기본 톤은 사인파 + 약한 비브라토(7Hz, ±1.5%)로 생성한다.

| 음절 | 기본 주파수 (Hz) |
|---|---|
| mi | 760 |
| mya | 820 |
| po | 680 |
| ro | 720 |
| du | 620 |
| ri | 900 |
| ba | 640 |
| bbo | 700 |
| nyu | 840 |
| ya | 880 |
| lo | 660 |
| rong | 740 |

> 더 귀엽게 만들고 싶으면 전체 +20~25%. (예: `mi: 900`, `ri: 1100`)

---

## 4. 감정 시스템

| 감정 | pitch_shift | speed | echo_decay | 분위기 |
|---|---|---|---|---|
| `happy` | 1.20 | 0.80 (빠름) | 0.35 | 반짝이는 짧은 음 |
| `sad` | 0.80 | 1.30 (느림) | 0.55 | 낮게 꺼지는 음, 긴 잔향 |
| `surprised` | 1.40 | 0.60 (아주 빠름) | 0.25 | 짧고 높은 튀는 음 |
| `request` | 1.10 | 0.95 | 0.45 | 작고 부드러운 음 |
| `angry` | 0.85 | 0.75 | 0.30 | **낮고 거친 으르렁 (growl 톤)** — 무섭게 |
| `normal` | 1.00 | 1.00 | 0.40 | 기본값 |

> `angry`는 다른 감정과 다르게 `waveform="growl"` (사인+톱니+AM 모듈레이션+노이즈+tanh 클립)을 사용하고, 전용 음절 사전 `ANGRY_SYLLABLES`를 쓴다.

### 사용 예

```python
make_durry_voice("와! 깨끗해졌어!", emotion="happy")
make_durry_voice("먼지가 너무 많아...", emotion="sad")
make_durry_voice("앗! 저기 봐!", emotion="surprised")
```

---

## 5. 이펙트 체인

### 5-1. 비브라토 (떨림)

```python
vibrato = 0.015 * np.sin(2 * np.pi * 7 * t)
wave = np.sin(2 * np.pi * freq * (1 + vibrato) * t)
```

7Hz · ±1.5% — 너무 강하면 "흔들리는 외계인" 목소리가 됨.

### 5-2. 페이드 인/아웃 (envelope)

음절 양 끝 20ms를 선형 페이드 → 클릭 노이즈 방지.

### 5-3. 에코 (Echo)

- 기본: `delay=0.12s`, `decay=0.35`
- 동굴 느낌: `delay=0.16s`, `decay=0.55` (과하면 비추)
- 추천: `delay=0.14s`, `decay=0.45`

### 5-4. 리버브 (Reverb)

12개의 임펄스 탭을 25ms 간격으로 쌓아 짧고 반짝이는 잔향을 만든다.
끝값을 0.8로 살짝 줄여 자연스럽게 마감.

---

## 6. Dustiny 상황별 목소리 디자인

| 상황 | 입력 문장 (참고용) | 출력 더리어 | 감정 | 톤 방향 |
|---|---|---|---|---|
| 청소 시작 | 여기부터 치워보자! | 두리리... 뽀롱! | `happy` | 밝고 약간 높은 음, 끝을 살짝 올림 |
| 먼지 발견 | 앗! 먼지가 있어! | 먀?! 뽀뽀롱! | `surprised` | 짧고 튀는 놀란 음 |
| 청소 요청 | 이거 좀 치워줄래? | 두리... 뽀로롱? | `request` | 작고 부드러운 부탁 톤 |
| 청소 중 | 깨끗하게 닦자! | 미먀미먀, 두리~ | `happy` | 경쾌한 리듬 |
| 청소 완료 | 깨끗해졌어! | 미먀미먀! 두리리롱~ | `happy` | 빠르고 높게, 반짝이는 잔향 |
| 레벨업 | 더 강해졌어! | 뽀로롱! 두리리~! | `happy` | 상승 멜로디 |
| 보상 획득 | 야호! 선물이야! | 뽀롱~ 두리링! | `happy` | 반짝이는 짧은 음 |
| 칭찬 | 잘했어! | 미먀! 두리리! | `happy` | 따뜻하고 가벼운 톤 |
| 힘 없을 때 | 나 아직 힘이 없어... | 무우... 두리... 로롱... | `sad` | 낮은 음, 느린 리듬, 긴 리버브 |
| 대기 | 음... 뭐 할까? | 두리... 미먀...? | `normal` | 느긋한 보통 톤 |
| 화남 / 다크 사이드 | 또 먼지가 쌓였잖아!! | 그르륵... 그르ㄹ! | `angry` | **낮고 거친 으르렁** — 무서운 더리 |

### 추천 보이스 세트 (최초 10개)

```
Durry_Start_01.wav         # 청소 시작
Durry_FindDust_01.wav      # 먼지 발견
Durry_RequestClean_01.wav  # 청소 요청
Durry_Happy_01.wav         # 기쁨
Durry_LevelUp_01.wav       # 레벨업
Durry_Sad_01.wav           # 슬픔/힘 없음
Durry_Clear_01.wav         # 청소 완료
Durry_Reward_01.wav        # 보상
Durry_Waiting_01.wav       # 대기
Durry_GoodJob_01.wav       # 칭찬
Durry_Angry_01.wav         # (다크 사이드) 화남 / 무서운 으르렁
```

---

## 7. 디렉토리 구조

```
dustiny-sound/
├─ durry_voice.py          # 메인 음성 생성기
├─ generate_presets.py     # 추천 보이스 세트 일괄 생성
├─ requirements.txt        # 파이썬 의존성
├─ DESIGN.md               # (이 문서)
├─ README.md
├─ samples/                # (선택) 직접 녹음한 음절 샘플
│   ├─ mi.wav
│   ├─ mya.wav
│   ├─ ppo.wav
│   ├─ du.wav
│   ├─ ri.wav
│   └─ rong.wav
└─ out/                    # 생성된 wav 출력 폴더
    ├─ Durry_Start_01.wav
    ├─ Durry_FindDust_01.wav
    └─ ...
```

---

## 8. Unity 연동 (참고)

생성된 `.wav`는 Unity에서 그대로 사용 가능.

```
Assets/
└─ Dustiny/
   └─ Audio/
      └─ Voice/
         ├─ Durry_Start_01.wav
         ├─ Durry_FindDust_01.wav
         └─ ...
```

```csharp
using UnityEngine;

public class DurryVoicePlayer : MonoBehaviour
{
    public AudioSource audioSource;
    public AudioClip startVoice;
    public AudioClip findDustVoice;
    public AudioClip happyVoice;
    public AudioClip sadVoice;
    public AudioClip clearVoice;

    public void PlayStart()      { audioSource.PlayOneShot(startVoice); }
    public void PlayFindDust()   { audioSource.PlayOneShot(findDustVoice); }
    public void PlayHappy()      { audioSource.PlayOneShot(happyVoice); }
    public void PlaySad()        { audioSource.PlayOneShot(sadVoice); }
    public void PlayClear()      { audioSource.PlayOneShot(clearVoice); }
}
```

---

## 9. 제작 로드맵

| 단계 | 작업 | 산출물 |
|---|---|---|
| 1 | 파이썬으로 전자 요정 목소리 .wav 생성 | `durry_voice.py` |
| 2 | happy / sad / surprised / normal 4개 감정 구현 | 감정 프리셋 |
| 3 | Dustiny 상황별 문장 10개로 wav 일괄 생성 | `out/Durry_*.wav` |
| 4 | Unity에 넣고 AudioSource로 재생 테스트 | DurryVoicePlayer.cs |
| 5 | 너무 전자음 같으면 본인 목소리로 `mi/mya/du/ri/ppo/rong` 샘플 녹음 후 샘플 기반으로 교체 | `samples/*.wav` |

---

## 10. 더리어 예시 모음

```
두리리...
뽀롱!
미먀먀!
냐우롱...
뽀리리링!
두루미먀?
모롱... 모롱...
```

> "말은 못 알아듣는데 감정은 전달되는" — 그게 더리의 목소리다.
