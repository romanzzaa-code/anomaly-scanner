# anomaly_scanner/application/dto.py
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class AnomalyCalibrationParams(BaseModel):
    """
    Входные параметры use case'а калибровки.
    """
    percentile: float = Field(
        99.0, description="Перцентиль по Ratio, например P99"
    )
    orderbook_depth: int = Field(
        50, description="Число уровней стакана (per side), запрашиваемых у биржи"
    )
    max_symbols: Optional[int] = Field(
        None,
        description="Ограничение количества символов для калибровки (для отладки или ограничения нагрузки)",
    )


class SymbolThresholdDTO(BaseModel):
    """
    DTO порога аномалии для конкретного инструмента.
    """
    symbol: str
    median_volume: float
    anomaly_threshold: float  # X = median_volume * N


class CalibrationResultDTO(BaseModel):
    """
    DTO общего результата калибровки.
    """
    percentile: float
    ratio_threshold: float  # N
    symbols: List[SymbolThresholdDTO]

    total_input_symbols: int
    total_calibrated_symbols: int