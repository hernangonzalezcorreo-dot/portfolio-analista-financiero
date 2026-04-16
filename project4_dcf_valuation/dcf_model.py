"""
DCF Valuation Model — Falabella S.A. (FALABELLA.SN)
Author: Hernán González Gaete
Description: Full Discounted Cash Flow model with sensitivity analysis,
             scenario planning (bull/base/bear) and equity value per share.
             Based on public financial data from CMF / Bolsa de Comercio.
"""

import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────
#  HISTORICAL FINANCIALS (CLP Millones) — FALABELLA S.A.
#  Source: CMF / Memoria Anual 2022-2024 (valores referenciales)
# ─────────────────────────────────────────────────────────────────

HISTORICAL = {
    'year':          [2020,    2021,    2022,    2023,    2024],
    'revenue':       [5_820,   7_450,   7_980,   8_210,   8_490],   # CLP bn
    'ebitda':        [750,     1_120,   1_050,   980,     1_010],
    'ebit':          [320,     680,     620,     560,     590],
    'net_income':    [-180,    320,     280,     240,     260],
    'capex':         [420,     510,     480,     440,     460],
    'd_and_a':       [430,     440,     430,     420,     420],
    'nwc_change':    [85,      -120,    90,      60,      40],
    'shares_mm':     [2_756,   2_756,   2_756,   2_756,   2_756],
}

HISTORICAL_DF = pd.DataFrame(HISTORICAL).set_index('year')

# ─────────────────────────────────────────────────────────────────
#  WACC CALCULATION
# ─────────────────────────────────────────────────────────────────

def calculate_wacc(
    risk_free: float = 0.0500,       # BCCh 10Y BTP yield
    equity_risk_premium: float = 0.0600,  # Chile ERP (Damodaran)
    beta: float = 1.15,               # Falabella beta vs IPSA
    pre_tax_cost_debt: float = 0.0750,
    tax_rate: float = 0.27,
    equity_weight: float = 0.60,
    debt_weight: float = 0.40,
) -> dict:
    """
    WACC = Ke × E/(D+E) + Kd × (1-t) × D/(D+E)
    
    Ke = rf + β × ERP  (CAPM)
    Kd = pre-tax cost of debt × (1 - corporate tax rate)
    """
    cost_equity = risk_free + beta * equity_risk_premium
    after_tax_cost_debt = pre_tax_cost_debt * (1 - tax_rate)
    wacc = cost_equity * equity_weight + after_tax_cost_debt * debt_weight
    
    return {
        'risk_free': risk_free,
        'equity_risk_premium': equity_risk_premium,
        'beta': beta,
        'cost_equity': cost_equity,
        'pre_tax_cost_debt': pre_tax_cost_debt,
        'after_tax_cost_debt': after_tax_cost_debt,
        'equity_weight': equity_weight,
        'debt_weight': debt_weight,
        'wacc': wacc,
    }


# ─────────────────────────────────────────────────────────────────
#  FCF PROJECTION ENGINE
# ─────────────────────────────────────────────────────────────────

def project_fcf(
    base_revenue: float,
    growth_rates: list,         # Revenue growth by year
    ebitda_margins: list,       # EBITDA margin by year
    capex_as_pct_revenue: list, # Capex/Revenue by year
    nwc_as_pct_revenue: float = 0.03,
    da_as_pct_revenue: float = 0.052,
    tax_rate: float = 0.27,
    projection_years: int = 5,
) -> pd.DataFrame:
    """
    Projects Free Cash Flow to Firm (FCFF) for n years.
    
    FCFF = EBIT × (1-t) + D&A - ΔCapex - ΔNWC
    """
    years = list(range(2025, 2025 + projection_years))
    rows = []
    prev_revenue = base_revenue
    prev_nwc = base_revenue * nwc_as_pct_revenue
    
    for i, year in enumerate(years):
        revenue = prev_revenue * (1 + growth_rates[i])
        ebitda = revenue * ebitda_margins[i]
        da = revenue * da_as_pct_revenue
        ebit = ebitda - da
        nopat = ebit * (1 - tax_rate)
        capex = revenue * capex_as_pct_revenue[i]
        nwc = revenue * nwc_as_pct_revenue
        delta_nwc = nwc - prev_nwc
        fcff = nopat + da - capex - delta_nwc
        
        rows.append({
            'year': year,
            'revenue': round(revenue, 1),
            'revenue_growth': round(growth_rates[i] * 100, 1),
            'ebitda': round(ebitda, 1),
            'ebitda_margin': round(ebitda_margins[i] * 100, 1),
            'ebit': round(ebit, 1),
            'nopat': round(nopat, 1),
            'da': round(da, 1),
            'capex': round(capex, 1),
            'delta_nwc': round(delta_nwc, 1),
            'fcff': round(fcff, 1),
        })
        
        prev_revenue = revenue
        prev_nwc = nwc
    
    return pd.DataFrame(rows).set_index('year')


def terminal_value(fcff_last: float, wacc: float, terminal_growth: float = 0.03) -> float:
    """
    Gordon Growth Model terminal value.
    TV = FCFn × (1+g) / (WACC - g)
    
    Assumes perpetuity growth at terminal_growth rate.
    """
    return fcff_last * (1 + terminal_growth) / (wacc - terminal_growth)


def dcf_valuation(
    fcff_df: pd.DataFrame,
    wacc: float,
    terminal_growth: float,
    net_debt: float,          # CLP bn (positive = company has net debt)
    shares_outstanding: float,  # millions
) -> dict:
    """
    Discounts projected FCFFs + Terminal Value to get Enterprise Value,
    then bridges to Equity Value per share.
    """
    years = fcff_df.index.tolist()
    fcffs = fcff_df['fcff'].tolist()
    
    # PV of projected FCFFs
    pv_fcffs = []
    for i, fcff in enumerate(fcffs):
        pv = fcff / (1 + wacc) ** (i + 1)
        pv_fcffs.append(round(pv, 1))
    
    sum_pv_fcffs = sum(pv_fcffs)
    
    # Terminal Value (discounted)
    tv = terminal_value(fcffs[-1], wacc, terminal_growth)
    pv_tv = tv / (1 + wacc) ** len(fcffs)
    
    # Enterprise Value
    enterprise_value = sum_pv_fcffs + pv_tv
    
    # Equity Value
    equity_value = enterprise_value - net_debt
    equity_per_share = (equity_value * 1_000) / shares_outstanding  # CLP
    
    return {
        'pv_fcffs': pv_fcffs,
        'sum_pv_fcffs': round(sum_pv_fcffs, 1),
        'terminal_value': round(tv, 1),
        'pv_terminal_value': round(pv_tv, 1),
        'tv_pct_ev': round(pv_tv / enterprise_value * 100, 1),
        'enterprise_value': round(enterprise_value, 1),
        'net_debt': net_debt,
        'equity_value': round(equity_value, 1),
        'shares_outstanding_mm': shares_outstanding,
        'equity_per_share_clp': round(equity_per_share, 0),
        'wacc': wacc,
        'terminal_growth': terminal_growth,
    }


# ─────────────────────────────────────────────────────────────────
#  SCENARIOS
# ─────────────────────────────────────────────────────────────────

SCENARIOS = {
    'Bull': {
        'growth_rates':        [0.10, 0.10, 0.09, 0.09, 0.08],
        'ebitda_margins':      [0.135,0.140,0.142,0.145,0.145],
        'capex_pct_rev':       [0.050,0.048,0.048,0.047,0.045],
        'terminal_growth':     0.035,
        'wacc_adjustment':     -0.005,
    },
    'Base': {
        'growth_rates':        [0.06, 0.06, 0.06, 0.05, 0.05],
        'ebitda_margins':      [0.120,0.122,0.124,0.125,0.126],
        'capex_pct_rev':       [0.055,0.053,0.053,0.052,0.050],
        'terminal_growth':     0.030,
        'wacc_adjustment':     0.000,
    },
    'Bear': {
        'growth_rates':        [0.02, 0.02, 0.03, 0.03, 0.04],
        'ebitda_margins':      [0.105,0.106,0.108,0.110,0.112],
        'capex_pct_rev':       [0.060,0.060,0.058,0.057,0.055],
        'terminal_growth':     0.020,
        'wacc_adjustment':     +0.010,
    }
}

BASE_WACC_PARAMS = calculate_wacc()
NET_DEBT = 3_200    # CLP bn
SHARES_MM = 2_756   # millones de acciones
BASE_REVENUE = HISTORICAL_DF.loc[2024, 'revenue']


def run_scenario(scenario_name: str) -> dict:
    s = SCENARIOS[scenario_name]
    wacc = BASE_WACC_PARAMS['wacc'] + s['wacc_adjustment']
    
    fcff_df = project_fcf(
        base_revenue=BASE_REVENUE,
        growth_rates=s['growth_rates'],
        ebitda_margins=s['ebitda_margins'],
        capex_as_pct_revenue=s['capex_pct_rev'],
    )
    
    result = dcf_valuation(
        fcff_df=fcff_df,
        wacc=wacc,
        terminal_growth=s['terminal_growth'],
        net_debt=NET_DEBT,
        shares_outstanding=SHARES_MM,
    )
    result['scenario'] = scenario_name
    result['fcff_projections'] = fcff_df
    return result


def sensitivity_analysis(wacc_range: list, growth_range: list) -> pd.DataFrame:
    """
    2D sensitivity table: equity value per share vs WACC and terminal growth.
    Standard output in any investment bank DCF model.
    """
    rows = []
    for tg in growth_range:
        row = {'terminal_growth': f"{tg:.1%}"}
        for w in wacc_range:
            fcff_df = project_fcf(
                base_revenue=BASE_REVENUE,
                growth_rates=SCENARIOS['Base']['growth_rates'],
                ebitda_margins=SCENARIOS['Base']['ebitda_margins'],
                capex_as_pct_revenue=SCENARIOS['Base']['capex_pct_rev'],
            )
            result = dcf_valuation(fcff_df, w, tg, NET_DEBT, SHARES_MM)
            row[f"WACC={w:.1%}"] = f"${result['equity_per_share_clp']:,.0f}"
        rows.append(row)
    return pd.DataFrame(rows).set_index('terminal_growth')


# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 70)
    print("  MODELO DCF — FALABELLA S.A. (FALABELLA.SN)")
    print("  Bolsa de Comercio de Santiago")
    print("=" * 70)
    
    # WACC
    wacc_params = calculate_wacc()
    print(f"\n🔢 COSTO DE CAPITAL (WACC)")
    print("-" * 50)
    for k, v in wacc_params.items():
        print(f"  {k:30s}: {v:.2%}" if isinstance(v, float) else f"  {k:30s}: {v}")
    
    # Scenarios
    print("\n\n📊 VALORIZACIÓN POR ESCENARIO")
    print("-" * 70)
    
    scenario_results = {}
    for name in ['Bull', 'Base', 'Bear']:
        r = run_scenario(name)
        scenario_results[name] = r
        print(f"\n  [{name.upper()}]")
        print(f"    WACC              : {r['wacc']:.2%}")
        print(f"    Terminal Growth   : {r['terminal_growth']:.2%}")
        print(f"    Enterprise Value  : CLP {r['enterprise_value']:,.0f}bn")
        print(f"    Equity Value/Share: CLP {r['equity_per_share_clp']:,.0f}")
        print(f"    TV % of EV        : {r['tv_pct_ev']:.1f}%")
    
    # FCF projections for base
    print("\n\n📈 PROYECCIONES FCF — ESCENARIO BASE")
    print("-" * 70)
    print(scenario_results['Base']['fcff_projections'].to_string())
    
    # Sensitivity
    print("\n\n📐 ANÁLISIS DE SENSIBILIDAD — Precio/Acción (CLP)")
    print("-" * 70)
    wacc_r = [0.08, 0.09, 0.10, 0.11, 0.12]
    growth_r = [0.02, 0.025, 0.030, 0.035, 0.04]
    sens = sensitivity_analysis(wacc_r, growth_r)
    print(sens.to_string())
    print("\n  Precio mercado referencial: ~CLP 4,200")
    print("\n✅ Modelo completado.")
