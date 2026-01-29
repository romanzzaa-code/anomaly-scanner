# anomaly_scanner/domain/services.py
from __future__ import annotations

import math
from typing import Dict, List

from .models import (
    OrderBookLevel,
    SymbolOrderBookSnapshot,
    AnomalyThresholds,
    DomainError,
)


def _median(values: List[float]) -> float:
    if not values:
        raise ValueError("Cannot compute median of empty list")
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    mid = n // 2
    if n % 2 == 1:
        return sorted_vals[mid]
    return (sorted_vals[mid - 1] + sorted_vals[mid]) / 2.0


def _percentile(values: List[float], percentile: float) -> float:
    """
    Расчёт перцентиля с линейной интерполяцией.

    percentile: от 0 до 100.
    """
    if not values:
        raise ValueError("Cannot compute percentile of empty list")
    if not (0 <= percentile <= 100):
        raise ValueError("Percentile must be between 0 and 100")

    sorted_vals = sorted(values)
    n = len(sorted_vals)
    if n == 1:
        return sorted_vals[0]

    # индекс в [0, n-1]
    k = (percentile / 100.0) * (n - 1)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    d0 = sorted_vals[f] * (c - k)
    d1 = sorted_vals[c] * (k - f)
    return d0 + d1


class NormalizationService:
    """
    Чистая доменная служба нормализации объёмов и поиска аномалий.

    Ключевые инварианты:
    - НЕЛЬЗЯ сравнивать абсолютные объёмы в USD между разными монетами.
    - Сначала считаем локальную медиану по каждой монете.
    - Далее превращаем уровни в Ratio = level_volume / local_median.
    - Агрегируем все Ratio по всем монетам и ищем перцентиль => множитель N.
    """

    def __init__(self, min_levels_per_symbol: int = 5):
        """
        :param min_levels_per_symbol: минимальное количество уровней
                                      для использования инструмента в статистике.
        """
        self._min_levels_per_symbol = min_levels_per_symbol

    def calibrate_thresholds(
        self,
        order_books: Dict[str, SymbolOrderBookSnapshot],
        percentile: float,
    ) -> AnomalyThresholds:
        if not order_books:
            raise DomainError("No order books provided for calibration")

        symbol_medians: Dict[str, float] = {}
        ratios: List[float] = []

        # 1–3. Локальная нормализация и расчёт Ratio
        for symbol, snapshot in order_books.items():
            all_levels: List[OrderBookLevel] = snapshot.bids + snapshot.asks
            volumes = [lvl.volume for lvl in all_levels if lvl.volume > 0]

            if len(volumes) < self._min_levels_per_symbol:
                # Слишком мало данных по инструменту — исключаем из статистики
                continue

            try:
                local_median = _median(volumes)
            except ValueError:
                continue

            if local_median <= 0:
                continue

            symbol_medians[symbol] = local_median

            # Ratio = LevelVolume / LocalMedian
            for v in volumes:
                ratios.append(v / local_median)

        if not symbol_medians:
            raise DomainError(
                "No symbols passed quality filters (median computation)"
            )

        if not ratios:
            raise DomainError("No ratios computed, cannot calibrate")

        # 5. Поиск порога по общим Ratio
        try:
            ratio_threshold = _percentile(ratios, percentile)
        except ValueError as exc:
            raise DomainError(str(exc)) from exc

        # 6. Расчёт X для каждой монеты
        symbol_thresholds: Dict[str, float] = {
            symbol: median * ratio_threshold
            for symbol, median in symbol_medians.items()
        }

        return AnomalyThresholds(
            percentile=percentile,
            ratio_threshold=ratio_threshold,
            symbol_medians=symbol_medians,
            symbol_thresholds=symbol_thresholds,
        )