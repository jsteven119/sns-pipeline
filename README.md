# Twitter(X) 브랜드 언급 분석 파이프라인

뷰티 브랜드 3종(Bring Green / Wake Make / Bio Heulbo)의 X 언급을 수집하고
트렌드 · 인플루언서 · 감성을 자동 분석합니다.

## 파이프라인 스테이지

| Stage | 모듈 | 산출물 |
|-------|------|--------|
| 1. 수집 | `collector.py` | (in-memory DataFrame) |
| 2. 정제 | `cleaner.py` | `output/brand_mentions_YYYYMMDD.csv` |
| 3. 트렌드 시각화 | `visualizer.py` | `output/trend_YYYYMMDD.html` |
| 4. 인플루언서 필터링 | `filter.py` | `output/influencers_YYYYMMDD.csv` |
| 5. 감성 분석 | `sentiment.py` + `visualizer.py` | `output/sentiment_summary_YYYYMMDD.csv`, `output/sentiment_chart_YYYYMMDD.html` |

## 설치

```bash
# 1) Python 3.10+ 가상환경 권장
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell
# source .venv/bin/activate     # macOS / Linux

# 2) 의존성 설치
pip install -r requirements.txt
```

> `torch` 설치가 환경에 따라 무겁습니다. CPU 전용으로 더 가볍게 설치하려면
> [PyTorch 공식 설치 안내](https://pytorch.org/get-started/locally/)에서
> 환경에 맞는 명령을 받아 먼저 설치하세요.

## 환경변수

`.env.example`을 `.env`로 복사 후 X 로그인 정보를 입력합니다.

```bash
cp .env.example .env   # Windows: copy .env.example .env
```

| 변수 | 설명 |
|------|------|
| `TWITTER_USERNAME` | X 스크린네임 (`@` 제외) |
| `TWITTER_EMAIL` | 로그인 이메일 |
| `TWITTER_PASSWORD` | 로그인 비밀번호 |

> 첫 실행 시 `cookies.json`이 생성되고, 이후 실행은 쿠키를 재사용하여
> 재로그인 빈도를 줄입니다.

## 실행

```bash
python main.py
```

모든 산출물은 `output/` 폴더에 날짜 태그(YYYYMMDD)와 함께 저장됩니다.

## 설정 변경

- 브랜드/키워드: `config.BRANDS`
- 키워드당 수집 트윗 수: `config.TWEETS_PER_KEYWORD` (기본 100)
- 키워드 간 슬립: `config.KEYWORD_SLEEP_SEC` (기본 3초)
- 인플루언서 팔로워 임계치: `config.INFLUENCER_MIN_FOLLOWERS` (기본 10,000)
- 트렌드 이동평균 윈도우: `config.TREND_MA_WINDOW` (기본 7일)

## 디렉토리 구조

```
twitter_pipeline/
├── main.py
├── collector.py
├── cleaner.py
├── visualizer.py
├── filter.py
├── sentiment.py
├── config.py
├── requirements.txt
├── .env.example
├── README.md
├── cookies.json        # 첫 실행 후 자동 생성
└── output/             # 자동 생성
```
