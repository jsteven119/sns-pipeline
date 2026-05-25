"""
Twitter(X) 브랜드 언급 수집 및 분석 파이프라인의 진입점.

5개 스테이지를 순서대로 실행하며, 각 스테이지는 독립적으로 try/except로 보호되어
한 단계가 실패해도 다음 단계가 가능하면 계속 진행합니다.
"""
from __future__ import annotations

import asyncio
import logging
import sys

import pandas as pd
from dotenv import load_dotenv

# .env는 config import 전에 로드해야 환경변수가 반영됩니다.
load_dotenv()

import cleaner  # noqa: E402
import collector  # noqa: E402
import filter as influencer_filter  # noqa: E402  ('filter'는 빌트인이므로 별칭 사용)
import sentiment  # noqa: E402
import visualizer  # noqa: E402


def _configure_logging() -> None:
    """루트 로거에 통일된 포맷의 콘솔 핸들러를 설정합니다."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )


async def main() -> None:
    """
    전체 파이프라인을 순차 실행합니다.

    Stage 1: 수집 (실패 시 이후 단계 모두 스킵)
    Stage 2: 정제 (실패 시 이후 단계 스킵)
    Stage 3: 트렌드 시각화
    Stage 4: 인플루언서 필터링
    Stage 5: 감성 분석 + 시각화
    """
    _configure_logging()
    logger = logging.getLogger("pipeline")
    logger.info("###### Twitter 브랜드 분석 파이프라인 시작 ######")

    # Stage 1
    raw: pd.DataFrame
    try:
        raw = await collector.collect_all()
    except Exception:
        logger.exception("Stage 1 실패 - 후속 단계를 모두 스킵합니다.")
        return

    if raw.empty:
        logger.warning("수집 결과가 비어있어 후속 단계를 스킵합니다.")
        return

    # Stage 2
    cleaned: pd.DataFrame
    try:
        cleaned, _ = cleaner.clean_and_save(raw)
    except Exception:
        logger.exception("Stage 2 실패 - 후속 단계를 스킵합니다.")
        return

    if cleaned.empty:
        logger.warning("정제 후 데이터가 비어있어 후속 단계를 스킵합니다.")
        return

    # Stage 3
    try:
        visualizer.plot_trend(cleaned)
    except Exception:
        logger.exception("Stage 3 (트렌드 시각화) 실패 - 다음 단계 계속.")

    # Stage 4
    try:
        influencer_filter.extract_influencers(cleaned)
    except Exception:
        logger.exception("Stage 4 (인플루언서 필터링) 실패 - 다음 단계 계속.")

    # Stage 5
    try:
        _, summary, _ = sentiment.analyze(cleaned)
        if not summary.empty:
            visualizer.plot_sentiment_distribution(summary)
    except Exception:
        logger.exception("Stage 5 (감성 분석) 실패.")

    logger.info("###### 파이프라인 종료 ######")


if __name__ == "__main__":
    asyncio.run(main())
