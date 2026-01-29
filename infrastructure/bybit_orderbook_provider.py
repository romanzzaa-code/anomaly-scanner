# anomaly_scanner/infrastructure/bybit_orderbook_provider.py
from __future__ import annotations

import time
from typing import Dict, List, Optional

import requests

from anomaly_scanner.application import IOrderBookProvider
from anomaly_scanner.domain import (
    OrderBookLevel,
    SymbolOrderBookSnapshot,
)
from .bybit_symbol_provider import InfrastructureError


class BybitOrderBookProvider(IOrderBookProvider):
    """
    Реализация IOrderBookProvider для Bybit V5 /v5/market/orderbook.

    Учитываем rate limits грубым способом: sleep между запросами.
    Для реального продакшена сюда можно внедрить более умный rate limiter
    или асинхронный клиент.
    """

    def __init__(
        self,
        base_url: str,
        category: str,
        session: Optional[requests.Session] = None,
        timeout: float = 10.0,
        requests_per_second: float = 10.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._category = category
        self._session = session or requests.Session()
        self._timeout = timeout
        self._sleep_between_requests = 1.0 / requests_per_second if requests_per_second > 0 else 0.0

    def get_order_books(
        self,
        symbols: List[str],
        depth: int | None = None,
    ) -> Dict[str, SymbolOrderBookSnapshot]:
        url = f"{self._base_url}/v5/market/orderbook"

        result: Dict[str, SymbolOrderBookSnapshot] = {}

        for idx, symbol in enumerate(symbols):
            if idx > 0 and self._sleep_between_requests > 0:
                time.sleep(self._sleep_between_requests)

            params = {
                "category": self._category,
                "symbol": symbol,
            }
            if depth is not None:
                params["limit"] = depth

            try:
                resp = self._session.get(url, params=params, timeout=self._timeout)
                resp.raise_for_status()
            except requests.RequestException as exc:
                # В данном варианте мы фейлим весь вызов, но можно сделать логгирование + continue
                raise InfrastructureError(f"Bybit orderbook HTTP error for {symbol}: {exc}") from exc

            data = resp.json()
            if data.get("retCode") != 0:
                raise InfrastructureError(
                    f"Bybit orderbook error for {symbol}: {data.get('retMsg')} "
                    f"(retCode={data.get('retCode')})"
                )

            ob = data.get("result") or {}
            # Структура Bybit V5: b = bids, a = asks, формат [["price","size"], ...]
            bids_raw = ob.get("b") or []
            asks_raw = ob.get("a") or []

            bids: List[OrderBookLevel] = []
            asks: List[OrderBookLevel] = []

            for price_str, size_str in bids_raw:
                try:
                    price = float(price_str)
                    size = float(size_str)
                except (TypeError, ValueError):
                    continue
                # Преобразуем в "объём в долларах" (условно):
                # Для линейных USDT-контрактов это близко к price * size.
                volume = price * size
                bids.append(OrderBookLevel(price=price, volume=volume))

            for price_str, size_str in asks_raw:
                try:
                    price = float(price_str)
                    size = float(size_str)
                except (TypeError, ValueError):
                    continue
                volume = price * size
                asks.append(OrderBookLevel(price=price, volume=volume))

            result[symbol] = SymbolOrderBookSnapshot(
                symbol=symbol,
                bids=bids,
                asks=asks,
            )

        return result