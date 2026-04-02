from downloader import CryptoDownloader

def verify_multi():
    print("--- Starting Multi-Exchange Verification ---")
    
    # 1. Initialize downloader for Binance
    binance_downloader = CryptoDownloader('binance')
    symbol = "BTC/USDT"
    interval = "1d"
    start_date = "2024-03-25"
    
    print(f"Fetching {symbol} from Binance starting {start_date}...")
    success, result = binance_downloader.fetch_ohlcv(symbol, interval, start_date)
    
    if success:
        path = binance_downloader.save_to_csv(result, symbol, interval, start_date)
        print(f"[SUCCESS] Saved {symbol} from Binance to {path}")
    else:
        print(f"[FAILED] {result}")
        return False
        
    # 2. Initialize downloader for Bybit (public)
    print("\nFetching ETH/USDT from Bybit starting 2024-03-30...")
    bybit_downloader = CryptoDownloader('bybit')
    success, result = bybit_downloader.fetch_ohlcv("ETH/USDT", "1h", "2024-03-30")
    
    if success:
        path = bybit_downloader.save_to_csv(result, "ETH/USDT", "1h", "2024-03-30")
        print(f"[SUCCESS] Saved ETH/USDT from Bybit to {path}")
        return True
    else:
        print(f"❌ Failed: {result}")
        return False

if __name__ == "__main__":
    if verify_multi():
        print("\n--- All multi-exchange logic verified successfully ---")
    else:
        exit(1)
