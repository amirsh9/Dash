"""Utility helpers shared across Dash pages."""

from __future__ import annotations

import math
from typing import Any

import plotly.graph_objects as go


GREGORIAN_MONTHS_FA = {
    1: "ژانویه",
    2: "فوریه",
    3: "مارس",
    4: "آوریل",
    5: "مه",
    6: "ژوئن",
    7: "ژوئیه",
    8: "اوت",
    9: "سپتامبر",
    10: "اکتبر",
    11: "نوامبر",
    12: "دسامبر",
}


def format_currency(value: float | None, currency: str = "USD") -> str:
    """Return a compact currency string."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    suffixes = ["", "K", "M", "B", "T"]
    index = 0
    scaled = float(value)
    while abs(scaled) >= 1000 and index < len(suffixes) - 1:
        scaled /= 1000
        index += 1
    return f"${scaled:,.1f}{suffixes[index]}"


def format_number(value: float | int | None) -> str:
    if value is None:
        return "—"
    return f"{value:,}"


def format_percentage(value: float | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    return f"{value * 100:,.1f}%"


def build_empty_figure(
    title: str,
    yaxis_title: str | None = None,
    message: str = "داده‌ای برای نمایش وجود ندارد",
) -> go.Figure:
    """Create a standardized empty Plotly figure used when datasets are empty."""
    fig = go.Figure()
    fig.update_layout(
        title=title,
        yaxis_title=yaxis_title,
        template="plotly_dark",
        annotations=[
            {
                "text": message,
                "xref": "paper",
                "yref": "paper",
                "x": 0.5,
                "y": 0.5,
                "showarrow": False,
                "font": {"color": "#BBBBBB", "size": 14},
            }
        ],
    )
    return fig


def coerce_optional_int(value: Any) -> int | None:
    """Safely cast a value to int, returning None for empty inputs."""
    if value in (None, "", "null", "all"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
