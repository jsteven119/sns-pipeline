"""
Stage 1: twikit 기반 트윗 수집 모듈.

X(Twitter) 계정으로 로그인하여 브랜드 키워드별 최신 트윗을 비동기 수집합니다.
쿠키 파일(cookies.json)을 캐시해 재로그인을 최소화합니다.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import pandas as pd
from twikit import Client

import config

logger = logging.getLogger(__name__)


async def _login_client() -> Client:
    """
    twikit Client를 생성하고 로그인합니다.

    쿠키 파일이 있으면 우선 로드하고, 실패하면 환경변수로 로그인 후 쿠키를 저장합니다.

    Returns:
        로그인 완료된 twikit.Client 인스턴스.

    Raises:
        RuntimeError: TWITTER_USERNAME / TWITTER_EMAIL / TWITTER_PASSWORD 누락 시.
    """
    client = Client(language="en-US")

    if config.COOKIES_PATH.exists():
        try:
            client.load_cookies(str(config.COOKIES_PATH))
            logger.info("쿠키 로드 성공: %s", config.COOKIES_PATH)
            return client
        except Exception as exc:
            logger.warning("쿠키 로드 실패, 재로그인 시도: %s", exc)

    if not (config.TWITTER_USERNAME and config.TWITTER_EMAIL and config.TWITTER_PASSWORD):
        raise RuntimeError(
            "환경변수 TWITTER_USERNAME / TWITTER_EMAIL / TWITTER_PASSWORD 가 필요합니다."
        )

    await client.login(
        auth_info_1=config.TWITTER_USERNAME,
        auth_info_2=config.TWITTER_EMAIL,
        password=config.TWITTER_PASSWORD,
    )
    client.save_cookies(str(config.COOKIES_PATH))
    logger.info("로그인 후 쿠키 저장 완료: %s", config.COOKIES_PATH)
    return client


def _tweet_to_record(tweet: Any, brand: str, keyword: str) -> dict[str, Any]:
    """
    twikit Tweet 객체를 평탄한 dict 레코드로 변환합니다.

    Args:
        tweet: twikit이 반환하는 Tweet 객체.
        brand: 매핑된 브랜드 키 (예: 'bring_green').
        keyword: 검색에 사용된 원본 키워드.

    Returns:
        수집 필드를 담은 dict.
    """
    user = getattr(tweet, "user", None)
    return {
        "brand": brand,
        "keyword": keyword,
        "tweet_id": getattr(tweet, "id", None),
        "created_at": getattr(tweet, "created_at", None),
        "user_id": getattr(user, "id", None) if user else None,
        "user_screen_name": getattr(user, "screen_name", None) if user else None,
        "followers_count": getattr(user, "followers_count", 0) if user else 0,
        "text": getattr(tweet, "text", "") or "",
        "favorite_count": getattr(tweet, "favorite_count", 0) or 0,
        "retweet_count": getattr(tweet, "retweet_count", 0) or 0,
        "lang": getattr(tweet, "lang", None),
    }


async def _collect_for_keyword(
    client: Client,
    brand: str,
    keyword: str,
    target_count: int,
) -> list[dict[str, Any]]:
    """
    단일 키워드에 대해 target_count 개의 최신 트윗을 수집합니다.

    twikit의 search_tweet은 페이지 단위로 결과를 반환하므로 next()로 페이지네이션합니다.

    Args:
        client: 로그인된 twikit.Client.
        brand: 브랜드 키.
        keyword: 검색어.
        target_count: 목표 트윗 수.

    Returns:
        레코드 dict 리스트.
    """
    records: list[dict[str, Any]] = []
    try:
        result = await client.search_tweet(keyword, product=config.SEARCH_PRODUCT)
        while result and len(records) < target_count:
            for tweet in result:
                records.append(_tweet_to_record(tweet, brand, keyword))
                if len(records) >= target_count:
                    break
            if len(records) >= target_count:
                break
            try:
                result = await result.next()
            except Exception as exc:
                logger.warning("[%s/%s] 다음 페이지 로드 실패: %s", brand, keyword, exc)
                break
    except Exception as exc:
        logger.exception("[%s/%s] 검색 중 오류: %s", brand, keyword, exc)

    logger.info("[%s/%s] 수집 %d건", brand, keyword, len(records))
    return records


async def collect_all() -> pd.DataFrame:
    """
    config.BRANDS 의 모든 브랜드/키워드에 대해 트윗을 수집합니다.

    각 키워드 사이에 KEYWORD_SLEEP_SEC 만큼 지연을 둡니다.

    Returns:
        수집된 트윗 레코드 전체를 담은 pandas DataFrame. (정제 전 원본)
    """
    logger.info("=== Stage 1: 수집 시작 ===")
    client = await _login_client()

    all_records: list[dict[str, Any]] = []
    for brand, keywords in config.BRANDS.items():
        for keyword in keywords:
            records = await _collect_for_keyword(
                client, brand, keyword, config.TWEETS_PER_KEYWORD
            )
            all_records.extend(records)
            await asyncio.sleep(config.KEYWORD_SLEEP_SEC)

    df = pd.DataFrame(all_records)
    logger.info("=== Stage 1: 수집 완료 - 총 %d건 ===", len(df))
    return df
