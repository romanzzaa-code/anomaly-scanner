# anomaly_scanner/infrastructure/config.py
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, validator


class BybitAPIConfig(BaseModel):
    """
    Настройки доступа к Bybit V5.
    """
    base_url: str = Field(
        "https://api.bybit.com",
        description="Базовый URL Bybit API",
    )
    category: str = Field(
        "linear",
        description="Категория инструментов Bybit (например, 'linear')",
    )
    timeout: float = Field(
        10.0,
        description="Таймаут HTTP-запросов, секунд",
    )
    requests_per_second: float = Field(
        10.0,
        description="Грубое ограничение RPS на запросы стаканов",
    )


class ScannerConfig(BaseModel):
    """
    Конфиг сканера, пригодный для сериализации в JSON.

    Обязательное требование: исключить BTC и ETH, т.к. они сильно выбиваются
    по ликвидности и ломают статистику.
    """
    blacklisted_symbols: List[str] = Field(
        default_factory=lambda: ["BTCUSDT", "ETHUSDT"],
        description="Символы, которые не должны участвовать в калибровке",
    )

    # Фильтрация инструментов
    only_copy_trading: bool = Field(
        True,
        description="Оставлять только пары, доступные для копитрейдинга",
    )
    copy_trading_whitelist: List[str] = Field(
        default_factory=list,
        description=(
            "Дополнительный whitelist символов для копитрейдинга "
            "(если поле copyTrading в API не заполнено, но мы знаем, что пара участвует)"
        ),
    )

    # Параметры калибровки
    percentile: float = Field(
        99.0,
        description="Перцентиль по Ratio (N), например 99.0 означает P99",
    )
    orderbook_depth: int = Field(
        50,
        description="Число уровней стакана per side, запрашиваемое у Bybit",
    )
    max_symbols: Optional[int] = Field(
        None,
        description="Максимальное число символов для калибровки",
    )

    bybit: BybitAPIConfig = Field(
        default_factory=BybitAPIConfig,
        description="Настройки Bybit API",
    )

    @validator("percentile")
    def _validate_percentile(cls, v: float) -> float:
        if not (0 < v <= 100):
            raise ValueError("percentile must be in (0, 100]")
        return v