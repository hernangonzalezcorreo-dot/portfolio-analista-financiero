"""
Fixed Income & Bond Analysis Dashboard
Author: Hernán González Gaete
Description: Comprehensive bond valuation, duration, convexity, and yield curve analysis
             using real Chilean market instruments (BTP, BCU, BTU).
"""

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from datetime import datetime, date
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────
#  BOND PRICING ENGINE
# ─────────────────────────────────────────────────────────────────

def bond_price(face_value: float, coupon_rate: float, ytm: float,
               periods: int, frequency: int = 2) -> float:
    """
    Calculates the price of a bond given YTM.
    
    Args:
        face_value:   Nominal value of the bond (e.g. 1000)
        coupon_rate:  Annual coupon rate (e.g. 0.05 for 5%)
        ytm:          Yield to Maturity (annual, e.g. 0.045)
        periods:      Total number of coupon periods remaining
        frequency:    Coupon payments per year (default=2 semi-annual)
    
    Returns:
        float: Clean bond price
    """
    coupon = (face_value * coupon_rate) / frequency
    y = ytm / frequency
    price = sum([coupon / (1 + y)**t for t in range(1, periods + 1)])
    price += face_value / (1 + y)**periods
    return price


def yield_to_maturity(face_value: float, coupon_rate: float,
                      market_price: float, periods: int, frequency: int = 2) -> float:
    """
    Calculates YTM using Brent's numerical method.
    """
    def price_diff(ytm):
        return bond_price(face_value, coupon_rate, ytm, periods, frequency) - market_price
    
    try:
        ytm = brentq(price_diff, -0.5, 5.0, xtol=1e-10)
        return ytm
    except ValueError:
        return np.nan


def modified_duration(face_value: float, coupon_rate: float, ytm: float,
                      periods: int, frequency: int = 2) -> float:
    """
    Calculates Modified Duration — sensitivity of price to yield changes.
    A duration of 5 means a 1% increase in yield → ~5% decrease in price.
    """
    coupon = (face_value * coupon_rate) / frequency
    y = ytm / frequency
    price = bond_price(face_value, coupon_rate, ytm, periods, frequency)
    
    # Macaulay Duration (in periods)
    mac_duration = sum([t * (coupon / (1 + y)**t) for t in range(1, periods + 1)])
    mac_duration += periods * (face_value / (1 + y)**periods)
    mac_duration /= price
    
    # Convert to years and apply Hicks correction
    mod_duration = (mac_duration / frequency) / (1 + y)
    return mod_duration


def convexity(face_value: float, coupon_rate: float, ytm: float,
              periods: int, frequency: int = 2) -> float:
    """
    Calculates Convexity — second-order price sensitivity to yield changes.
    Positive convexity is favorable: price rises more than duration predicts
    when yields fall, and falls less when yields rise.
    """
    coupon = (face_value * coupon_rate) / frequency
    y = ytm / frequency
    price = bond_price(face_value, coupon_rate, ytm, periods, frequency)
    
    conv = sum([t * (t + 1) * coupon / (1 + y)**(t + 2) for t in range(1, periods + 1)])
    conv += periods * (periods + 1) * face_value / (1 + y)**(periods + 2)
    conv /= (price * frequency**2)
    return conv


def price_change_estimate(duration: float, convexity: float, 
                           delta_ytm: float, price: float) -> dict:
    """
    Estimates price change using Duration + Convexity approximation.
    
    ΔP/P ≈ -Duration × Δy + 0.5 × Convexity × (Δy)²
    """
    delta_duration = -duration * delta_ytm
    delta_convexity = 0.5 * convexity * delta_ytm**2
    total_change_pct = (delta_duration + delta_convexity) * 100
    
    return {
        'duration_effect_pct': delta_duration * 100,
        'convexity_effect_pct': delta_convexity * 100,
        'total_price_change_pct': total_change_pct,
        'new_price_estimate': price * (1 + delta_duration + delta_convexity)
    }


# ─────────────────────────────────────────────────────────────────
#  CHILEAN MARKET DATA (Representative instruments as of Q1 2025)
# ─────────────────────────────────────────────────────────────────

CHILEAN_BONDS = {
    'BTP-0327': {
        'name': 'Bono del Tesoro Peso 2027',
        'issuer': 'Ministerio de Hacienda - Chile',
        'currency': 'CLP',
        'face_value': 1_000_000,
        'coupon_rate': 0.0600,   # 6.00%
        'ytm': 0.0568,
        'maturity_years': 2,
        'frequency': 2,
        'rating': 'A'
    },
    'BTP-0330': {
        'name': 'Bono del Tesoro Peso 2030',
        'issuer': 'Ministerio de Hacienda - Chile',
        'currency': 'CLP',
        'face_value': 1_000_000,
        'coupon_rate': 0.0550,
        'ytm': 0.0610,
        'maturity_years': 5,
        'frequency': 2,
        'rating': 'A'
    },
    'BTP-0335': {
        'name': 'Bono del Tesoro Peso 2035',
        'issuer': 'Ministerio de Hacienda - Chile',
        'currency': 'CLP',
        'face_value': 1_000_000,
        'coupon_rate': 0.0500,
        'ytm': 0.0640,
        'maturity_years': 10,
        'frequency': 2,
        'rating': 'A'
    },
    'BCU-0330': {
        'name': 'Bono en UF 2030 (BCU)',
        'issuer': 'Banco Central de Chile',
        'currency': 'UF',
        'face_value': 500,       # UF
        'coupon_rate': 0.0275,   # 2.75% real
        'ytm': 0.0290,
        'maturity_years': 5,
        'frequency': 2,
        'rating': 'AAA'
    },
    'BCU-0340': {
        'name': 'Bono en UF 2040 (BCU)',
        'issuer': 'Banco Central de Chile',
        'currency': 'UF',
        'face_value': 500,
        'coupon_rate': 0.0300,
        'ytm': 0.0315,
        'maturity_years': 15,
        'frequency': 2,
        'rating': 'AAA'
    },
    'BTU-0335': {
        'name': 'Bono en UF 2035 (BTU)',
        'issuer': 'Ministerio de Hacienda - Chile',
        'currency': 'UF',
        'face_value': 500,
        'coupon_rate': 0.0250,
        'ytm': 0.0270,
        'maturity_years': 10,
        'frequency': 2,
        'rating': 'A+'
    }
}


def analyze_bond(bond_id: str) -> pd.Series:
    """
    Full analysis of a bond: price, YTM, duration, convexity and stress scenarios.
    """
    b = CHILEAN_BONDS[bond_id]
    periods = b['maturity_years'] * b['frequency']
    
    price = bond_price(b['face_value'], b['coupon_rate'], b['ytm'], periods, b['frequency'])
    dur = modified_duration(b['face_value'], b['coupon_rate'], b['ytm'], periods, b['frequency'])
    conv = convexity(b['face_value'], b['coupon_rate'], b['ytm'], periods, b['frequency'])
    
    # Stress scenarios: +100bps, +200bps, -100bps
    stress_up100 = price_change_estimate(dur, conv, 0.01, price)
    stress_up200 = price_change_estimate(dur, conv, 0.02, price)
    stress_dn100 = price_change_estimate(dur, conv, -0.01, price)
    
    return pd.Series({
        'bond_id': bond_id,
        'name': b['name'],
        'currency': b['currency'],
        'coupon_rate_pct': b['coupon_rate'] * 100,
        'ytm_pct': b['ytm'] * 100,
        'maturity_years': b['maturity_years'],
        'price': round(price, 2),
        'price_vs_par_pct': round((price / b['face_value'] - 1) * 100, 4),
        'modified_duration': round(dur, 4),
        'convexity': round(conv, 4),
        'dv01': round(dur * price * 0.0001, 2),  # Dollar Value of 1bp
        'rating': b['rating'],
        'stress_up100bps_pct': round(stress_up100['total_price_change_pct'], 2),
        'stress_up200bps_pct': round(stress_up200['total_price_change_pct'], 2),
        'stress_dn100bps_pct': round(stress_dn100['total_price_change_pct'], 2),
    })


def build_yield_curve() -> pd.DataFrame:
    """
    Builds yield curve from Chilean sovereign instruments.
    Returns DataFrame with tenors and corresponding yields.
    """
    tenors = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30]
    
    # Representative BCCh/Hacienda nominal curve (CLP) - Q1 2025
    yields_clp = [5.20, 5.25, 5.35, 5.68, 5.90, 6.10, 6.25, 6.40, 6.55, 6.60, 6.65]
    
    # BCU real curve (UF)
    yields_uf = [1.90, 2.00, 2.10, 2.25, 2.40, 2.90, 3.00, 3.15, 3.20, 3.25, 3.30]
    
    df = pd.DataFrame({
        'tenor_years': tenors,
        'yield_clp_pct': yields_clp,
        'yield_uf_pct': yields_uf,
        'breakeven_inflation': [c - u for c, u in zip(yields_clp, yields_uf)]
    })
    return df


def portfolio_duration(positions: list) -> dict:
    """
    Calculates portfolio-level duration and risk metrics.
    
    Args:
        positions: list of (bond_id, face_amount) tuples
    
    Returns:
        dict with portfolio metrics
    """
    total_value = 0
    weighted_duration = 0
    total_dv01 = 0
    
    for bond_id, amount in positions:
        b = CHILEAN_BONDS[bond_id]
        periods = b['maturity_years'] * b['frequency']
        n_bonds = amount / b['face_value']
        
        price = bond_price(b['face_value'], b['coupon_rate'], b['ytm'], periods, b['frequency'])
        dur = modified_duration(b['face_value'], b['coupon_rate'], b['ytm'], periods, b['frequency'])
        
        market_value = n_bonds * price
        total_value += market_value
        weighted_duration += dur * market_value
        total_dv01 += dur * market_value * 0.0001
    
    portfolio_dur = weighted_duration / total_value if total_value > 0 else 0
    
    return {
        'total_market_value': round(total_value, 2),
        'portfolio_duration': round(portfolio_dur, 4),
        'portfolio_dv01': round(total_dv01, 2),
        'loss_at_100bps': round(total_dv01 * 100, 2),
        'loss_at_200bps': round(total_dv01 * 200, 2),
    }


# ─────────────────────────────────────────────────────────────────
#  RUN FULL ANALYSIS
# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 65)
    print("  ANÁLISIS DE RENTA FIJA — MERCADO CHILENO")
    print(f"  Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 65)
    
    # 1. Individual bond analysis
    print("\n📊 ANÁLISIS INDIVIDUAL DE BONOS")
    print("-" * 65)
    results = []
    for bond_id in CHILEAN_BONDS:
        r = analyze_bond(bond_id)
        results.append(r)
    
    df = pd.DataFrame(results)
    display_cols = ['bond_id', 'currency', 'coupon_rate_pct', 'ytm_pct',
                    'maturity_years', 'modified_duration', 'convexity', 'dv01', 'rating']
    print(df[display_cols].to_string(index=False))
    
    # 2. Stress testing
    print("\n\n⚠️  STRESS TEST — IMPACTO POR CAMBIO EN TASAS")
    print("-" * 65)
    stress_cols = ['bond_id', 'maturity_years', 'modified_duration',
                   'stress_up100bps_pct', 'stress_up200bps_pct', 'stress_dn100bps_pct']
    print(df[stress_cols].to_string(index=False))
    print("\n  * stress_up100bps_pct: cambio % en precio si tasas suben 100 pbs")
    print("  * stress_dn100bps_pct: cambio % en precio si tasas bajan 100 pbs")
    
    # 3. Yield curve
    print("\n\n📈 CURVA DE RENDIMIENTO SOBERANA CHILE")
    print("-" * 65)
    yc = build_yield_curve()
    print(yc.to_string(index=False))
    
    # 4. Sample portfolio
    print("\n\n💼 EJEMPLO: ANÁLISIS DE CARTERA")
    print("-" * 65)
    portfolio = [
        ('BTP-0327', 50_000_000),   # CLP 50M en BTP 2027
        ('BTP-0330', 80_000_000),   # CLP 80M en BTP 2030
        ('BCU-0330', 10_000),       # UF 10,000 en BCU 2030
    ]
    port = portfolio_duration(portfolio)
    for k, v in port.items():
        print(f"  {k:30s}: {v:,.2f}")
    
    print("\n✅ Análisis completado. Ver dashboard HTML para visualización interactiva.")
