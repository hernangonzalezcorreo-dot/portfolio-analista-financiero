"""
FP&A Budget Model — Planificación Financiera Anual
Author: Hernán González Gaete
Description: Full Financial Planning & Analysis model with:
             - Annual budget construction (bottom-up)
             - Budget vs Actual variance analysis
             - Quarterly reforecast engine
             - Automatic alert system for deviations
             - Rolling forecast with trend adjustment
"""

import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

np.random.seed(7)

# ─────────────────────────────────────────────────────────────────
#  BUDGET CONSTRUCTION — BOTTOM-UP
# ─────────────────────────────────────────────────────────────────

BUDGET_ASSUMPTIONS = {
    'revenue_growth_vs_prior': 0.08,     # 8% crecimiento sobre 2024 real
    'gross_margin_target': 0.42,         # 42% margen bruto objetivo
    'opex_as_pct_revenue': 0.22,         # 22% OpEx sobre revenue
    'da_monthly_fixed': 88,              # CLP millones, fijo
    'interest_monthly': 29,              # CLP millones, fijo
    'tax_rate': 0.27,
    'seasonality_factors': [             # Factor estacional por mes
        0.85, 0.88, 0.92, 0.95, 0.98, 1.00,
        1.02, 1.05, 1.08, 1.12, 1.18, 1.30
    ],
    'annual_revenue_base': 35_200,       # CLP millones (2024 real × 12)
}

DEPARTMENTS = {
    'Ventas':         {'headcount': 45, 'salary_avg': 2.8, 'overhead_pct': 0.35, 'target_revenue_M': 8_200},
    'Marketing':      {'headcount': 12, 'salary_avg': 3.2, 'overhead_pct': 0.40, 'target_revenue_M': 0},
    'Operaciones':    {'headcount': 28, 'salary_avg': 2.4, 'overhead_pct': 0.25, 'target_revenue_M': 0},
    'Finanzas':       {'headcount': 8,  'salary_avg': 4.1, 'overhead_pct': 0.20, 'target_revenue_M': 0},
    'TI':             {'headcount': 15, 'salary_avg': 4.8, 'overhead_pct': 0.30, 'target_revenue_M': 0},
    'RRHH':           {'headcount': 6,  'salary_avg': 3.5, 'overhead_pct': 0.20, 'target_revenue_M': 0},
}


def build_annual_budget(year: int = 2025) -> pd.DataFrame:
    """
    Constructs bottom-up monthly budget for a full year.
    """
    assumptions = BUDGET_ASSUMPTIONS
    base = assumptions['annual_revenue_base']
    growth = assumptions['revenue_growth_vs_prior']
    annual_rev = base * (1 + growth)
    
    months = pd.date_range(start=f'{year}-01-01', periods=12, freq='MS')
    seasonality = assumptions['seasonality_factors']
    season_sum = sum(seasonality)
    
    budget = []
    for i, (month, s) in enumerate(zip(months, seasonality)):
        rev = annual_rev * s / season_sum
        cogs = rev * (1 - assumptions['gross_margin_target'])
        gross_profit = rev - cogs
        opex = rev * assumptions['opex_as_pct_revenue']
        ebitda = gross_profit - opex
        da = assumptions['da_monthly_fixed']
        ebit = ebitda - da
        interest = assumptions['interest_monthly']
        ebt = ebit - interest
        tax = max(ebt * assumptions['tax_rate'], 0)
        net_income = ebt - tax
        
        budget.append({
            'year': year,
            'month': i + 1,
            'month_name': month.strftime('%b-%Y'),
            'period': month,
            'revenue_budget': round(rev, 1),
            'cogs_budget': round(cogs, 1),
            'gross_profit_budget': round(gross_profit, 1),
            'gross_margin_budget': round(gross_profit / rev * 100, 2),
            'opex_budget': round(opex, 1),
            'ebitda_budget': round(ebitda, 1),
            'ebitda_margin_budget': round(ebitda / rev * 100, 2),
            'da_budget': round(da, 1),
            'ebit_budget': round(ebit, 1),
            'interest_budget': round(interest, 1),
            'net_income_budget': round(net_income, 1),
        })
    
    return pd.DataFrame(budget)


def generate_actuals(budget_df: pd.DataFrame, closed_months: int = 3) -> pd.DataFrame:
    """
    Generates actual results for closed months with realistic variances.
    January typically over-performs, February/March show mixed results.
    """
    actuals = []
    for _, row in budget_df.iterrows():
        if row['month'] > closed_months:
            break
        
        # Realistic variance patterns
        rev_variance = {1: 0.034, 2: -0.018, 3: 0.028}.get(row['month'], 0)
        margin_variance = {1: 0.005, 2: -0.008, 3: 0.003}.get(row['month'], 0)
        opex_variance = {1: -0.012, 2: 0.022, 3: 0.008}.get(row['month'], 0)
        
        rev_actual = row['revenue_budget'] * (1 + rev_variance)
        gross_margin_actual = (row['gross_margin_budget'] / 100) + margin_variance
        gross_profit_actual = rev_actual * gross_margin_actual
        cogs_actual = rev_actual - gross_profit_actual
        opex_pct_actual = (row['opex_budget'] / row['revenue_budget']) * (1 + opex_variance)
        opex_actual = rev_actual * opex_pct_actual
        ebitda_actual = gross_profit_actual - opex_actual
        da_actual = row['da_budget'] * (1 + np.random.normal(0, 0.02))
        ebit_actual = ebitda_actual - da_actual
        interest_actual = row['interest_budget']
        ebt_actual = ebit_actual - interest_actual
        tax_actual = max(ebt_actual * 0.27, 0)
        net_income_actual = ebt_actual - tax_actual
        
        actuals.append({
            'month': row['month'],
            'month_name': row['month_name'],
            'revenue_actual': round(rev_actual, 1),
            'cogs_actual': round(cogs_actual, 1),
            'gross_profit_actual': round(gross_profit_actual, 1),
            'gross_margin_actual': round(gross_margin_actual * 100, 2),
            'opex_actual': round(opex_actual, 1),
            'ebitda_actual': round(ebitda_actual, 1),
            'ebitda_margin_actual': round(ebitda_actual / rev_actual * 100, 2),
            'net_income_actual': round(net_income_actual, 1),
        })
    
    return pd.DataFrame(actuals)


def variance_analysis(budget_df: pd.DataFrame, actuals_df: pd.DataFrame) -> pd.DataFrame:
    """
    Budget vs Actual variance analysis with traffic light alerts.
    """
    merged = budget_df[budget_df['month'] <= len(actuals_df)].merge(
        actuals_df, on=['month', 'month_name']
    )
    
    for metric in ['revenue', 'gross_profit', 'ebitda', 'net_income']:
        budget_col = f'{metric}_budget'
        actual_col = f'{metric}_actual'
        merged[f'{metric}_var_abs'] = merged[actual_col] - merged[budget_col]
        merged[f'{metric}_var_pct'] = (merged[f'{metric}_var_abs'] / merged[budget_col] * 100).round(2)
        
        # Traffic light: Green >+2%, Amber -2% to +2%, Red <-2%
        merged[f'{metric}_alert'] = merged[f'{metric}_var_pct'].apply(
            lambda x: '🟢' if x > 2 else ('🔴' if x < -2 else '🟡')
        )
    
    return merged


def quarterly_reforecast(budget_df: pd.DataFrame, actuals_df: pd.DataFrame,
                          reforecast_quarter: int = 1) -> pd.DataFrame:
    """
    Reforecast remaining quarters based on:
    1. Actual performance trend from closed months
    2. Adjustment factor applied to budget for open months
    """
    closed_months = len(actuals_df)
    
    # Calculate trend adjustment from actuals vs budget
    rev_actual_total = actuals_df['revenue_actual'].sum()
    rev_budget_closed = budget_df[budget_df['month'] <= closed_months]['revenue_budget'].sum()
    trend_factor = rev_actual_total / rev_budget_closed
    
    reforecast = []
    for _, row in budget_df.iterrows():
        if row['month'] <= closed_months:
            # Use actuals for closed months
            actual_row = actuals_df[actuals_df['month'] == row['month']].iloc[0]
            reforecast.append({
                'month': row['month'],
                'month_name': row['month_name'],
                'revenue_rf': actual_row['revenue_actual'],
                'ebitda_rf': actual_row['ebitda_actual'],
                'net_income_rf': actual_row['net_income_actual'],
                'type': 'Actual',
            })
        else:
            # Apply trend factor to remaining budget months
            adj = min(trend_factor * (1 - (row['month'] - closed_months) * 0.005), 1.15)
            reforecast.append({
                'month': row['month'],
                'month_name': row['month_name'],
                'revenue_rf': round(row['revenue_budget'] * adj, 1),
                'ebitda_rf': round(row['ebitda_budget'] * adj * 0.98, 1),
                'net_income_rf': round(row['net_income_budget'] * adj * 0.96, 1),
                'type': 'Reforecast',
            })
    
    return pd.DataFrame(reforecast)


def department_budget_summary() -> pd.DataFrame:
    """
    Bottom-up department OpEx budget with headcount costs.
    """
    rows = []
    for dept, params in DEPARTMENTS.items():
        salary_total = params['headcount'] * params['salary_avg'] * 12  # Annual CLP M
        overhead = salary_total * params['overhead_pct']
        total_cost = salary_total + overhead
        rows.append({
            'Departamento': dept,
            'Headcount': params['headcount'],
            'Salario Prom. M': params['salary_avg'],
            'Costo Salarios M': round(salary_total, 1),
            'Overhead M': round(overhead, 1),
            'Costo Total M': round(total_cost, 1),
            'Revenue Target M': params.get('target_revenue_M', 0),
        })
    
    df = pd.DataFrame(rows)
    df.loc[len(df)] = ['TOTAL', df['Headcount'].sum(), '-',
                        df['Costo Salarios M'].sum().round(1),
                        df['Overhead M'].sum().round(1),
                        df['Costo Total M'].sum().round(1),
                        df['Revenue Target M'].sum()]
    return df


# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 65)
    print("  FP&A BUDGET MODEL — PLANIFICACIÓN FINANCIERA 2025")
    print("=" * 65)
    
    budget = build_annual_budget(2025)
    actuals = generate_actuals(budget, closed_months=3)
    variance = variance_analysis(budget, actuals)
    reforecast = quarterly_reforecast(budget, actuals)
    
    print("\n📋 PRESUPUESTO ANUAL 2025 — RESUMEN")
    print("-" * 65)
    annual = budget[['month_name', 'revenue_budget', 'ebitda_budget',
                      'ebitda_margin_budget', 'net_income_budget']]
    print(annual.to_string(index=False))
    print(f"\n  Revenue total presupuestado: CLP {budget['revenue_budget'].sum():,.0f}M")
    print(f"  EBITDA total presupuestado:  CLP {budget['ebitda_budget'].sum():,.0f}M")
    
    print("\n\n📊 BUDGET vs REAL — Q1 2025")
    print("-" * 65)
    bva = variance[['month_name', 'revenue_budget', 'revenue_actual',
                     'revenue_var_pct', 'revenue_alert',
                     'ebitda_var_pct', 'ebitda_alert']]
    print(bva.to_string(index=False))
    
    print("\n\n🔄 REFORECAST 2025")
    print("-" * 65)
    print(reforecast[['month_name', 'revenue_rf', 'ebitda_rf', 'type']].to_string(index=False))
    
    rf_total = reforecast['revenue_rf'].sum()
    budget_total = budget['revenue_budget'].sum()
    rf_vs_budget = (rf_total - budget_total) / budget_total * 100
    print(f"\n  Revenue Reforecast: CLP {rf_total:,.0f}M")
    print(f"  vs Budget:          {rf_vs_budget:+.1f}%")
    
    print("\n\n🏢 PRESUPUESTO POR DEPARTAMENTO")
    print("-" * 65)
    print(department_budget_summary().to_string(index=False))
    
    print("\n✅ Modelo FP&A completado.")
