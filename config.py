"""
파이프라인 전역 설정 모듈.

브랜드/키워드 매핑, 출력 경로, 수집 파라미터 등 상수만 정의합니다.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# 브랜드 및 검색 키워드
# ---------------------------------------------------------------------------
BRANDS: dict[str, list[str]] = {
    "bring_green": ["Bring Green", "ブリンググリーン", "브링그린"],
    "wake_make": ["Wake Make", "ウェイクメイク", "웨이크메이크"],
    "bio_heulbo": ["Bio Heulbo", "バイオヒュルボ", "바이오흘보"],
}

# ---------------------------------------------------------------------------
# 수집 파라미터
# ---------------------------------------------------------------------------
TWEETS_PER_KEYWORD: int = 100            # 키워드당 수집할 트윗 수
KEYWORD_SLEEP_SEC: float = 3.0           # 키워드 간 요청 간격 (초)
SEARCH_PRODUCT: str = "Latest"           # twikit search_tweet product
ALLOWED_LANGUAGES: tuple[str, ...] = ("ja", "ko", "en")

# 인플루언서 기준
INFLUENCER_MIN_FOLLOWERS: int = 10_000

# 트렌드 이동평균 윈도우
TREND_MA_WINDOW: int = 7

# 감성 분석 모델
SENTIMENT_MODEL: str = "cardiffnlp/twitter-xlm-roberta-base-sentiment"

# ---------------------------------------------------------------------------
# 경로 및 파일명
# ---------------------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent
OUTPUT_DIR: Path = BASE_DIR / "output"
COOKIES_PATH: Path = BASE_DIR / "cookies.json"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def today_tag() -> str:
    """YYYYMMDD 형식의 오늘 날짜 문자열을 반환합니다."""
    return datetime.now().strftime("%Y%m%d")


def output_path(template: str) -> Path:
    """
    출력 파일 경로를 생성합니다.

    Args:
        template: '{tag}' 자리표시자를 포함한 파일명 템플릿. 예: 'trend_{tag}.html'

    Returns:
        OUTPUT_DIR 하위의 절대 경로.
    """
    return OUTPUT_DIR / template.format(tag=today_tag())


# ---------------------------------------------------------------------------
# 환경변수
# ---------------------------------------------------------------------------
TWITTER_USERNAME: str | None = os.getenv("TWITTER_USERNAME")
TWITTER_EMAIL: str | None = os.getenv("TWITTER_EMAIL")
TWITTER_PASSWORD: str | None = os.getenv("TWITTER_PASSWORD")
