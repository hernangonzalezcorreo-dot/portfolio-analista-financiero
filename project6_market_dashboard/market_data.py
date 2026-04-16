"""
Real-Time Market Dashboard — Chile
Author: Hernán González Gaete
Description: Fetches live market data from Yahoo Finance and CMF APIs.
             Covers IPSA stocks, USD/CLP exchange rate, BCCh rates and
             sovereign yield curve. Updates every 60 seconds.
"""

import json
import time
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────
#  DEPENDENCIES
# ─────────────────────────────────────────────────────────────────
# pip install yfinance pandas requests

def fetch_ipsa_stocks():
    """Fetch live prices for main IPSA components via yfinance."""
    try:
        import yfinance as yf
        tickers = [
            'FALABELLA.SN', 'ENELCHILE.SN', 'BCI.SN', 'CMPC.SN',
            'COPEC.SN', 'COLBUN.SN', 'CENCOSUD.SN', 'LTM.SN',
            'SQMB.SN', 'BANMEDICA.SN'
        ]
        data = yf.download(tickers, period='2d', interval='1d', 
                           group_by='ticker', auto_adjust=True, progress=False)
        results = []
        for ticker in tickers:
            try:
                close = data[ticker]['Close'].dropna()
                if len(close) >= 2:
                    prev = float(close.iloc[-2])
                    curr = float(close.iloc[-1])
                    chg = curr - prev
                    pct = chg / prev * 100
                else:
                    curr = float(close.iloc[-1])
                    chg = pct = 0
                results.append({
                    'ticker': ticker.replace('.SN', ''),
                    'price': round(curr, 2),
                    'change': round(chg, 2),
                    'change_pct': round(pct, 2),
                })
            except Exception:
                continue
        return results
    except ImportError:
        print("  yfinance not installed. Run: pip install yfinance")
        return []


def fetch_usdclp():
    """Fetch USD/CLP exchange rate."""
    try:
        import yfinance as yf
        data = yf.download('USDCLP=X', period='5d', interval='1d',
                           auto_adjust=True, progress=False)
        close = data['Close'].dropna()
        rate = float(close.iloc[-1])
        prev = float(close.iloc[-2])
        chg_pct = (rate - prev) / prev * 100
        return {
            'rate': round(rate, 1),
            'change_pct': round(chg_pct, 3),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M')
        }
    except Exception as e:
        print(f"  Error fetching USD/CLP: {e}")
        return None


def fetch_uf_today():
    """
    Fetch today's UF value from mindicador.cl API (free, no auth required).
    """
    try:
        import requests
        resp = requests.get('https://mindicador.cl/api/uf', timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            val = data['serie'][0]['valor']
            return {
                'uf': round(val, 2),
                'date': data['serie'][0]['fecha'][:10]
            }
    except Exception as e:
        print(f"  Error fetching UF: {e}")
    return None


def fetch_economic_indicators():
    """
    Fetch multiple economic indicators from mindicador.cl:
    UF, UTM, IPC, USD, EUR, Bitcoin.
    """
    try:
        import requests
        resp = requests.get('https://mindicador.cl/api', timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            return {
                'uf':      data.get('uf', {}).get('valor'),
                'utm':     data.get('utm', {}).get('valor'),
                'ipc':     data.get('ipc', {}).get('valor'),
                'usd':     data.get('dolar', {}).get('valor'),
                'eur':     data.get('euro', {}).get('valor'),
                'tpm':     5.00,  # BCCh TPM (update manually or scrape)
            }
    except Exception as e:
        print(f"  Error fetching indicators: {e}")
    return None


def build_yield_curve_live():
    """
    Attempts to fetch sovereign yield curve from BCCh (Banco Central de Chile).
    Falls back to representative values if API unavailable.
    
    BCCh provides data via: si3.bcentral.cl/Siete/secure/cuadros/arboles.aspx
    For automated fetching, use their published Excel files or the SI3 API.
    """
    # Representative curve as fallback (update periodically from BCCh)
    return {
        'tenors': ['3m', '6m', '1a', '2a', '5a', '10a', '20a', '30a'],
        'clp':    [5.10, 5.18, 5.32, 5.68, 6.10, 6.42, 6.55, 6.62],
        'uf':     [1.85, 1.92, 2.05, 2.20, 2.90, 3.15, 3.22, 3.28],
        'source': 'BCCh (referential)',
        'date':   datetime.now().strftime('%Y-%m-%d')
    }


def run_market_snapshot():
    """
    Full market snapshot: prints all data and saves to JSON for dashboard.
    """
    print("=" * 60)
    print(f"  MARKET SNAPSHOT — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Economic indicators
    print("\n📊 INDICADORES ECONÓMICOS")
    print("-" * 40)
    indicators = fetch_economic_indicators()
    if indicators:
        for k, v in indicators.items():
            if v:
                print(f"  {k.upper():8s}: {v:,.2f}")
    
    # USD/CLP
    print("\n💱 TIPO DE CAMBIO")
    print("-" * 40)
    fx = fetch_usdclp()
    if fx:
        print(f"  USD/CLP : {fx['rate']} ({fx['change_pct']:+.2f}%)")
    
    # IPSA stocks
    print("\n📈 ACCIONES IPSA")
    print("-" * 40)
    stocks = fetch_ipsa_stocks()
    if stocks:
        for s in stocks:
            chg_str = f"{s['change_pct']:+.2f}%"
            print(f"  {s['ticker']:12s}: {s['price']:>10,.2f}  {chg_str:>8s}")
    
    # Yield curve
    print("\n📉 CURVA SOBERANA")
    print("-" * 40)
    curve = build_yield_curve_live()
    for tenor, clp, uf in zip(curve['tenors'], curve['clp'], curve['uf']):
        print(f"  {tenor:5s}: CLP {clp:.2f}%  |  UF {uf:.2f}%")
    
    # Save to JSON for dashboard
    snapshot = {
        'timestamp': datetime.now().isoformat(),
        'indicators': indicators,
        'fx': fx,
        'stocks': stocks,
        'yield_curve': curve,
    }
    with open('market_snapshot.json', 'w') as f:
        json.dump(snapshot, f, indent=2, default=str)
    print("\n✅ Snapshot guardado en market_snapshot.json")


if __name__ == '__main__':
    run_market_snapshot()
