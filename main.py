import threading
import time
from datetime import datetime
import numpy as np
import pandas as pd
import yfinance as yf

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel
from kivymd.uix.selectioncontrol import MDSwitch
from kivymd.uix.textfield import MDTextField
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.uix.scrollview import ScrollView

# Mobile User Interface Layout Sheet
KV = '''
MDBoxLayout:
    orientation: 'vertical'
    padding: dp(10)
    spacing: dp(10)
    md_bg_color: 0.04, 0.05, 0.08, 1  # Matches your dark #0b0e14 theme

    MDLabel:
        text: "MARKETAXIS MOBILE OPERATIONAL COCKPIT"
        font_style: "H6"
        theme_text_color: "Custom"
        text_color: 0, 0.9, 1, 1
        halign: "center"
        size_hint_y: None
        height: dp(30)

    MDBoxLayout:
        orientation: 'horizontal'
        spacing: dp(10)
        size_hint_y: None
        height: dp(50)
        MDTextField:
            id: ticker_input
            text: "^NSEI"
            hint_text: "Search Asset Ticker"
            line_color_focus: 0, 0.9, 1, 1
        MDRaisedButton:
            text: "EXECUTE ENGINE"
            md_bg_color: 0.16, 0.38, 1, 1
            on_release: app.toggle_execution_stream()

    MDCard:
        orientation: 'vertical'
        padding: dp(8)
        size_hint_y: None
        height: dp(70)
        md_bg_color: 0.09, 0.1, 0.15, 1
        MDLabel:
            text: "LIVE MARKET VALUE"
            font_style: "Caption"
            theme_text_color: "Secondary"
        MDLabel:
            id: price_label
            text: "Rs 0.00"
            font_style: "H5"
            bold: True

    MDCard:
        orientation: 'vertical'
        padding: dp(8)
        size_hint_y: None
        height: dp(90)
        md_bg_color: 0.12, 0.13, 0.18, 1
        MDLabel:
            id: target_entry
            text: "Entry Target: -"
            font_style: "Body2"
        MDLabel:
            id: target_sl
            text: "Stop-Loss (SuperTrend Floor): -"
            font_style: "Body2"
            theme_text_color: "Error"
        MDLabel:
            id: target_tp
            text: "Profit Target (3R Metric): -"
            font_style: "Body2"
            theme_text_color: "Success"

    MDLabel:
        id: direction_banner
        text: "REGIME ANALYSIS FRONT: READY"
        halign: "center"
        bold: True
        size_hint_y: None
        height: dp(40)

    MDLabel:
        text: "🔍 LIVE BACKGROUND INDEX RADAR"
        font_style: "Subtitle2"
        theme_text_color: "Custom"
        text_color: 0, 0.9, 1, 1
        size_hint_y: None
        height: dp(20)

    MDCard:
        padding: dp(6)
        md_bg_color: 0.03, 0.04, 0.07, 1
        ScrollView:
            MDLabel:
                id: radar_console
                text: "Waiting for multi-asset background stream data channels..."
                font_style: "Caption"
                size_hint_y: None
                height: self.texture_size[1]
'''

class MarketAxisMobileApp(MDApp):
    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.stream_active = False
        self.screen_ui = Builder.load_string(KV)
        return self.screen_ui

    def on_start(self):
        # Start the continuous background momentum scanner radar loop
        threading.Thread(target=self.background_radar_worker, daemon=True).start()

    def toggle_execution_stream(self):
        if self.stream_active:
            self.stream_active = False
            self.root.ids.direction_banner.text = "REGIME STRATEGY PAUSED"
            self.root.ids.direction_banner.md_bg_color = [0.2, 0.2, 0.2, 1]
        else:
            self.stream_active = True
            self.root.ids.direction_banner.text = "ANALYSIS IN PROGRESS"
            self.root.ids.direction_banner.md_bg_color = [0.1, 0.1, 0.2, 1]
            self.trigger_calculation_cycle()

    def trigger_calculation_cycle(self):
        if not self.stream_active: return
        ticker = self.root.ids.ticker_input.text.strip()
        threading.Thread(target=self.core_strategy_math_processor, args=(ticker,), daemon=True).start()

    def core_strategy_math_processor(self, symbol):
        try:
            df = yf.download(symbol, period="1mo", interval="5m", progress=False)
            df_htf = yf.download(symbol, period="1mo", interval="1h", progress=False)
            if df.empty or len(df) < 25 or df_htf.empty: return
            
            if isinstance(df.columns, pd.MultiIndex): df.columns = [c[0] for c in df.columns]
            if isinstance(df_htf.columns, pd.MultiIndex): df_htf.columns = [c[0] for c in df_htf.columns]
            df.columns = [str(c).capitalize() for c in df.columns]
            df_htf.columns = [str(c).capitalize() for c in df_htf.columns]
            df = df.dropna(); df_htf = df_htf.dropna()

            # Strategy math pipelines
            df['ema9'] = df['Close'].ewm(span=9, adjust=False).mean()
            df['ema15'] = df['Close'].ewm(span=15, adjust=False).mean()
            df['atr_10'] = (df['High'] - df['Low']).rolling(10).mean()
            df['st_floor'] = ((df['High'] + df['Low']) / 2) - (3.0 * df['atr_10'])
            
            # Hull Moving Average
            wma_half = df['Close'].rolling(4).mean()
            wma_full = df['Close'].rolling(9).mean()
            df['hma'] = ((2 * wma_half) - wma_full).rolling(3).mean()

            df_htf['ema9_htf'] = df_htf['Close'].ewm(span=9, adjust=False).mean()
            df_htf['ema21_htf'] = df_htf['Close'].ewm(span=21, adjust=False).mean()
            
            lp = float(df['Close'].iloc[-1])
            vol_avg = df['Volume'].iloc[-6:-1].mean()
            vol_spike = float(df['Volume'].iloc[-1]) > (vol_avg * 1.5)
            
            alpha_buy = df['ema9'].iloc[-1] > df['ema15'].iloc[-1]
            alpha_sell = df['ema9'].iloc[-1] < df['ema15'].iloc[-1]
            hma_bullish = df['hma'].iloc[-1] > df['hma'].iloc[-2]
            hma_bearish = df['hma'].iloc[-1] < df['hma'].iloc[-2]
            st_bullish = lp > df['st_floor'].iloc[-1]
            st_bearish = lp < df['st_floor'].iloc[-1]
            htf_bullish = df_htf['ema9_htf'].iloc[-1] > df_htf['ema21_htf'].iloc[-1]
            htf_bearish = df_htf['ema9_htf'].iloc[-1] < df_htf['ema21_htf'].iloc[-1]

            buy_votes = sum([alpha_buy, hma_bullish, st_bullish, vol_spike])
            sell_votes = sum([alpha_sell, hma_bearish, st_bearish, vol_spike])

            final_regime = "HOLD"
            if buy_votes >= 3 and htf_bullish: final_regime = "CALL"
            elif sell_votes >= 3 and htf_bearish: final_regime = "PUT"
            elif (st_bullish or st_bearish) and not vol_spike: final_regime = "TRAP"

            st_stop = float(df['st_floor'].iloc[-1])
            risk = abs(lp - st_stop)
            if risk < (lp * 0.002): risk = lp * 0.004
            
            tp = lp + (risk * 3.0) if final_regime != "PUT" else lp - (risk * 3.0)
            sl = lp - risk if final_regime != "PUT" else lp + risk

            # Dispatch safely onto mobile UI thread update loops
            Clock.schedule_once(lambda dt: self.update_mobile_dashboard(lp, final_regime, sl, tp), 0)
        except Exception as e:
            print(f"Mobile processing thread error: {e}")

        # Queue next execution tick recursively
        Clock.schedule_once(lambda dt: self.trigger_calculation_cycle(), 10)

    def update_mobile_dashboard(self, current_price, regime, sl, tp):
        self.root.ids.price_label.text = f"Rs {current_price:,.2f}"
        self.root.ids.target_entry.text = f"Entry Target: Rs {current_price:,.2f}"
        self.root.ids.target_sl.text = f"Stop-Loss (SuperTrend): Rs {sl:,.2f}"
        self.root.ids.target_tp.text = f"Profit Target (3R Metric): Rs {tp:,.2f}"
        
        self.root.ids.direction_banner.text = f"MACRO REGIME FRONT: {regime}"
        if regime == "CALL": self.root.ids.direction_banner.md_bg_color = [0.05, 0.6, 0.4, 1]
        elif regime == "PUT": self.root.ids.direction_banner.md_bg_color = [0.95, 0.1, 0.2, 1]
        elif regime == "TRAP": self.root.ids.direction_banner.md_bg_color = [0.95, 0.8, 0.15, 1]
        else: self.root.ids.direction_banner.md_bg_color = [0.15, 0.18, 0.25, 1]

    def background_radar_worker(self):
        watchlist = {"^NSEI": "NIFTY 50", "^NSEBANK": "BANK NIFTY", "LODHA.NS": "LODHA", "HDFCBANK.NS": "HDFC BANK", "INFY.NS": "INFOSYS"}
        while True:
            text_payload = "⚡ ACTIVE BACKGROUND RADAR DISPATCH:\n"
            for ticker, name in watchlist.items():
                try:
                    df = yf.download(ticker, period="5d", interval="5m", progress=False)
                    if df.empty: continue
                    if isinstance(df.columns, pd.MultiIndex): df.columns = [c[0] for c in df.columns]
                    df.columns = [str(c).capitalize() for c in df.columns]
                    
                    # Core multi-indicator mapping logic
                    df['liq_high'] = df['High'].rolling(20).max()
                    df['liq_low'] = df['Low'].rolling(20).min()
                    c_h, c_l, c_c = df['High'].iloc[-1], df['Low'].iloc[-1], df['Close'].iloc[-1]
                    
                    status = "HOLD"
                    if c_l < df['liq_low'].iloc[-2] and c_c > df['liq_low'].iloc[-2]: status = "CALL"
                    elif c_h > df['liq_high'].iloc[-2] and c_c < df['liq_high'].iloc[-2]: status = "PUT"
                    
                    if status != "HOLD":
                        text_payload += f" ▪️ {name}: {status}\n"
                except: pass
            
            def set_radar_text(text): self.root.ids.radar_console.text = text
            Clock.schedule_once(lambda dt, txt=text_payload: set_radar_text(txt), 0)
            time.sleep(20)

if __name__ == '__main__':
    MarketAxisMobileApp().run()