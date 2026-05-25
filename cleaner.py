"""
Stage 2: 수집된 원본 트윗 DataFrame을 정제하고 CSV로 저장합니다.

- (user_screen_name, text) 기준 중복 제거
- ja/ko/en 언어 필터
- created_at 파싱 및 date_only 컬럼 추가
- CSV 저장 (UTF-8 BOM)
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

import config

logger = logging.getLogger(__name__)


def clean_and_save(df: pd.DataFrame) -> tuple[pd.DataFrame, Path]:
    """
    원본 트윗 DataFrame을 정제하고 CSV로 저장합니다.

    Args:
        df: collector.collect_all() 결과 DataFrame.

    Returns:
        (정제된 DataFrame, 저장된 CSV 경로) 튜플.
    """
    logger.info("=== Stage 2: 정제 시작 (입력 %d건) ===", len(df))

    if df.empty:
        logger.warning("입력 DataFrame이 비어있습니다. 빈 결과를 저장합니다.")
        out_path = config.output_path("brand_mentions_{tag}.csv")
        df.to_csv(out_path, index=False, encoding="utf-8-sig")
        return df, out_path

    cleaned = df.copy()

    # 1) 중복 제거
    before = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["user_screen_name", "text"], keep="first")
    logger.info("중복 제거: %d -> %d", before, len(cleaned))

    # 2) 언어 필터
    before = len(cleaned)
    cleaned = cleaned[cleaned["lang"].isin(config.ALLOWED_LANGUAGES)]
    logger.info(
        "언어 필터 (%s): %d -> %d",
        ",".join(config.ALLOWED_LANGUAGES),
        before,
        len(cleaned),
    )

    # 3) 날짜 파싱
    cleaned["created_at"] = pd.to_datetime(
        cleaned["created_at"], errors="coerce", utc=True
    )
    cleaned = cleaned.dropna(subset=["created_at"])
    cleaned["date_only"] = cleaned["created_at"].dt.date

    # 4) 숫자 컬럼 보정
    for col in ("followers_count", "favorite_count", "retweet_count"):
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce").fillna(0).astype(int)

    cleaned = cleaned.reset_index(drop=True)

    # 5) 저장
    out_path = config.output_path("brand_mentions_{tag}.csv")
    cleaned.to_csv(out_path, index=False, encoding="utf-8-sig")
    logger.info("=== Stage 2: 정제 완료 (%d건) -> %s ===", len(cleaned), out_path)
    return cleaned, out_path
