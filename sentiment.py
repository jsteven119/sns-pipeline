"""
Stage 5: 다국어 트윗 감성 분석 모듈.

cardiffnlp/twitter-xlm-roberta-base-sentiment 모델로 ja/ko/en 트윗에
Positive / Neutral / Negative 레이블과 score를 부여합니다.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

import config

logger = logging.getLogger(__name__)

# 모델 원본 레이블 매핑 (cardiffnlp 모델은 LABEL_0/1/2 또는 negative/neutral/positive)
_LABEL_MAP: dict[str, str] = {
    "LABEL_0": "Negative",
    "LABEL_1": "Neutral",
    "LABEL_2": "Positive",
    "negative": "Negative",
    "neutral": "Neutral",
    "positive": "Positive",
}

_URL_RE = re.compile(r"https?://\S+")
_MENTION_RE = re.compile(r"@\w+")
_WS_RE = re.compile(r"\s+")


def _preprocess(text: str) -> str:
    """
    cardiffnlp 모델 권장 전처리: URL/@멘션 정규화, 공백 정리.

    Args:
        text: 원본 트윗 본문.

    Returns:
        정규화된 텍스트.
    """
    if not isinstance(text, str):
        return ""
    text = _URL_RE.sub("http", text)
    text = _MENTION_RE.sub("@user", text)
    return _WS_RE.sub(" ", text).strip()


@lru_cache(maxsize=1)
def _load_pipeline():
    """
    transformers pipeline을 lazy-load 합니다.

    Returns:
        sentiment-analysis pipeline 객체.
    """
    from transformers import pipeline  # 지연 import (실행 시점에만 로드)

    logger.info("감성 모델 로드 중: %s", config.SENTIMENT_MODEL)
    return pipeline(
        "sentiment-analysis",
        model=config.SENTIMENT_MODEL,
        tokenizer=config.SENTIMENT_MODEL,
        truncation=True,
    )


def analyze(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, Path | None]:
    """
    트윗 DataFrame에 감성 레이블/점수를 추가하고 브랜드별 요약을 생성합니다.

    Args:
        df: 정제된 트윗 DataFrame (text, brand 컬럼 필수).

    Returns:
        (감성 컬럼이 추가된 원본 DataFrame, 브랜드×감성 요약 DataFrame, 요약 CSV 경로).
        빈 입력이면 경로는 None.
    """
    logger.info("=== Stage 5: 감성 분석 시작 (입력 %d건) ===", len(df))

    if df.empty:
        logger.warning("감성 분석 입력 데이터가 비어있습니다.")
        return df, pd.DataFrame(), None

    clf = _load_pipeline()

    texts = [_preprocess(t) for t in df["text"].fillna("").tolist()]
    # 빈 문자열은 모델에서 에러가 날 수 있어 공백 한 칸으로 치환
    texts = [t if t else " " for t in texts]

    try:
        results = clf(texts, batch_size=16)
    except Exception as exc:
        logger.exception("감성 분석 추론 실패: %s", exc)
        return df, pd.DataFrame(), None

    labels: list[str] = []
    scores: list[float] = []
    for r in results:
        raw_label = r.get("label", "")
        labels.append(_LABEL_MAP.get(raw_label, raw_label.title()))
        scores.append(float(r.get("score", 0.0)))

    annotated = df.copy()
    annotated["sentiment"] = labels
    annotated["sentiment_score"] = scores

    summary = (
        annotated.groupby(["brand", "sentiment"])
        .size()
        .reset_index(name="count")
        .sort_values(["brand", "sentiment"])
    )

    out_path = config.output_path("sentiment_summary_{tag}.csv")
    summary.to_csv(out_path, index=False, encoding="utf-8-sig")

    logger.info(
        "=== Stage 5: 감성 분석 완료 (%d건 분석, 요약 %d행) -> %s ===",
        len(annotated),
        len(summary),
        out_path,
    )
    return annotated, summary, out_path
