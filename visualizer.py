"""
Stage 3 & 5: plotly 기반 시각화 모듈.

- plot_trend(): 브랜드별 일별 언급량 라인 차트 + 7일 이동평균
- plot_sentiment_distribution(): 브랜드별 감성 누적 막대 차트
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

import config

logger = logging.getLogger(__name__)

# 브랜드별 색상 팔레트
_BRAND_COLORS: dict[str, str] = {
    "bring_green": "#2ECC71",
    "wake_make": "#9B59B6",
    "bio_heulbo": "#3498DB",
}

# 감성별 색상
_SENTIMENT_COLORS: dict[str, str] = {
    "Positive": "#2ECC71",
    "Neutral": "#95A5A6",
    "Negative": "#E74C3C",
}


def plot_trend(df: pd.DataFrame) -> Path | None:
    """
    브랜드별 일별 언급량 추세를 인터랙티브 라인 차트로 저장합니다.

    7일 이동평균선을 점선으로 함께 표시합니다.

    Args:
        df: 정제된 트윗 DataFrame. (brand, date_only 컬럼 필수)

    Returns:
        저장된 HTML 파일 경로. 데이터 부족 시 None.
    """
    logger.info("=== Stage 3: 트렌드 시각화 시작 ===")
    if df.empty or "date_only" not in df.columns:
        logger.warning("트렌드 시각화 입력 데이터가 비어있습니다.")
        return None

    daily = (
        df.groupby(["brand", "date_only"])
        .size()
        .reset_index(name="mentions")
        .sort_values(["brand", "date_only"])
    )

    fig = go.Figure()
    for brand, sub in daily.groupby("brand"):
        sub = sub.sort_values("date_only").copy()
        color = _BRAND_COLORS.get(brand, None)

        # 실제 언급량
        fig.add_trace(
            go.Scatter(
                x=sub["date_only"],
                y=sub["mentions"],
                mode="lines+markers",
                name=brand,
                line=dict(color=color, width=2),
            )
        )

        # 7일 이동평균
        sub["ma"] = (
            sub["mentions"].rolling(window=config.TREND_MA_WINDOW, min_periods=1).mean()
        )
        fig.add_trace(
            go.Scatter(
                x=sub["date_only"],
                y=sub["ma"],
                mode="lines",
                name=f"{brand} ({config.TREND_MA_WINDOW}D MA)",
                line=dict(color=color, width=1, dash="dash"),
                opacity=0.6,
            )
        )

    fig.update_layout(
        title="브랜드별 일별 언급 수 (Twitter/X)",
        xaxis_title="날짜",
        yaxis_title="언급 수",
        hovermode="x unified",
        template="plotly_white",
    )

    out_path = config.output_path("trend_{tag}.html")
    fig.write_html(str(out_path), include_plotlyjs="cdn")
    logger.info("=== Stage 3: 트렌드 시각화 완료 -> %s ===", out_path)
    return out_path


def plot_sentiment_distribution(summary: pd.DataFrame) -> Path | None:
    """
    브랜드별 감성 분포를 누적 막대 차트로 저장합니다.

    Args:
        summary: brand, sentiment, count 컬럼을 가진 DataFrame.

    Returns:
        저장된 HTML 파일 경로. 데이터 부족 시 None.
    """
    logger.info("=== Stage 5: 감성 분포 시각화 시작 ===")
    if summary.empty:
        logger.warning("감성 분포 입력 데이터가 비어있습니다.")
        return None

    pivot = (
        summary.pivot(index="brand", columns="sentiment", values="count")
        .fillna(0)
        .astype(int)
    )

    fig = go.Figure()
    for sentiment in ("Positive", "Neutral", "Negative"):
        if sentiment not in pivot.columns:
            continue
        fig.add_trace(
            go.Bar(
                x=pivot.index,
                y=pivot[sentiment],
                name=sentiment,
                marker_color=_SENTIMENT_COLORS[sentiment],
            )
        )

    fig.update_layout(
        title="브랜드별 감성 분포",
        xaxis_title="브랜드",
        yaxis_title="트윗 수",
        barmode="stack",
        template="plotly_white",
    )

    out_path = config.output_path("sentiment_chart_{tag}.html")
    fig.write_html(str(out_path), include_plotlyjs="cdn")
    logger.info("=== Stage 5: 감성 분포 시각화 완료 -> %s ===", out_path)
    return out_path
