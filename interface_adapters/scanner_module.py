# anomaly_scanner/interface_adapters/scanner_module.py
from __future__ import annotations

import requests

from anomaly_scanner.domain import NormalizationService
from anomaly_scanner.application import (
    CalibrateAnomalyUseCase,
    AnomalyCalibrationParams,
    CalibrationResultDTO,
)
from anomaly_scanner.infrastructure import (
    ScannerConfig,
    BybitSymbolProvider,
    BybitOrderBookProvider,
)


class ScannerModule:
    """
    Фасадный класс для внешнего кода.

    Собирает зависимости (DI через конструкторы) и предоставляет один
    публичный метод run(), который:
    - тянет список символов с учётом фильтров;
    - тянет стаканы;
    - выполняет доменную калибровку и возвращает DTO результата.
    """

    def __init__(self, config: ScannerConfig) -> None:
        self._config = config

        # Один общий HTTP-сессионный объект для переиспользования коннектов
        session = requests.Session()

        # Инфраструктурные адаптеры
        self._symbol_provider = BybitSymbolProvider(
            base_url=config.bybit.base_url,
            category=config.bybit.category,
            blacklist=config.blacklisted_symbols,
            only_copy_trading=config.only_copy_trading,
            copy_trading_whitelist=set(config.copy_trading_whitelist),
            session=session,
            timeout=config.bybit.timeout,
        )

        self._order_book_provider = BybitOrderBookProvider(
            base_url=config.bybit.base_url,
            category=config.bybit.category,
            session=session,
            timeout=config.bybit.timeout,
            requests_per_second=config.bybit.requests_per_second,
        )

        # Доменная служба
        normalization_service = NormalizationService()

        # Use case
        self._use_case = CalibrateAnomalyUseCase(
            symbol_provider=self._symbol_provider,
            order_book_provider=self._order_book_provider,
            normalization_service=normalization_service,
        )

    def run(self) -> CalibrationResultDTO:
        """
        Запускает калибровку аномальных объёмов и возвращает результат.

        Внешний код может дальше:
        - сериализовать результат в JSON;
        - сохранить per-symbol thresholds в любую БД;
        - использовать N и X в логике сканера.
        """
        params = AnomalyCalibrationParams(
            percentile=self._config.percentile,
            orderbook_depth=self._config.orderbook_depth,
            max_symbols=self._config.max_symbols,
        )
        return self._use_case.execute(params)