# anomaly_scanner/application/use_cases.py
from __future__ import annotations

from typing import Dict, List

from anomaly_scanner.domain import (
    SymbolOrderBookSnapshot,
    NormalizationService,
    DomainError,
)
from .ports import ISymbolProvider, IOrderBookProvider
from .dto import (
    AnomalyCalibrationParams,
    SymbolThresholdDTO,
    CalibrationResultDTO,
)


class ApplicationError(Exception):
    """Ошибки уровня application/use case."""
    pass


class CalibrateAnomalyUseCase:
    """
    Основной сценарий калибровки аномальных объёмов.

    Оркестрация:
    - Получаем список символов через ISymbolProvider (инфраструктура).
    - Получаем стаканы по этим символам через IOrderBookProvider.
    - Передаём в доменную службу NormalizationService.
    - Упаковываем результат в DTO.
    """

    def __init__(
        self,
        symbol_provider: ISymbolProvider,
        order_book_provider: IOrderBookProvider,
        normalization_service: NormalizationService,
    ) -> None:
        self._symbol_provider = symbol_provider
        self._order_book_provider = order_book_provider
        self._normalization_service = normalization_service

    def execute(
        self,
        params: AnomalyCalibrationParams,
    ) -> CalibrationResultDTO:
        # 1. Список символов (уже отфильтрованный инфраструктурой)
        symbols: List[str] = self._symbol_provider.get_symbols()
        if not symbols:
            raise ApplicationError("SymbolProvider returned no symbols")

        total_input_symbols = len(symbols)

        # Возможность ограничить количество символов (например, для тестов)
        if params.max_symbols is not None and params.max_symbols > 0:
            symbols = symbols[: params.max_symbols]

        # 2. Получение стаканов по символам
        order_books: Dict[str, SymbolOrderBookSnapshot] = (
            self._order_book_provider.get_order_books(
                symbols=symbols,
                depth=params.orderbook_depth,
            )
        )

        if not order_books:
            raise ApplicationError("OrderBookProvider returned no order books")

        # 3. Доменная калибровка
        try:
            thresholds = self._normalization_service.calibrate_thresholds(
                order_books=order_books,
                percentile=params.percentile,
            )
        except DomainError as exc:
            raise ApplicationError(f"Domain error: {exc}") from exc

        # 4. Маппинг доменного результата в DTO
        symbols_dto: List[SymbolThresholdDTO] = [
            SymbolThresholdDTO(
                symbol=symbol,
                median_volume=thresholds.symbol_medians[symbol],
                anomaly_threshold=thresholds.symbol_thresholds[symbol],
            )
            for symbol in sorted(thresholds.symbol_medians.keys())
        ]

        return CalibrationResultDTO(
            percentile=thresholds.percentile,
            ratio_threshold=thresholds.ratio_threshold,
            symbols=symbols_dto,
            total_input_symbols=total_input_symbols,
            total_calibrated_symbols=len(symbols_dto),
        )