import streamlit as st
import yfinance as yf
import pandas_ta as ta
import pandas as pd
import warnings
warnings.filterwarnings("ignore")

# Web Sayfası Ayarları
st.set_page_config(page_title="Yatırım Anayasası v2", layout="centered")
st.title("Yatırım Anayasası - Global Tarayıcı")
st.markdown("S&P 500 ve Nasdaq 100 endekslerindeki tüm hisseler acımasızca taranıyor.")
st.divider()

# 1. ADIM: Endeks Hisselerini Canlı Olarak Wikipedia'dan Çeken Fonksiyon (Hafıza Korumalı)
@st.cache_data(ttl=3600) # Listeyi saatte bir günceller, her saniye internete gidip vakit kaybetmez
def endeks_hisselerini_getir():
    try:
        # S&P 500 Listesi
        sp500_url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        sp500_table = pd.read_html(sp500_url)[0]
        sp500_tickers = sp500_table['Symbol'].tolist()
        
        # Nasdaq 100 Listesi
        nasdaq_url = "https://en.wikipedia.org/wiki/Nasdaq-100"
        nasdaq_table = pd.read_html(nasdaq_url)[4] # Genellikle 4. tablo bileşenleri içerir
        nasdaq_tickers = nasdaq_table['Ticker'].tolist()
        
        # İki listeyi birleştir ve mükerrer olanları (aynı hisseleri) temizle
        tum_hisseler = list(set(sp500_tickers + nasdaq_tickers))
        
        # Yfinance için hatalı karakterleri temizle (Örn: BRK.B -> BRK-B)
        temiz_hisseler = [t.replace('.', '-') for t in tum_hisseler if isinstance(t, str)]
        
        return sorted(temiz_hisseler)
    except Exception as e:
        # Wikipedia'da sorun olursa yedek bir acil durum listesi dön
        return ["AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "TSLA", "SOFI", "PLTR", "RIVN"]

# Hisseleri arka planda hazırla
hisse_havuzu = endeks_hisselerini_getir()
st.info(f"Aktif Tarama Havuzu: S&P 500 + Nasdaq 100 ({len(hisse_havuzu)} Benzersiz Hisse Bulundu)")

# 2. ADIM: Tarama Mekanizması
if st.button("600 Hisseyi Birden Tara"):
    uygun_hisseler = []
    
    # Telefon ekranında ilerleme çubuğu gösterelim ki işlem takip edilebilsin
    ilerleme_barı = st.progress(0)
    durum_yazisi = st.empty()
    
    toplam_hisse = len(hisse_havuzu)
    
    for index, ticker in enumerate(hisse_havuzu):
        # İlerleme çubuğunu güncelle
        yuzde = int((index + 1) / toplam_hisse * 100)
        ilerleme_barı.progress(yuzde)
        durum_yazisi.text(f"Taranıyor: {ticker} ({index+1}/{toplam_hisse})")
        
        try:
            # Hız kazanmak için sadece son 1 aylık veri yeterli (9 ve 21 EMA için uygundur)
            df = yf.download(ticker, period="1mo", progress=False, show_errors=False)
            if df.empty or len(df) < 22: continue
            
            # Teknik Analiz Hesaplamaları
            df.ta.rsi(length=14, append=True)
            df.ta.stoch(append=True)
            df.ta.ema(length=9, append=True)
            df.ta.ema(length=21, append=True)
            
            # Sütun isimlerini yakala
            rsi_col = [col for col in df.columns if 'RSI' in col][0]
            stoch_col = [col for col in df.columns if 'STOCHk' in col][0]
            ema9_col = [col for col in df.columns if 'EMA_9' in col][0]
            ema21_col = [col for col in df.columns if 'EMA_21' in col][0]
            
            son = df.iloc[-1]
            onceki = df.iloc[-2]
            
            # --- YATIRIM ANAYASASI KATI FILTRELERI ---
            kural_5 = float(son['Close']) <= 50 # Fiyat 50$ altı mı?
            kural_6 = float(son[rsi_col]) <= 40  # RSI dipte mi?
            kural_7 = float(son[stoch_col]) <= 20 # Stokastik aşırı satışta mı?
            
            # 9 EMA'nın 21 EMA'yı tam bugün yukarı kestiği an (Trend Dönüşü)
            kural_9_kesisim = float(onceki[ema9_col]) <= float(onceki[ema21_col]) and float(son[ema9_col]) > float(son[ema21_col])
            
            if kural_5 and kural_6 and kural_7 and kural_9_kesisim:
                fiyat = float(son['Close'])
                uygun_hisseler.append({
                    "Sembol": ticker,
                    "Anlık Fiyat": f"${round(fiyat, 2)}",
                    "Limit Giriş (Emir)": f"${round(fiyat, 2)}",
                    "Kâr Al (TP %25)": f"${round(fiyat * 1.25, 2)}",
                    "Zarar Kes (SL %5)": f"${round(fiyat * 0.95, 2)}",
                    "RSI / Stoch": f"{round(float(son[rsi_col]),1)} / {round(float(son[stoch_col]),1)}"
                })
        except:
            continue
            
    # Tarama bitti, arayüzü temizle ve sonuçları bas
    durum_yazisi.empty()
    ilerleme_barı.empty()
    st.divider()
    
    if uygun_hisseler:
        st.success(f"Anayasa Filtresinden Geçebilen {len(uygun_hisseler)} Aslan Tespit Edildi!")
        st.dataframe(pd.DataFrame(uygun_hisseler), use_container_width=True)
    else:
        st.warning("600 hisse tarandı. Anayasa kurallarına uyan TEK BİR hisse bile yok. Disiplini bozma, nakitte beklemeye devam et.")
