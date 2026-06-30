import streamlit as st
import yfinance as yf
import pandas as pd
import warnings
warnings.filterwarnings("ignore")

# Web Sayfası Ayarları
st.set_page_config(page_title="Yatırım Anayasası v2", layout="centered")
st.title("Yatırım Anayasası - Global Tarayıcı")
st.markdown("S&P 500 ve Nasdaq 100 endekslerindeki tüm hisseler acımasızca taranıyor.")
st.divider()

# --- SAF MATEMATİKSEL İNDİKATÖR FONKSİYONLARI ---
def hesapla_ema(veri, periyot):
    return veri.ewm(span=periyot, adjust=False).mean()

def hesapla_rsi(veri, periyot=14):
    fark = veri.diff()
    yukari = fark.clip(lower=0)
    asagi = -1 * fark.clip(upper=0)
    ema_yukari = yukari.ewm(com=periyot-1, adjust=False).mean()
    ema_asagi = asagi.ewm(com=periyot-1, adjust=False).mean()
    rs = ema_yukari / ema_asagi
    return 100 - (100 / (1 + rs))

def hesapla_stokastik(yuksek, dusuk, kapanis, periyot=14):
    en_dusuk = dusuk.rolling(window=periyot).min()
    en_yuksek = yuksek.rolling(window=periyot).max()
    return 100 * ((kapanis - en_dusuk) / (en_yuksek - en_dusuk))

# 1. ADIM: Endeks Hisselerini Wikipedia'dan Çek
@st.cache_data(ttl=3600)
def endeks_hisselerini_getir():
    try:
        sp500_url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        sp500_table = pd.read_html(sp500_url, flavor='bs4')[0]
        sp500_tickers = sp500_table['Symbol'].tolist()
        
        nasdaq_url = "https://en.wikipedia.org/wiki/Nasdaq-100"
        nasdaq_table = pd.read_html(nasdaq_url, flavor='bs4')[4]
        nasdaq_tickers = nasdaq_table['Ticker'].tolist()
        
        tum_hisseler = list(set(sp500_tickers + nasdaq_tickers))
        temiz_hisseler = [t.replace('.', '-') for t in tum_hisseler if isinstance(t, str)]
        return sorted(temiz_hisseler)
    except:
        return ["AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "TSLA", "SOFI", "PLTR", "RIVN"]

hisse_havuzu = endeks_hisselerini_getir()
st.info(f"Aktif Tarama Havuzu: S&P 500 + Nasdaq 100 ({len(hisse_havuzu)} Hisse)")

# 2. ADIM: Tarama Mekanizması
if st.button("600 Hisseyi Birden Tara"):
    uygun_hisseler = []
    
    ilerleme_barı = st.progress(0)
    durum_yazisi = st.empty()
    toplam_hisse = len(hisse_havuzu)
    
    for index, ticker in enumerate(hisse_havuzu):
        yuzde = int((index + 1) / toplam_hisse * 100)
        ilerleme_barı.progress(yuzde)
        durum_yazisi.text(f"Taranıyor: {ticker} ({index+1}/{toplam_hisse})")
        
        try:
            df = yf.download(ticker, period="1mo", progress=False, show_errors=False)
            if df.empty or len(df) < 22: continue
            
            # Formülleri Uygula (Dış kütüphane yok)
            close = df['Close'].squeeze()
            high = df['High'].squeeze()
            low = df['Low'].squeeze()
            
            rsi = hesapla_rsi(close)
            stoch = hesapla_stokastik(high, low, close)
            ema9 = hesapla_ema(close, 9)
            ema21 = hesapla_ema(close, 21)
            
            son_kapanis = float(close.iloc[-1])
            son_rsi = float(rsi.iloc[-1])
            son_stoch = float(stoch.iloc[-1])
            
            son_ema9 = float(ema9.iloc[-1])
            son_ema21 = float(ema21.iloc[-1])
            onceki_ema9 = float(ema9.iloc[-2])
            onceki_ema21 = float(ema21.iloc[-2])
            
            # --- YATIRIM ANAYASASI ---
            kural_5 = son_kapanis <= 50
            kural_6 = son_rsi <= 40
            kural_7 = son_stoch <= 20
            kural_9_kesisim = (onceki_ema9 <= onceki_ema21) and (son_ema9 > son_ema21)
            
            if kural_5 and kural_6 and kural_7 and kural_9_kesisim:
                uygun_hisseler.append({
                    "Sembol": ticker,
                    "Fiyat": f"${round(son_kapanis, 2)}",
                    "Kâr Al (%25)": f"${round(son_kapanis * 1.25, 2)}",
                    "Zarar Kes (%5)": f"${round(son_kapanis * 0.95, 2)}",
                    "RSI": round(son_rsi, 1),
                    "Stoch": round(son_stoch, 1)
                })
        except:
            continue
            
    durum_yazisi.empty()
    ilerleme_barı.empty()
    st.divider()
    
    if uygun_hisseler:
        st.success(f"Filtreden Geçen {len(uygun_hisseler)} Hisse Bulundu!")
        st.dataframe(pd.DataFrame(uygun_hisseler), use_container_width=True)
    else:
        st.warning("600 hisse tarandı. Kurallara uyan hisse yok. Nakitte kalın.")
