# Binance OHLCV Data Downloader

![App Mockup](file:///C:/Users/EngRe/.gemini/antigravity/brain/510437ce-47bd-4d2e-b778-5d46b03f2bfd/downloader_mockup_png_1775144412177.png)

A modern, responsive desktop application built with Python and CustomTkinter to automate the downloading of historical OHLCV (Open, High, Low, Close, Volume) cryptocurrency market data from Binance.

## Features

- **🚀 Batch Processing**: Download data for multiple symbols (e.g., BTCUSDT, ETHUSDT) simultaneously.
- **🕒 Flexible Timeframes**: Supports all Binance intervals from `1m` to `1M`.
- **📅 Custom Date Ranges**: Specify exact start and end dates for your historical data needs.
- **💎 Premium UI**: Modern dark-mode interface with real-time progress tracking and logging.
- **🛡️ Secure & Optional API**: Works with public data without API keys or with keys for higher rate limits.
- **💾 Auto-CSV Export**: Automatically organizes and saves data into structured CSV files.

## Installation

1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/yourusername/binance-ohlcv-downloader.git
    cd binance-ohlcv-downloader
    ```

2.  **Install Dependencies**:
    It is recommended to use a virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    pip install -r requirements.txt
    ```

## Usage

1.  **Run the Application**:
    ```bash
    python main.py
    ```
2.  **Configure Parameters**:
    - Enter the **Symbols** you want to download (comma-separated).
    - Select the desired **Interval** (e.g., `1h`).
    - Provide a **Start Date** (e.g., `1 Jan, 2023`).
    - (Optional) Enter your **API Key** and **Secret Key** for higher rate limits.
3.  **Download**:
    Click **Download Data** and watch the progress bar. Files will be saved in the `datasets/binance/` directory.

## File Structure

- `main.py`: The GUI application entry point.
- `downloader.py`: Core logic for interacting with the Binance API.
- `datasets/`: (Auto-created) Stores downloaded CSV data.
- `requirements.txt`: Project dependencies.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Disclaimer

This software is for educational purposes only. Cryptocurrency trading involves significant risk. The author is not responsible for any financial losses.
