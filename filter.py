"""
Stage 4: 인플루언서 필터링 및 집계 모듈.

팔로워 임계치 이상 계정만 추출하고 계정별 활동을 집계해 CSV로 저장합니다.
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

import config

logger = logging.getLogger(__name__)


def extract_influencers(df: pd.DataFrame) -> tuple[pd.DataFrame, Path | None]:
    """
    팔로워 수가 INFLUENCER_MIN_FOLLOWERS 이상인 계정만 추려서 집계합니다.

    집계 컬럼: user_screen_name, followers_count, mention_count,
              total_favorites, total_retweets, brands(언급한 브랜드 set)

    Args:
        df: 정제된 트윗 DataFrame.

    Returns:
        (집계 DataFrame, 저장 경로). 빈 결과면 경로는 None.
    """
    logger.info("=== Stage 4: 인플루언서 필터링 시작 ===")
    if df.empty:
        logger.warning("인플루언서 필터링 입력 데이터가 비어있습니다.")
        return pd.DataFrame(), None

    target = df[df["followers_count"] >= config.INFLUENCER_MIN_FOLLOWERS].copy()
    if target.empty:
        logger.info(
            "팔로워 %d 이상 계정이 없습니다.", config.INFLUENCER_MIN_FOLLOWERS
        )
        return pd.DataFrame(), None

    agg = (
        target.groupby("user_screen_name")
        .agg(
            followers_count=("followers_count", "max"),
            mention_count=("tweet_id", "count"),
            total_favorites=("favorite_count", "sum"),
            total_retweets=("retweet_count", "sum"),
            brands=("brand", lambda s: ",".join(sorted(set(s)))),
        )
        .reset_index()
        .sort_values("followers_count", ascending=False)
    )

    out_path = config.output_path("influencers_{tag}.csv")
    agg.to_csv(out_path, index=False, encoding="utf-8-sig")
    logger.info(
        "=== Stage 4: 인플루언서 %d명 추출 완료 -> %s ===", len(agg), out_path
    )
    return agg, out_path
