# anomaly_scanner/infrastructure/bybit_symbol_provider.py
from __future__ import annotations

from typing import List, Optional, Set

import requests

from anomaly_scanner.application import ISymbolProvider


class InfrastructureError(Exception):
    """Ошибки доступа к внешним системам (Bybit и пр.)."""
    pass


class BybitSymbolProvider(ISymbolProvider):
    """
    Реализация ISymbolProvider для Bybit V5 /v5/market/instruments-info.

    Фильтрация инструментов:
    1. Blacklist: исключить символы из конфигурации.
    2. Copy Trading Filter: оставить только пары, доступные для копитрейдинга:
       - поле copyTrading == true ИЛИ
       - символ в внешнем whitelist'е.
    3. Status == "Trading".
    """

    def __init__(
        self,
        base_url: str,
        category: str,
        blacklist: Optional[List[str]] = None,
        only_copy_trading: bool = True,
        copy_trading_whitelist: Optional[Set[str]] = None,
        session: Optional[requests.Session] = None,
        timeout: float = 10.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._category = category
        self._blacklist: Set[str] = set(blacklist or [])
        self._only_copy_trading = only_copy_trading
        self._copy_trading_whitelist: Set[str] = set(copy_trading_whitelist or [])
        self._session = session or requests.Session()
        self._timeout = timeout

    def get_symbols(self) -> List[str]:
        url = f"{self._base_url}/v5/market/instruments-info"
        params = {"category": self._category}

        symbols: List[str] = []
        cursor: Optional[str] = None

        while True:
            if cursor:
                params["cursor"] = cursor

            try:
                resp = self._session.get(url, params=params, timeout=self._timeout)
                resp.raise_for_status()
            except requests.RequestException as exc:
                raise InfrastructureError(f"Bybit instruments-info HTTP error: {exc}") from exc

            data = resp.json()
            if data.get("retCode") != 0:
                raise InfrastructureError(
                    f"Bybit instruments-info error: {data.get('retMsg')} (retCode={data.get('retCode')})"
                )

            result = data.get("result") or {}
            items = result.get("list") or []

            for item in items:
                symbol = item.get("symbol")
                if not symbol:
                    continue

                # 1. Blacklist
                if symbol in self._blacklist:
                    continue

                # 3. Status == "Trading"
                status = item.get("status")
                if status != "Trading":
                    continue

                # 2. Copy Trading Filter
                if self._only_copy_trading:
                    copy_trading_field = item.get("copyTrading")
                    is_copy_trading = False
                    if isinstance(copy_trading_field, bool):
                        is_copy_trading = copy_trading_field
                    elif isinstance(copy_trading_field, str):
                        is_copy_trading = copy_trading_field.lower() == "true"

                    # если явно не указано, проверяем whitelist
                    if not (is_copy_trading or symbol in self._copy_trading_whitelist):
                        continue

                symbols.append(symbol)

            cursor = result.get("nextPageCursor")
            if not cursor:
                break

        return symbols