# anomaly_scanner/domain/models.py
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict


class DomainError(Exception):
    """Базовое исключение доменного слоя (чистая бизнес-логика)."""
    pass


@dataclass(frozen=True)
class OrderBookLevel:
    """
    Один уровень стакана.

    volume уже приведён к единому измерению (например, USD) на уровне инфраструктуры.
    Домен ничего не знает о валюте, он работает только с числами.
    """
    price: float
    volume: float  # e.g. price * size в USD/USDT


@dataclass(frozen=True)
class SymbolOrderBookSnapshot:
    """
    Снепшот стакана по одному инструменту.
    """
    symbol: str
    bids: List[OrderBookLevel]
    asks: List[OrderBookLevel]


@dataclass(frozen=True)
class AnomalyThresholds:
    """
    Value Object с результатами калибровки аномалий.

    ratio_threshold = N (множитель аномальности относительно локальной медианы)
    symbol_medians[symbol] = локальная медиана по стакану инструмента
    symbol_thresholds[symbol] = X = symbol_medians[symbol] * N
    """
    percentile: float
    ratio_threshold: float  # N
    symbol_medians: Dict[str, float]
    symbol_thresholds: Dict[str, float]