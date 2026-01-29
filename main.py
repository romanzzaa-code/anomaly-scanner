# anomaly_scanner/main.py
from __future__ import annotations

from infrastructure.config import ScannerConfig
from interface_adapters.scanner_module import ScannerModule


def main() -> None:
    # Пример конфига: в реальном проекте можно грузить из JSON/YAML/ENV
    config_dict = {
        "blacklisted_symbols": ["BTCUSDT", "ETHUSDT"],  # обязательный blacklist
        "only_copy_trading": True,
        "copy_trading_whitelist": [],
        "percentile": 99.0,
        "orderbook_depth": 50,
        "max_symbols": 100,  # None = все
        "bybit": {
            "base_url": "https://api.bybit.com",
            "category": "linear",
            "timeout": 10.0,
            "requests_per_second": 10.0,
        },
    }

    config = ScannerConfig(**config_dict)
    scanner = ScannerModule(config)

    result = scanner.run()

    # Пример простого вывода
    print("Global anomaly multiplier N (ratio_threshold):", result.ratio_threshold)
    print("Percentile used:", result.percentile)
    print("Total symbols:", result.total_input_symbols)
    print("Calibrated symbols:", result.total_calibrated_symbols)
    print("Per-symbol thresholds (first 10):")
    for s in result.symbols[:10]:
        print(
            f"{s.symbol}: median_volume={s.median_volume:.4f}, "
            f"anomaly_threshold={s.anomaly_threshold:.4f}"
        )


if __name__ == "__main__":
    main()