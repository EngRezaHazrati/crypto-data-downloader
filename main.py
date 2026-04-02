import customtkinter as ctk
import threading
import os
from datetime import datetime
from downloader import CryptoDownloader
from tkcalendar import Calendar

# Design Tokens (Mockup-inspired)
BG_COLOR = "#0F1117"
CARD_BG = "#1A1C23"
ACCENT_BLUE = "#3B82F6"
ACCENT_HOVER = "#2563EB"
TEXT_PRIMARY = "#F9FAFB"
TEXT_SECONDARY = "#9CA3AF"
BORDER_COLOR = "#374151"
ERROR_COLOR = "#EF4444"

class CalendarDialog(ctk.CTkToplevel):
    """A small popup window containing a styled Calendar widget."""
    def __init__(self, master, callback, initial_date=None):
        super().__init__(master)
        self.title("Select Date")
        self.geometry("300x350")
        self.resizable(False, False)
        
        # Ensure it stays on top
        self.after(10, self.lift) 
        self.attributes("-topmost", True)
        self.callback = callback

        # Configure colors to match dark theme
        cal_bg = "#1A1C23"
        cal_fg = "#FFFFFF"
        cal_select = "#3B82F6"

        # Try to parse initial date
        try:
            d = datetime.strptime(initial_date, "%Y-%m-%d")
            day, month, year = d.day, d.month, d.year
        except Exception:
            now = datetime.now()
            day, month, year = now.day, now.month, now.year

        self.cal = Calendar(
            self, selectmode='day', 
            year=year, month=month, day=day,
            background=cal_bg, foreground=cal_fg,
            headersbackground=cal_bg, headersforeground=cal_fg,
            selectbackground=cal_select, selectforeground=cal_fg,
            normalbackground=cal_bg, normalforeground=cal_fg,
            weekendbackground=cal_bg, weekendforeground=cal_fg,
            othermonthbackground="#0F1117", othermonthforeground="#4B5563",
            bordercolor=BORDER_COLOR, date_pattern="yyyy-mm-dd"
        )
        self.cal.pack(padx=10, pady=10, fill="both", expand=True)

        self.select_btn = ctk.CTkButton(
            self, text="Select", 
            fg_color=ACCENT_BLUE, hover_color=ACCENT_HOVER,
            command=self.confirm
        )
        self.select_btn.pack(pady=(0, 15))

    def confirm(self):
        self.callback(self.cal.get_date())
        self.destroy()

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Window Configuration ---
        self.title("Crypto Data Downloader Pro")
        self.geometry("1150x850")
        self.minsize(1000, 700)
        self.configure(fg_color=BG_COLOR)

        # Layout setup (Sidebar + Main)
        self.grid_columnconfigure(0, weight=0) # Sidebar
        self.grid_columnconfigure(1, weight=1) # Main
        self.grid_rowconfigure(0, weight=1)

        # --- Variables ---
        self.exchange_var = ctk.StringVar(value="Binance")
        self.interval_var = ctk.StringVar(value="1d")
        self.is_cancelled = False
        self.all_symbols = [] 
        self.symbol_vars = {} 
        
        self.create_sidebar()
        self.create_main_content()
        
        # Initial symbol load
        self.load_symbols_threaded()

    def create_sidebar(self):
        """Create the sidebar for symbol selection."""
        self.sidebar = ctk.CTkFrame(
            self, width=320, corner_radius=0, 
            fg_color=CARD_BG, border_width=1, border_color=BORDER_COLOR
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        self.sidebar_label = ctk.CTkLabel(
            self.sidebar, text="Symbols Market", 
            font=ctk.CTkFont(size=22, weight="bold"), text_color=TEXT_PRIMARY
        )
        self.sidebar_label.pack(padx=20, pady=(30, 10), anchor="w")
        
        self.sidebar_sub = ctk.CTkLabel(
            self.sidebar, text="Select pairs for download", 
            font=ctk.CTkFont(size=12), text_color=TEXT_SECONDARY
        )
        self.sidebar_sub.pack(padx=20, pady=(0, 15), anchor="w")

        # Search Bar
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.filter_symbols())
        self.search_entry = ctk.CTkEntry(
            self.sidebar, placeholder_text="🔍 Filter Symbols (e.g. BTC)...", 
            textvariable=self.search_var, fg_color="#0F1117", border_color=BORDER_COLOR, height=35
        )
        self.search_entry.pack(padx=20, pady=(0, 15), fill="x")

        self.scroll_frame = ctk.CTkScrollableFrame(
            self.sidebar, fg_color="transparent", 
            label_text="", scrollbar_button_color=BORDER_COLOR
        )
        self.scroll_frame.pack(padx=10, pady=0, fill="both", expand=True)

    def create_main_content(self):
        """Create the main configuration and progress area."""
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=40, pady=40)
        self.content.grid_columnconfigure(0, weight=1)

        self.header_label = ctk.CTkLabel(
            self.content, text="OHLCV Data Downloader Pro", 
            font=ctk.CTkFont(size=32, weight="bold"), text_color=TEXT_PRIMARY
        )
        self.header_label.pack(anchor="w", pady=(0, 30))

        # --- Top Section: Config ---
        self.config_card = ctk.CTkFrame(self.content, fg_color=CARD_BG, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
        self.config_card.pack(fill="x", pady=(0, 30))
        
        self.config_grid = ctk.CTkFrame(self.config_card, fg_color="transparent")
        self.config_grid.pack(padx=30, pady=30, fill="both")
        self.config_grid.grid_columnconfigure((0, 1, 2), weight=1)

        # Exchange Selection
        self.add_label(self.config_grid, "Exchange", 0, 0)
        self.exchange_menu = ctk.CTkOptionMenu(
            self.config_grid, values=["Binance", "Bybit", "KuCoin", "Kraken", "OKX"], 
            variable=self.exchange_var, command=lambda _: self.load_symbols_threaded()
        )
        self.exchange_menu.grid(row=1, column=0, padx=10, pady=(5, 20), sticky="ew")

        # Interval Selection
        self.add_label(self.config_grid, "Interval", 2, 0)
        self.interval_menu = ctk.CTkOptionMenu(
            self.config_grid, values=["1m", "5m", "15m", "1h", "4h", "1d", "1w"], variable=self.interval_var
        )
        self.interval_menu.grid(row=3, column=0, padx=10, pady=(5, 0), sticky="ew")

        # Date Range Selection
        self.add_label(self.config_grid, "Start Date (Click to change)", 0, 1)
        self.start_date_entry = self.create_input(self.config_grid, "2023-01-01", 1, 1)
        self.start_date_entry.bind("<Button-1>", lambda e: self.open_calendar(self.start_date_entry))
        self.start_date_entry.insert(0, "2023-01-01")

        self.add_label(self.config_grid, "End Date (Click to change)", 2, 1)
        self.end_date_entry = self.create_input(self.config_grid, "now", 3, 1)
        self.end_date_entry.bind("<Button-1>", lambda e: self.open_calendar(self.end_date_entry))
        self.end_date_entry.insert(0, "now")

        # API Credentials
        self.add_label(self.config_grid, "API Key (Optional)", 0, 2)
        self.api_key_entry = self.create_input(self.config_grid, "Optional", 1, 2)
        
        self.add_label(self.config_grid, "Secret Key (Optional)", 2, 2)
        self.secret_key_entry = self.create_input(self.config_grid, "Optional", 3, 2, show="*")

        # --- Middle Section: Action Buttons ---
        self.action_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.action_frame.pack(fill="x", pady=(0, 30))

        self.download_btn = ctk.CTkButton(
            self.action_frame, text="DOWNLOAD DATA", font=ctk.CTkFont(size=18, weight="bold"), 
            height=55, fg_color=ACCENT_BLUE, hover_color=ACCENT_HOVER,
            command=self.start_download
        )
        self.download_btn.pack(side="left", fill="x", expand=True, padx=(0, 15))

        self.cancel_btn = ctk.CTkButton(
            self.action_frame, text="CANCEL", font=ctk.CTkFont(size=18, weight="bold"), 
            height=55, fg_color="#374151", hover_color="#4B5563",
            state="disabled", command=self.cancel_download
        )
        self.cancel_btn.pack(side="left", fill="x", expand=True)

        # --- Bottom Section: Progress & Logs ---
        self.progress_card = ctk.CTkFrame(self.content, fg_color=CARD_BG, corner_radius=15, border_width=1, border_color=BORDER_COLOR)
        self.progress_card.pack(fill="both", expand=True)
        
        self.prog_inner = ctk.CTkFrame(self.progress_card, fg_color="transparent")
        self.prog_inner.pack(padx=30, pady=30, fill="both", expand=True)
        
        self.progress_bar = ctk.CTkProgressBar(self.prog_inner, fg_color=BG_COLOR, progress_color=ACCENT_BLUE, height=12)
        self.progress_bar.pack(fill="x", pady=(0, 10))
        self.progress_bar.set(0)
        
        self.status_label = ctk.CTkLabel(self.prog_inner, text="Ready", font=ctk.CTkFont(size=14), text_color=TEXT_SECONDARY)
        self.status_label.pack(anchor="w")
        
        self.log_textbox = ctk.CTkTextbox(
            self.prog_inner, fg_color="#0F1117", border_color=BORDER_COLOR, 
            font=ctk.CTkFont(family="Consolas", size=12), state="disabled"
        )
        self.log_textbox.pack(fill="both", expand=True, pady=(20, 0))

    def load_symbols_threaded(self):
        """Fetch symbols from cache or API without blocking UI."""
        self.log(f"Fetching symbols for {self.exchange_var.get()}...")
        
        # Clear sidebar UI
        for child in self.scroll_frame.winfo_children():
            child.destroy()
        self.symbol_vars.clear()
        
        loading_lbl = ctk.CTkLabel(self.scroll_frame, text="Loading symbols...", text_color=ACCENT_BLUE)
        loading_lbl.pack(pady=20)
        
        threading.Thread(target=self.fetch_symbols_logic, args=(self.exchange_var.get(),), daemon=True).start()

    def fetch_symbols_logic(self, exchange_id):
        """Background logic to retrieve exchange markets."""
        try:
            downloader = CryptoDownloader(exchange_id)
            success, symbols = downloader.get_symbols()
            if success:
                self.all_symbols = sorted(symbols)
                # Refresh UI in main thread
                self.after(0, self.populate_symbol_list)
            else:
                self.after(0, lambda: self.log(f"Failed to load symbols: {symbols}", False))
        except Exception as e:
            self.after(0, lambda: self.log(f"Symbol Load Error: {str(e)}", False))

    def populate_symbol_list(self, filter_text=""):
        """Fills the sidebar with symbols, optionally filtered by search text."""
        # Clean current display
        for child in self.scroll_frame.winfo_children():
            child.destroy()
        
        count = 0
        filter_text = filter_text.upper()
        
        for sym in self.all_symbols:
            if filter_text in sym:
                # Reuse variable if it exists to maintain selection state
                var = self.symbol_vars.get(sym, ctk.BooleanVar(value=False))
                cb = ctk.CTkCheckBox(self.scroll_frame, text=sym, variable=var, font=ctk.CTkFont(size=13))
                cb.pack(padx=20, pady=5, anchor="w")
                self.symbol_vars[sym] = var
                
                count += 1
                if count > 300: # UI optimization limit
                    overflow = ctk.CTkLabel(self.scroll_frame, text=f"... and {len(self.all_symbols)-300} more", text_color=TEXT_SECONDARY)
                    overflow.pack(pady=5)
                    break
        
        if count == 0:
            ctk.CTkLabel(self.scroll_frame, text="No matches found", text_color=ERROR_COLOR).pack(pady=20)

    def filter_symbols(self):
        """Triggered on search bar input change."""
        self.populate_symbol_list(self.search_var.get())

    def open_calendar(self, widget):
        """Popup the styled calendar dialog."""
        CalendarDialog(self, lambda d: self.update_entry(widget, d), initial_date=widget.get())

    def update_entry(self, widget, date_string):
        """Callback from calendar selection."""
        widget.delete(0, 'end')
        widget.insert(0, date_string)

    def add_label(self, parent, text, row, col):
        """Grid-compatible label helper."""
        lbl = ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_SECONDARY)
        lbl.grid(row=row, column=col, padx=10, pady=(10,0), sticky="w")

    def create_input(self, parent, placeholder, row, col, show=None):
        """Grid-compatible entry helper."""
        e = ctk.CTkEntry(parent, placeholder_text=placeholder, show=show, fg_color=BG_COLOR, border_color=BORDER_COLOR, height=35)
        e.grid(row=row, column=col, padx=10, pady=(5,10), sticky="ew")
        return e

    def log(self, msg, success=None):
        """Status logger with colored icons."""
        self.log_textbox.configure(state="normal")
        icon = "✅ " if success is True else "❌ " if success is False else ""
        self.log_textbox.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {icon}{msg}\n")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    def start_download(self):
        """Validate and initiate the download process."""
        symbols = [sym for sym, var in self.symbol_vars.items() if var.get()]
        if not symbols:
            self.log("Select symbols from sidebar first.", False)
            return
            
        self.is_cancelled = False
        self.download_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress_bar.set(0)
        self.log(f"--- Download Started ({self.exchange_var.get()}) ---")
        
        # Background download thread
        threading.Thread(
            target=self.download_workflow, 
            args=(
                self.exchange_var.get(), 
                self.api_key_entry.get(), 
                self.secret_key_entry.get(), 
                symbols, 
                self.interval_var.get(), 
                self.start_date_entry.get(), 
                self.end_date_entry.get()
            ), 
            daemon=True
        ).start()

    def download_workflow(self, exchange_id, api_key, secret_key, symbols, interval, start_date, end_date):
        """Threaded worker for data retrieval."""
        total = len(symbols)
        try:
            downloader = CryptoDownloader(exchange_id, api_key, secret_key)
            for i, sym in enumerate(symbols):
                if self.is_cancelled:
                    break
                    
                self.status_label.configure(text=f"Fetching {sym} ({i+1}/{total})...")
                success, result = downloader.fetch_ohlcv(sym, interval, start_date, end_date)
                
                if success:
                    path = downloader.save_to_csv(result, sym, interval, start_date, end_date)
                    self.log(f"Saved {sym} to {os.path.basename(path)}", True)
                else:
                    self.log(f"Failed {sym}: {result}", False)
                
                self.progress_bar.set((i+1)/total)
                
            status_text = "Finished" if not self.is_cancelled else "Cancelled"
            self.status_label.configure(text=status_text)
            self.log(f"--- Session {status_text} ---")
            
        except Exception as e:
            self.log(f"Critical Error: {str(e)}", False)
        finally:
            self.download_btn.configure(state="normal")
            self.cancel_btn.configure(state="disabled")

    def cancel_download(self):
        """Request safely stopping the download loop."""
        self.is_cancelled = True
        self.cancel_btn.configure(state="disabled")

if __name__ == "__main__":
    app = App()
    app.mainloop()
