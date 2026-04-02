import os
import pandas as pd
import ccxt
from datetime import datetime
import json
import time

class CryptoDownloader:
    """
    A universal crypto data downloader using the CCXT library.
    Supports hundreds of exchanges with a unified interface.
    """

    def __init__(self, exchange_id='binance', api_key=None, api_secret=None):
        """
        Initializes the exchange client.
        
        Args:
            exchange_id (str): The ID of the exchange (e.g., 'binance', 'bybit', 'kucoin').
            api_key (str, optional): API Key for the exchange.
            api_secret (str, optional): API Secret for the exchange.
        """
        self.exchange_id = exchange_id.lower()
        if not hasattr(ccxt, self.exchange_id):
            raise ValueError(f"Exchange '{exchange_id}' is not supported by CCXT.")
        
        # Initialize the exchange class dynamically
        exchange_class = getattr(ccxt, self.exchange_id)
        self.client = exchange_class({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True,
        })

    def fetch_ohlcv(self, symbol, timeframe, start_str, end_str=None):
        """
        Fetches historical OHLCV data using CCXT's unified fetch_ohlcv method.
        Handles pagination automatically to retrieve full history.
        
        Args:
            symbol (str): Trading pair (e.g., 'BTC/USDT').
            timeframe (str): timeframe (e.g., '1m', '1h', '1d').
            start_str (str): Start date (e.g., '2023-01-01').
            end_str (str, optional): End date. Defaults to now.
            
        Returns:
            tuple: (bool success, DataFrame/str result).
        """
        try:
            # Convert start_str to milliseconds since epoch (using parse_date for better flexibility)
            since = self.client.parse_date(start_str) if start_str else None
            
            # Convert end_str to milliseconds if provided
            until = None
            if end_str and end_str.lower() != 'now':
                until = self.client.parse_date(end_str)
            
            # Fallback to current time if until is None or parsing failed
            if until is None:
                until = self.client.milliseconds()

            all_ohlcv = []
            
            while True:
                # Fetch a batch of candles
                ohlcv = self.client.fetch_ohlcv(symbol, timeframe, since, limit=1000)
                
                if not ohlcv:
                    break
                
                # Check if we've reached the end date
                last_timestamp = ohlcv[-1][0]
                all_ohlcv.extend(ohlcv)
                
                # Update 'since' for next iteration (add 1ms to avoiding overlap)
                since = last_timestamp + 1
                
                # Stop if we passed the 'until' time or if we got fewer than 1000 (usually means we reached now)
                if since >= until or len(ohlcv) < 1000:
                    break

            if not all_ohlcv:
                return False, f"No data found for {symbol} on {self.exchange_id}."

            # Create DataFrame
            df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            
            # Convert timestamp to human-readable
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            # Filter by end date strictly
            df = df[df['timestamp'] <= pd.to_datetime(until, unit='ms')]
            
            # Set index
            df.set_index('timestamp', inplace=True)
            
            return True, df

        except Exception as e:
            return False, f"CCXT Error ({self.exchange_id}): {str(e)}"

    def get_symbols(self, force_refresh=False):
        """
        Retrieves a list of all available trading symbols for the exchange.
        Uses a local JSON cache that expires every 30 days.
        """
        cache_dir = "cache"
        os.makedirs(cache_dir, exist_ok=True)
        cache_file = os.path.join(cache_dir, f"{self.exchange_id}_symbols.json")
        
        # Check if cache exists and is fresh (< 30 days)
        refresh_needed = True
        if os.path.exists(cache_file) and not force_refresh:
            mtime = os.path.getmtime(cache_file)
            days_old = (time.time() - mtime) / (24 * 3600)
            if days_old < 30:
                refresh_needed = False

        if refresh_needed:
            try:
                # load_markets() retrieves all pairs and metadata.
                # It can take a few seconds.
                markets = self.client.load_markets()
                
                # Extract clean symbols (e.g. BTC/USDT)
                # Filter for active spot pairs and prioritize USDT for clean list
                symbols = [m['symbol'] for m in markets.values() if m['active'] and m['spot']]
                
                # Save to cache
                with open(cache_file, 'w') as f:
                    json.dump(symbols, f)
                return True, symbols
            except Exception as e:
                return False, f"Failed to fetch symbols from {self.exchange_id}: {str(e)}"
        else:
            # Load from cache
            try:
                with open(cache_file, 'r') as f:
                    symbols = json.load(f)
                return True, symbols
            except Exception as e:
                # If cache is corrupted, force refresh
                return self.get_symbols(force_refresh=True)

    def save_to_csv(self, df, symbol, interval, start_date=None, end_date=None, directory="datasets"):
        """
        Exports the fetched DataFrame to a structured CSV file.
        Naming format: ExchangeName_Symbol_Interval_DATERANGESTART_DATERANGEEND.csv
        """
        # Clean symbol: BTC/USDT -> BTCUSDT
        clean_symbol = symbol.replace('/', '')
        
        # Format dates as YYYYMMDD
        # If start_date/end_date are already strings like '2023-01-01', we parse them
        try:
            start_ts = pd.to_datetime(start_date)
            start_fmt = start_ts.strftime('%Y%m%d')
        except Exception:
            start_fmt = "unknown"

        # Handle 'now' for end_date
        if not end_date or end_date.lower() == 'now':
            end_fmt = datetime.now().strftime('%Y%m%d')
        else:
            try:
                end_ts = pd.to_datetime(end_date)
                end_fmt = end_ts.strftime('%Y%m%d')
            except Exception:
                end_fmt = "now"

        # Build filename: Binance_BTCUSDT_1d_20200101_20201231.csv
        exchange_name = self.exchange_id.capitalize()
        filename = f"{exchange_name}_{clean_symbol}_{interval}_{start_fmt}_{end_fmt}.csv"
        
        # Path: datasets/{exchange}/{filename}
        target_dir = os.path.join(directory, self.exchange_id)
        os.makedirs(target_dir, exist_ok=True)
        
        filepath = os.path.join(target_dir, filename)
        df.to_csv(filepath)
        return filepath
