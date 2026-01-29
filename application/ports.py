# anomaly_scanner/application/ports.py
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List

from anomaly_scanner.domain import SymbolOrderBookSnapshot


class ISymbolProvider(ABC):
    """
    Порт для получения списка торгуемых инструментов.
    """

    @abstractmethod
    def get_symbols(self) -> List[str]:
        """
        Вернуть список символов (например: ["BTCUSDT", "SOLUSDT", ...]),
        уже отфильтрованный по бизнес-правилам инфраструктурного слоя.
        """
        raise NotImplementedError


class IOrderBookProvider(ABC):
    """
    Порт для получения снепшотов стаканов по символам.
    """

    @abstractmethod
    def get_order_books(
        self,
        symbols: List[str],
        depth: int | None = None,
    ) -> Dict[str, SymbolOrderBookSnapshot]:
        """
        Для каждого символа вернуть снапшот стакана.
        """
        raise NotImplementedError