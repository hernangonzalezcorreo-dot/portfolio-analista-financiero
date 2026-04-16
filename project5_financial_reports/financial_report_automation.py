"""
Financial Report Automation Engine
Author: Hernán González Gaete
Description: Automated generation of financial reports from raw CSV data.
             Calculates KPIs, YoY/MoM variances, visualizations and
             exports a formatted Excel report. Designed for Finance teams
             that need to eliminate manual monthly reporting.
"""

import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────
#  SYNTHETIC FINANCIAL DATA GENERATOR
# ─────────────────────────────────────────────────────────────────

def generate_sample_data() -> pd.DataFrame:
    """
    Generates 24 months of realistic P&L data for a mid-size Chilean company.
    Simulates seasonality, growth trends and occasional one-off items.
    """
    np.random.seed(99)
    months = pd.date_range(start='2023-01-01', periods=24, freq='MS')
    
    # Seasonality factor (higher Q4, lower Q1)
    seasonality = np.array([0.85,0.88,0.92,0.95,0.98,1.00,
                              1.02,1.05,1.08,1.12,1.18,1.25] * 2)
    
    # Growth trend: ~8% annual
    growth = np.linspace(1.0, 1.16, 24)
    
    base_revenue = 2_800  # CLP millones base
    revenues = base_revenue * seasonality * growth * (1 + np.random.normal(0, 0.02, 24))
    
    # Cost structure
    cogs_pct = 0.58 + np.random.normal(0, 0.01, 24)      # ~58% COGS
    opex_pct = 0.22 + np.random.normal(0, 0.005, 24)     # ~22% OpEx
    da_fixed = 85 + np.random.normal(0, 3, 24)           # Fixed D&A
    interest = 28 + np.random.normal(0, 2, 24)           # Interest expense
    
    cogs = revenues * np.clip(cogs_pct, 0.55, 0.62)
    gross_profit = revenues - cogs
    opex = revenues * np.clip(opex_pct, 0.20, 0.25)
    ebitda = gross_profit - opex
    ebit = ebitda - da_fixed
    ebt = ebit - interest
    tax = np.maximum(ebt * 0.27, 0)
    net_income = ebt - tax
    
    df = pd.DataFrame({
        'fecha': months,
        'revenue': revenues.round(1),
        'cogs': cogs.round(1),
        'gross_profit': gross_profit.round(1),
        'opex': opex.round(1),
        'ebitda': ebitda.round(1),
        'da': da_fixed.round(1),
        'ebit': ebit.round(1),
        'interest_expense': interest.round(1),
        'ebt': ebt.round(1),
        'tax': tax.round(1),
        'net_income': net_income.round(1),
    })
    df['year'] = df['fecha'].dt.year
    df['month'] = df['fecha'].dt.month
    df['month_name'] = df['fecha'].dt.strftime('%b-%Y')
    
    return df


# ─────────────────────────────────────────────────────────────────
#  KPI CALCULATION ENGINE
# ─────────────────────────────────────────────────────────────────

def calculate_margins(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds margin columns to the dataset.
    """
    df = df.copy()
    df['gross_margin_pct']   = (df['gross_profit'] / df['revenue'] * 100).round(2)
    df['ebitda_margin_pct']  = (df['ebitda'] / df['revenue'] * 100).round(2)
    df['ebit_margin_pct']    = (df['ebit'] / df['revenue'] * 100).round(2)
    df['net_margin_pct']     = (df['net_income'] / df['revenue'] * 100).round(2)
    return df


def mom_variance(df: pd.DataFrame, metrics: list) -> pd.DataFrame:
    """
    Month-over-Month variance analysis: absolute and percentage change.
    """
    df = df.sort_values('fecha').copy()
    for m in metrics:
        df[f'{m}_mom_abs'] = df[m].diff().round(1)
        df[f'{m}_mom_pct'] = (df[m].pct_change() * 100).round(2)
    return df


def yoy_variance(df: pd.DataFrame, metrics: list) -> pd.DataFrame:
    """
    Year-over-Year variance: compares same month across years.
    Requires at least 13 months of data.
    """
    df = df.sort_values('fecha').copy()
    for m in metrics:
        df[f'{m}_yoy_abs'] = df[m].diff(12).round(1)
        df[f'{m}_yoy_pct'] = (df[m].pct_change(12) * 100).round(2)
    return df


def annual_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregates monthly data into annual P&L summary.
    """
    agg = df.groupby('year').agg({
        'revenue':          'sum',
        'cogs':             'sum',
        'gross_profit':     'sum',
        'opex':             'sum',
        'ebitda':           'sum',
        'ebit':             'sum',
        'net_income':       'sum',
    }).round(1)
    
    agg['gross_margin_pct']  = (agg['gross_profit'] / agg['revenue'] * 100).round(2)
    agg['ebitda_margin_pct'] = (agg['ebitda'] / agg['revenue'] * 100).round(2)
    agg['net_margin_pct']    = (agg['net_income'] / agg['revenue'] * 100).round(2)
    
    # YoY growth
    for col in ['revenue','ebitda','net_income']:
        agg[f'{col}_growth_pct'] = (agg[col].pct_change() * 100).round(2)
    
    return agg


def executive_kpis(df: pd.DataFrame) -> dict:
    """
    Extracts latest-month executive KPIs for dashboard header.
    """
    latest = df.sort_values('fecha').iloc[-1]
    prev_month = df.sort_values('fecha').iloc[-2]
    prev_year_same_month = df[
        (df['year'] == latest['year'] - 1) & 
        (df['month'] == latest['month'])
    ]
    
    def safe_yoy(metric):
        if len(prev_year_same_month) > 0:
            pym = prev_year_same_month.iloc[0][metric]
            return (latest[metric] / pym - 1) * 100
        return np.nan
    
    return {
        'period': latest['month_name'],
        'revenue': latest['revenue'],
        'revenue_mom_pct': (latest['revenue'] / prev_month['revenue'] - 1) * 100,
        'revenue_yoy_pct': safe_yoy('revenue'),
        'gross_margin_pct': latest['gross_margin_pct'],
        'ebitda': latest['ebitda'],
        'ebitda_margin_pct': latest['ebitda_margin_pct'],
        'net_income': latest['net_income'],
        'net_margin_pct': latest['net_margin_pct'],
    }


# ─────────────────────────────────────────────────────────────────
#  EXCEL REPORT GENERATOR
# ─────────────────────────────────────────────────────────────────

def export_excel_report(df: pd.DataFrame, filepath: str = 'financial_report.xlsx'):
    """
    Exports a formatted multi-sheet Excel report.
    Sheet 1: Executive Summary KPIs
    Sheet 2: Monthly P&L with variances
    Sheet 3: Annual Summary
    Sheet 4: Raw Data
    """
    try:
        import openpyxl
        from openpyxl.styles import (PatternFill, Font, Alignment, Border, Side,
                                      numbers)
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("  openpyxl not installed. Run: pip install openpyxl")
        return False
    
    kpis = executive_kpis(df)
    annual = annual_summary(df)
    
    df_full = calculate_margins(df)
    df_full = mom_variance(df_full, ['revenue','ebitda','net_income'])
    df_full = yoy_variance(df_full, ['revenue','ebitda','net_income'])
    
    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        # Sheet 1: Annual summary
        annual.to_excel(writer, sheet_name='Resumen Anual')
        
        # Sheet 2: Monthly P&L
        monthly_cols = ['month_name','revenue','gross_profit','gross_margin_pct',
                         'ebitda','ebitda_margin_pct','net_income','net_margin_pct',
                         'revenue_mom_pct','revenue_yoy_pct']
        df_full[monthly_cols].to_excel(writer, sheet_name='P&L Mensual', index=False)
        
        # Sheet 3: MoM Variance
        var_cols = ['month_name','revenue','revenue_mom_abs','revenue_mom_pct',
                     'ebitda','ebitda_mom_abs','ebitda_mom_pct']
        df_full[var_cols].to_excel(writer, sheet_name='Varianza MoM', index=False)
        
        # Sheet 4: Raw data
        df.to_excel(writer, sheet_name='Datos Crudos', index=False)
    
    print(f"  ✅ Reporte exportado: {filepath}")
    return True


# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 65)
    print("  AUTOMATIZACIÓN DE REPORTES FINANCIEROS")
    print(f"  Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 65)
    
    # Generate data
    df = generate_sample_data()
    df = calculate_margins(df)
    df = mom_variance(df, ['revenue','ebitda','net_income'])
    df = yoy_variance(df, ['revenue','ebitda','net_income'])
    
    # Executive KPIs
    kpis = executive_kpis(df)
    print(f"\n📊 KPIs EJECUTIVOS — {kpis['period']}")
    print("-" * 50)
    print(f"  Ingresos          : CLP {kpis['revenue']:,.1f}M")
    print(f"  Variación MoM     : {kpis['revenue_mom_pct']:+.1f}%")
    print(f"  Variación YoY     : {kpis['revenue_yoy_pct']:+.1f}%")
    print(f"  Margen Bruto      : {kpis['gross_margin_pct']:.1f}%")
    print(f"  EBITDA            : CLP {kpis['ebitda']:,.1f}M")
    print(f"  Margen EBITDA     : {kpis['ebitda_margin_pct']:.1f}%")
    print(f"  Utilidad Neta     : CLP {kpis['net_income']:,.1f}M")
    print(f"  Margen Neto       : {kpis['net_margin_pct']:.1f}%")
    
    # Annual summary
    print(f"\n\n📅 RESUMEN ANUAL")
    print("-" * 65)
    annual = annual_summary(df)
    print(annual[['revenue','gross_margin_pct','ebitda','ebitda_margin_pct',
                   'net_income','net_margin_pct','revenue_growth_pct']].to_string())
    
    # Recent months
    print(f"\n\n📈 ÚLTIMOS 6 MESES — P&L")
    print("-" * 65)
    recent = df.tail(6)[['month_name','revenue','gross_margin_pct',
                           'ebitda_margin_pct','net_income',
                           'revenue_mom_pct','revenue_yoy_pct']]
    print(recent.to_string(index=False))
    
    # Export
    print(f"\n\n💾 EXPORTANDO REPORTE EXCEL")
    print("-" * 65)
    export_excel_report(df, 'financial_report_output.xlsx')
    
    print("\n✅ Proceso completado.")
