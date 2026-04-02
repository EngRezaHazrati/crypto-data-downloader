from downloader import CryptoDownloader
import os

def verify_hybrid():
    print("--- Starting Hybrid Backend Verification ---")
    
    # 1. Test Native Binance
    print("\n[TEST 1] Testing Native Binance library...")
    binance_downloader = CryptoDownloader('binance')
    symbol = "BTC/USDT" # UI format
    interval = "1d"
    start_date = "2024-03-25"
    
    success, result = binance_downloader.fetch_ohlcv(symbol, interval, start_date)
    if success:
        path = binance_downloader.save_to_csv(result, symbol, interval, start_date)
        print(f"SUCCESS (Binance Native): Saved to {path}")
    else:
        print(f"FAILED (Binance Native): {result}")
        return False
        
    # 2. Test CCXT for Bybit
    print("\n[TEST 2] Testing CCXT for Bybit...")
    bybit_downloader = CryptoDownloader('bybit')
    success, result = bybit_downloader.fetch_ohlcv("ETH/USDT", "1h", "2024-03-30")
    if success:
        path = bybit_downloader.save_to_csv(result, "ETH/USDT", "1h", "2024-03-30")
        print(f"SUCCESS (Bybit CCXT): Saved to {path}")
    else:
        print(f"FAILED (Bybit CCXT): {result}")
        return False

    # 3. Test Symbol Normalization
    print("\n[TEST 3] Testing Symbol Normalization for Binance...")
    success, symbols = binance_downloader.get_symbols(force_refresh=True)
    if success:
        # Check if symbols look like BTC/USDT and not BTCUSDT
        has_slash = any('/' in s for s in symbols[:10])
        print(f"SUCCESS: Fetched {len(symbols)} symbols. Has slashes? {has_slash}")
        if not has_slash:
            print("ERROR: Binance symbols missing slashes for UI consistency!")
            return False
        return True
    else:
        print(f"FAILED: {symbols}")
        return False

if __name__ == "__main__":
    if verify_hybrid():
        print("\n--- All hybrid backend logic verified successfully ---")
    else:
        exit(1)
