"""
Sales Commission Engine & Operations KPIs
Author: Hernán González Gaete
Description: Automated commission calculation with tiered structures,
             adjustments, KPI reporting and variance analysis.
             Replicates real-world Sales Operations workflows.
"""

import pandas as pd
import numpy as np
from datetime import datetime, date
import json
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────
#  COMMISSION PLAN STRUCTURES
# ─────────────────────────────────────────────────────────────────

COMMISSION_PLANS = {
    "PLAN_HUNTER": {
        "description": "Ejecutivo Comercial — Nuevos Clientes",
        "base_rate": 0.03,          # 3% base sobre ventas brutas
        "tiers": [
            {"from": 0,       "to": 5_000_000,  "rate": 0.020},   # 0-5M CLP → 2%
            {"from": 5_000_000, "to": 15_000_000, "rate": 0.030},  # 5-15M   → 3%
            {"from": 15_000_000,"to": 30_000_000, "rate": 0.040},  # 15-30M  → 4%
            {"from": 30_000_000,"to": float('inf'),"rate": 0.055}, # >30M    → 5.5%
        ],
        "accelerators": {
            "above_quota_100pct": 1.25,    # 25% bonus si supera 100% cuota
            "above_quota_120pct": 1.50,    # 50% bonus si supera 120% cuota
        },
        "kickers": {
            "new_product_sale": 50_000,    # Bono fijo por venta producto nuevo
            "contract_12m":     30_000,    # Bono por contrato anual firmado
        },
        "claw_back_days": 90,              # Días de garantía antes de cierre definitivo
        "quota_monthly_clp": 20_000_000,
    },
    "PLAN_FARMER": {
        "description": "Account Manager — Retención y Expansión",
        "base_rate": 0.025,
        "tiers": [
            {"from": 0,        "to": 10_000_000, "rate": 0.018},
            {"from": 10_000_000,"to": 25_000_000, "rate": 0.028},
            {"from": 25_000_000,"to": float('inf'),"rate": 0.038},
        ],
        "accelerators": {
            "above_quota_100pct": 1.20,
            "above_quota_120pct": 1.40,
        },
        "kickers": {
            "upsell_deal": 40_000,
            "renewal_early": 25_000,
        },
        "claw_back_days": 60,
        "quota_monthly_clp": 25_000_000,
    },
    "PLAN_MANAGER": {
        "description": "Gerente Comercial — Override sobre equipo",
        "override_rate": 0.005,     # 0.5% sobre ventas de su equipo
        "team_bonus_threshold": 0.85,  # Equipo logra >85% cuota colectiva
        "team_bonus_amount": 500_000,
        "quota_monthly_clp": 0,     # No tiene cuota individual
    }
}


# ─────────────────────────────────────────────────────────────────
#  COMMISSION CALCULATOR
# ─────────────────────────────────────────────────────────────────

def calc_tiered_commission(sales_amount: float, plan_id: str) -> dict:
    """
    Calculates commission using tiered structure.
    Each tier applies only to the sales amount within that band.
    
    Example with PLAN_HUNTER, sales = 20M:
      - First 5M  → 2%  = 100,000
      - Next 10M  → 3%  = 300,000
      - Last 5M   → 4%  = 200,000
      - Total base = 600,000
    """
    plan = COMMISSION_PLANS[plan_id]
    if "tiers" not in plan:
        return {"error": f"Plan {plan_id} does not use tiered structure"}
    
    tiers = plan["tiers"]
    total_commission = 0
    breakdown = []
    remaining = sales_amount
    
    for tier in tiers:
        if remaining <= 0:
            break
        band_size = tier["to"] - tier["from"]
        amount_in_band = min(remaining, band_size)
        commission_in_band = amount_in_band * tier["rate"]
        
        breakdown.append({
            "band": f"{tier['from']:,.0f} – {tier['to']:,.0f}" if tier["to"] != float('inf') else f"{tier['from']:,.0f}+",
            "rate_pct": tier["rate"] * 100,
            "amount_in_band": amount_in_band,
            "commission": commission_in_band
        })
        
        total_commission += commission_in_band
        remaining -= amount_in_band
    
    return {
        "plan_id": plan_id,
        "sales_amount": sales_amount,
        "base_commission": total_commission,
        "effective_rate_pct": (total_commission / sales_amount * 100) if sales_amount > 0 else 0,
        "tier_breakdown": breakdown
    }


def apply_accelerators(base_commission: float, sales_amount: float, 
                        quota: float, plan_id: str) -> dict:
    """
    Applies quota attainment accelerators to base commission.
    """
    plan = COMMISSION_PLANS[plan_id]
    quota_attainment = sales_amount / quota if quota > 0 else 0
    accelerator = 1.0
    accelerator_label = "No accelerator"
    
    if quota_attainment >= 1.20 and "above_quota_120pct" in plan.get("accelerators", {}):
        accelerator = plan["accelerators"]["above_quota_120pct"]
        accelerator_label = f"≥120% quota ({quota_attainment:.0%} logrado)"
    elif quota_attainment >= 1.00 and "above_quota_100pct" in plan.get("accelerators", {}):
        accelerator = plan["accelerators"]["above_quota_100pct"]
        accelerator_label = f"≥100% quota ({quota_attainment:.0%} logrado)"
    
    final_commission = base_commission * accelerator
    
    return {
        "quota_attainment_pct": quota_attainment * 100,
        "accelerator_applied": accelerator,
        "accelerator_label": accelerator_label,
        "commission_before_accel": base_commission,
        "commission_after_accel": final_commission,
        "accelerator_bonus": final_commission - base_commission
    }


def calculate_full_commission(rep_id: str, rep_name: str, plan_id: str,
                               sales_amount: float, kickers: list = None,
                               month: str = None) -> dict:
    """
    Full commission calculation for a sales rep including:
    - Tiered base commission
    - Quota accelerators
    - Kicker bonuses
    - Total payout
    """
    plan = COMMISSION_PLANS[plan_id]
    quota = plan.get("quota_monthly_clp", 0)
    
    # Base commission (tiered)
    tier_result = calc_tiered_commission(sales_amount, plan_id)
    base_commission = tier_result["base_commission"]
    
    # Accelerators
    accel_result = apply_accelerators(base_commission, sales_amount, quota, plan_id)
    commission_with_accel = accel_result["commission_after_accel"]
    
    # Kickers
    kicker_total = 0
    kicker_detail = []
    if kickers:
        for kicker_type in kickers:
            if kicker_type in plan.get("kickers", {}):
                amount = plan["kickers"][kicker_type]
                kicker_total += amount
                kicker_detail.append({"type": kicker_type, "amount": amount})
    
    total_payout = commission_with_accel + kicker_total
    
    return {
        "rep_id": rep_id,
        "rep_name": rep_name,
        "plan_id": plan_id,
        "plan_description": plan["description"],
        "month": month or datetime.now().strftime("%Y-%m"),
        "sales_amount": sales_amount,
        "quota": quota,
        "quota_attainment_pct": accel_result["quota_attainment_pct"],
        "base_commission": round(base_commission, 0),
        "accelerator_bonus": round(accel_result["accelerator_bonus"], 0),
        "kicker_total": round(kicker_total, 0),
        "kicker_detail": kicker_detail,
        "total_payout": round(total_payout, 0),
        "effective_rate_pct": round(total_payout / sales_amount * 100, 3) if sales_amount > 0 else 0,
        "tier_breakdown": tier_result["tier_breakdown"],
    }


# ─────────────────────────────────────────────────────────────────
#  SAMPLE SALES DATA & BATCH PROCESSING
# ─────────────────────────────────────────────────────────────────

SAMPLE_REPS = [
    {"id":"R001","name":"Valentina Reyes",  "plan":"PLAN_HUNTER","sales":32_500_000,"kickers":["new_product_sale","contract_12m"]},
    {"id":"R002","name":"Sebastián Muñoz",  "plan":"PLAN_HUNTER","sales":18_200_000,"kickers":["contract_12m"]},
    {"id":"R003","name":"Catalina Vega",    "plan":"PLAN_HUNTER","sales":9_800_000, "kickers":[]},
    {"id":"R004","name":"Rodrigo Pizarro",  "plan":"PLAN_HUNTER","sales":4_200_000, "kickers":[]},
    {"id":"R005","name":"Isidora Fuentes",  "plan":"PLAN_FARMER", "sales":28_600_000,"kickers":["upsell_deal","renewal_early"]},
    {"id":"R006","name":"Felipe Contreras", "plan":"PLAN_FARMER", "sales":22_100_000,"kickers":["renewal_early"]},
    {"id":"R007","name":"Antonia Soto",     "plan":"PLAN_FARMER", "sales":12_400_000,"kickers":[]},
    {"id":"R008","name":"Matías Godoy",     "plan":"PLAN_FARMER", "sales":7_300_000, "kickers":[]},
]


def run_monthly_payroll(month: str = "2025-03") -> pd.DataFrame:
    """
    Processes full commission payroll for a given month.
    Returns a DataFrame with all payouts and KPIs.
    """
    results = []
    for rep in SAMPLE_REPS:
        result = calculate_full_commission(
            rep_id=rep["id"],
            rep_name=rep["name"],
            plan_id=rep["plan"],
            sales_amount=rep["sales"],
            kickers=rep["kickers"],
            month=month
        )
        results.append(result)
    
    df = pd.DataFrame(results)
    return df


def sales_ops_kpis(df: pd.DataFrame) -> dict:
    """
    Computes Sales Operations KPIs from payroll DataFrame.
    """
    total_sales = df["sales_amount"].sum()
    total_payout = df["total_payout"].sum()
    avg_attainment = df["quota_attainment_pct"].mean()
    reps_above_quota = (df["quota_attainment_pct"] >= 100).sum()
    
    return {
        "total_sales_clp":        total_sales,
        "total_commission_payout": total_payout,
        "commission_to_sales_pct": total_payout / total_sales * 100,
        "avg_quota_attainment_pct": avg_attainment,
        "reps_above_100pct_quota":  int(reps_above_quota),
        "total_reps":               len(df),
        "top_performer":            df.loc[df["total_payout"].idxmax(), "rep_name"],
        "top_performer_payout":     df["total_payout"].max(),
        "payout_per_rep_avg":       df["total_payout"].mean(),
    }


def variance_analysis(current: pd.DataFrame, prior: pd.DataFrame) -> pd.DataFrame:
    """
    Month-over-month variance analysis on commissions and sales.
    """
    merged = current[["rep_id","rep_name","sales_amount","total_payout"]].merge(
        prior[["rep_id","sales_amount","total_payout"]],
        on="rep_id", suffixes=("_current","_prior")
    )
    merged["sales_var_abs"]   = merged["sales_amount_current"]  - merged["sales_amount_prior"]
    merged["sales_var_pct"]   = merged["sales_var_abs"] / merged["sales_amount_prior"] * 100
    merged["payout_var_abs"]  = merged["total_payout_current"]  - merged["total_payout_prior"]
    merged["payout_var_pct"]  = merged["payout_var_abs"] / merged["total_payout_prior"] * 100
    return merged


# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("  MOTOR DE COMISIONES — SALES OPERATIONS")
    print(f"  Período: Marzo 2025")
    print("=" * 65)
    
    # Current month payroll
    df_march = run_monthly_payroll("2025-03")
    
    print("\n📋 LIQUIDACIÓN DE COMISIONES — MARZO 2025")
    print("-" * 65)
    display = df_march[["rep_name","plan_id","sales_amount","quota_attainment_pct",
                          "base_commission","accelerator_bonus","kicker_total","total_payout"]]
    print(display.to_string(index=False))
    
    # KPIs
    kpis = sales_ops_kpis(df_march)
    print("\n\n📊 KPIs DE OPERACIONES COMERCIALES")
    print("-" * 65)
    for k, v in kpis.items():
        if isinstance(v, float):
            print(f"  {k:40s}: {v:,.2f}")
        else:
            print(f"  {k:40s}: {v}")
    
    # Simulate prior month for variance
    prior_reps = [dict(r, sales=int(r["sales"] * np.random.uniform(0.75, 1.10))) 
                   for r in SAMPLE_REPS]
    SAMPLE_REPS_BACKUP = SAMPLE_REPS.copy()
    
    # Simple prior month with slightly different numbers
    prior_results = []
    for rep in SAMPLE_REPS:
        prior_sales = int(rep["sales"] * np.random.uniform(0.80, 1.15))
        r = calculate_full_commission(rep["id"], rep["name"], rep["plan"],
                                       prior_sales, rep["kickers"], "2025-02")
        prior_results.append(r)
    df_feb = pd.DataFrame(prior_results)
    
    print("\n\n📈 ANÁLISIS DE VARIANZA — FEB vs MAR 2025")
    print("-" * 65)
    var = variance_analysis(df_march, df_feb)
    var_display = var[["rep_name","sales_amount_current","sales_var_pct",
                         "total_payout_current","payout_var_pct"]]
    print(var_display.to_string(index=False))
    
    print("\n✅ Liquidación completada.")
