import os
import pandas as pd
import ccxt
from binance.client import Client
from datetime import datetime
import json
import time

class CryptoDownloader:
    """
    A hybrid crypto data downloader.
    Uses the native python-binance library for Binance for maximum performance,
    and CCXT for all other exchanges.
    """

    def __init__(self, exchange_id='binance', api_key=None, api_secret=None):
        """
        Initializes the exchange client.
        """
        self.exchange_id = exchange_id.lower()
        
        if self.exchange_id == 'binance':
            # Use native python-binance library
            self.binance_client = Client(api_key, api_secret)
            self.ccxt_client = None
        else:
            # Use CCXT for other exchanges
            self.binance_client = None
            if not hasattr(ccxt, self.exchange_id):
                raise ValueError(f"Exchange '{exchange_id}' is not supported by CCXT.")
            
            exchange_class = getattr(ccxt, self.exchange_id)
            self.ccxt_client = exchange_class({
                'apiKey': api_key,
                'secret': api_secret,
                'enableRateLimit': True,
            })

    def fetch_ohlcv(self, symbol, timeframe, start_str, end_str=None):
        """
        Fetches historical OHLCV data. 
        Uses native binance logic if balance is selected, otherwise CCXT.
        """
        try:
            if self.exchange_id == 'binance':
                return self._fetch_binance_native(symbol, timeframe, start_str, end_str)
            else:
                return self._fetch_ccxt(symbol, timeframe, start_str, end_str)
        except Exception as e:
            return False, f"Download Error ({self.exchange_id}): {str(e)}"

    def _fetch_binance_native(self, symbol, timeframe, start_str, end_str=None):
        """Internal worker using python-binance library."""
        # Normalize symbol: BTC/USDT -> BTCUSDT
        clean_symbol = symbol.replace('/', '')
        
        # get_historical_klines handles pagination automatically
        klines = self.binance_client.get_historical_klines(
            clean_symbol, timeframe, start_str, end_str
        )
        
        if not klines:
            return False, f"No data found for {symbol} on Binance."

        # Binance K-Line format: [timestamp, open, high, low, close, volume, ...]
        df = pd.DataFrame(klines, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume', 
            'close_time', 'quote_asset_volume', 'number_of_trades', 
            'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
        ])
        
        # Prune and convert
        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = df[col].astype(float)
        
        df.set_index('timestamp', inplace=True)
        return True, df

    def _fetch_ccxt(self, symbol, timeframe, start_str, end_str=None):
        """Internal worker using CCXT library."""
        since = self.ccxt_client.parse_date(start_str) if start_str else None
        until = None
        if end_str and end_str.lower() != 'now':
            until = self.ccxt_client.parse_date(end_str)
        if until is None:
            until = self.ccxt_client.milliseconds()

        all_ohlcv = []
        while True:
            ohlcv = self.ccxt_client.fetch_ohlcv(symbol, timeframe, since, limit=1000)
            if not ohlcv: break
            last_timestamp = ohlcv[-1][0]
            all_ohlcv.extend(ohlcv)
            since = last_timestamp + 1
            if since >= until or len(ohlcv) < 1000: break

        if not all_ohlcv:
            return False, f"No data found for {symbol} on {self.exchange_id}."

        df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df = df[df['timestamp'] <= pd.to_datetime(until, unit='ms')]
        df.set_index('timestamp', inplace=True)
        return True, df

    def get_symbols(self, force_refresh=False):
        """Retrieves symbols using the most appropriate library."""
        cache_dir = "cache"
        os.makedirs(cache_dir, exist_ok=True)
        cache_file = os.path.join(cache_dir, f"{self.exchange_id}_symbols.json")
        
        if os.path.exists(cache_file) and not force_refresh:
            mtime = os.path.getmtime(cache_file)
            if (time.time() - mtime) / (24 * 3600) < 30:
                with open(cache_file, 'r') as f:
                    return True, json.load(f)

        try:
            if self.exchange_id == 'binance':
                info = self.binance_client.get_exchange_info()
                # Normalize symbols to BTC/USDT format for UI consistency
                symbols = [f"{s['baseAsset']}/{s['quoteAsset']}" for s in info['symbols'] if s['status'] == 'TRADING']
            else:
                markets = self.ccxt_client.load_markets()
                symbols = [m['symbol'] for m in markets.values() if m['active'] and m['spot']]
            
            with open(cache_file, 'w') as f:
                json.dump(symbols, f)
            return True, symbols
        except Exception as e:
            return False, f"Failed to fetch symbols: {str(e)}"

    def save_to_csv(self, df, symbol, interval, start_date=None, end_date=None, directory="datasets"):
        """Save logic remains unified."""
        clean_symbol = symbol.replace('/', '')
        try:
            start_fmt = pd.to_datetime(start_date).strftime('%Y%m%d')
        except: start_fmt = "unknown"

        if not end_date or end_date.lower() == 'now':
            end_fmt = datetime.now().strftime('%Y%m%d')
        else:
            try: end_fmt = pd.to_datetime(end_date).strftime('%Y%m%d')
            except: end_fmt = "now"

        filename = f"{self.exchange_id.capitalize()}_{clean_symbol}_{interval}_{start_fmt}_{end_fmt}.csv"
        target_dir = os.path.join(directory, self.exchange_id)
        os.makedirs(target_dir, exist_ok=True)
        
        filepath = os.path.join(target_dir, filename)
        df.to_csv(filepath)
        return filepath
