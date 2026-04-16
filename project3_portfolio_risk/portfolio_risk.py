"""
Portfolio Risk Analysis — VaR, Monte Carlo & Sharpe Ratio
Author: Hernán González Gaete
Description: Quantitative portfolio risk analysis using IPSA stocks.
             Implements Historical VaR, Parametric VaR, Monte Carlo simulation,
             Sharpe/Sortino ratios and correlation analysis.
"""

import numpy as np
import pandas as pd
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

np.random.seed(42)

# ─────────────────────────────────────────────────────────────────
#  SIMULATED PRICE DATA — IPSA STOCKS (2 years daily)
#  Based on real Chilean equities characteristics
# ─────────────────────────────────────────────────────────────────

def generate_correlated_returns(n_days: int = 504) -> pd.DataFrame:
    """
    Generates realistic correlated daily returns for IPSA stocks
    using Cholesky decomposition to preserve real-world correlations.
    """
    # Annualized parameters based on IPSA historical data
    tickers = ['FALABELLA', 'ENELCHILE', 'BCI', 'CMPC', 'COPEC', 'COLBUN', 'CENCOSUD', 'LTM']
    mu_annual = np.array([0.08, 0.12, 0.11, 0.09, 0.10, 0.13, 0.07, 0.15])
    sigma_annual = np.array([0.28, 0.32, 0.25, 0.30, 0.27, 0.35, 0.26, 0.45])
    
    # Correlation matrix (realistic IPSA cross-correlations)
    corr = np.array([
        [1.00, 0.35, 0.42, 0.38, 0.40, 0.30, 0.55, 0.28],
        [0.35, 1.00, 0.30, 0.32, 0.48, 0.60, 0.28, 0.22],
        [0.42, 0.30, 1.00, 0.35, 0.38, 0.27, 0.40, 0.25],
        [0.38, 0.32, 0.35, 1.00, 0.52, 0.35, 0.36, 0.20],
        [0.40, 0.48, 0.38, 0.52, 1.00, 0.42, 0.38, 0.18],
        [0.30, 0.60, 0.27, 0.35, 0.42, 1.00, 0.25, 0.15],
        [0.55, 0.28, 0.40, 0.36, 0.38, 0.25, 1.00, 0.30],
        [0.28, 0.22, 0.25, 0.20, 0.18, 0.15, 0.30, 1.00],
    ])
    
    # Daily parameters
    mu_daily = mu_annual / 252
    sigma_daily = sigma_annual / np.sqrt(252)
    
    # Build covariance matrix
    cov = np.outer(sigma_daily, sigma_daily) * corr
    
    # Cholesky decomposition for correlated simulation
    L = np.linalg.cholesky(cov)
    Z = np.random.randn(n_days, len(tickers))
    returns = mu_daily + Z @ L.T
    
    # Convert to price series (base 1000 CLP)
    base_prices = np.array([4200, 85, 28000, 1950, 8800, 190, 3400, 12500])
    prices = np.zeros((n_days + 1, len(tickers)))
    prices[0] = base_prices
    for t in range(1, n_days + 1):
        prices[t] = prices[t-1] * np.exp(returns[t-1])
    
    dates = pd.date_range(end='2025-03-31', periods=n_days + 1, freq='B')
    price_df = pd.DataFrame(prices, index=dates, columns=tickers)
    return_df = pd.DataFrame(returns, index=dates[1:], columns=tickers)
    
    return price_df, return_df, tickers


# ─────────────────────────────────────────────────────────────────
#  PORTFOLIO DEFINITION
# ─────────────────────────────────────────────────────────────────

PORTFOLIO = {
    'FALABELLA': {'shares': 10000, 'sector': 'Retail'},
    'ENELCHILE': {'shares': 500000, 'sector': 'Utilities'},
    'BCI':       {'shares': 2000, 'sector': 'Financiero'},
    'CMPC':      {'shares': 15000, 'sector': 'Forestal'},
    'COPEC':     {'shares': 5000, 'sector': 'Energía'},
    'COLBUN':    {'shares': 80000, 'sector': 'Utilities'},
    'CENCOSUD':  {'shares': 20000, 'sector': 'Retail'},
    'LTM':       {'shares': 3000, 'sector': 'Aerolíneas'},
}


def portfolio_weights(prices: pd.DataFrame) -> dict:
    """
    Calculates current portfolio weights based on latest prices.
    """
    last_prices = prices.iloc[-1]
    values = {ticker: PORTFOLIO[ticker]['shares'] * last_prices[ticker] 
              for ticker in PORTFOLIO}
    total = sum(values.values())
    weights = {ticker: v / total for ticker, v in values.items()}
    return weights, values, total


def portfolio_returns(returns: pd.DataFrame, weights: dict) -> pd.Series:
    """
    Computes weighted portfolio returns.
    """
    w = np.array([weights[t] for t in returns.columns])
    port_ret = returns.values @ w
    return pd.Series(port_ret, index=returns.index, name='Portfolio')


# ─────────────────────────────────────────────────────────────────
#  RISK METRICS
# ─────────────────────────────────────────────────────────────────

def historical_var(returns: pd.Series, confidence: float = 0.95, 
                    holding_period: int = 1) -> float:
    """
    Historical (non-parametric) VaR.
    Uses actual return distribution without normality assumption.
    """
    var_1d = np.percentile(returns, (1 - confidence) * 100)
    return var_1d * np.sqrt(holding_period)


def parametric_var(returns: pd.Series, confidence: float = 0.95,
                    holding_period: int = 1) -> float:
    """
    Parametric VaR assuming normal distribution.
    VaR = μ - z * σ (where z is the confidence-level z-score)
    """
    mu = returns.mean()
    sigma = returns.std()
    z = stats.norm.ppf(1 - confidence)
    var_1d = mu + z * sigma
    return var_1d * np.sqrt(holding_period)


def expected_shortfall(returns: pd.Series, confidence: float = 0.95) -> float:
    """
    Expected Shortfall (CVaR) — average loss beyond VaR threshold.
    More conservative than VaR; captures tail risk better.
    """
    threshold = np.percentile(returns, (1 - confidence) * 100)
    tail_losses = returns[returns <= threshold]
    return tail_losses.mean()


def monte_carlo_var(returns: pd.Series, n_simulations: int = 50000,
                     confidence: float = 0.95, holding_period: int = 10) -> dict:
    """
    Monte Carlo VaR simulation for a multi-day holding period.
    
    Simulates n_simulations paths of portfolio returns over
    holding_period days, then reads off the loss percentile.
    """
    mu = returns.mean()
    sigma = returns.std()
    
    # Simulate daily returns
    simulated = np.random.normal(mu, sigma, (n_simulations, holding_period))
    cumulative_returns = np.prod(1 + simulated, axis=1) - 1
    
    var_mc = np.percentile(cumulative_returns, (1 - confidence) * 100)
    cvar_mc = cumulative_returns[cumulative_returns <= var_mc].mean()
    
    return {
        'var_pct': var_mc,
        'cvar_pct': cvar_mc,
        'simulations': n_simulations,
        'holding_period_days': holding_period,
        'confidence': confidence,
        'worst_1pct_avg': np.percentile(cumulative_returns, 1),
        'best_5pct_avg': np.percentile(cumulative_returns, 95),
        'distribution': cumulative_returns  # For plotting
    }


def sharpe_ratio(returns: pd.Series, risk_free_annual: float = 0.0500) -> float:
    """
    Annualized Sharpe Ratio.
    risk_free_annual: BCCh TPM as risk-free rate proxy.
    """
    rf_daily = risk_free_annual / 252
    excess_returns = returns - rf_daily
    sharpe = (excess_returns.mean() / excess_returns.std()) * np.sqrt(252)
    return sharpe


def sortino_ratio(returns: pd.Series, risk_free_annual: float = 0.0500) -> float:
    """
    Sortino Ratio — like Sharpe but penalizes only downside volatility.
    Preferred metric when return distribution is asymmetric.
    """
    rf_daily = risk_free_annual / 252
    excess_returns = returns - rf_daily
    downside = excess_returns[excess_returns < 0]
    downside_std = np.sqrt((downside**2).mean()) * np.sqrt(252)
    sortino = (excess_returns.mean() * 252) / downside_std
    return sortino


def max_drawdown(returns: pd.Series) -> dict:
    """
    Maximum Drawdown: largest peak-to-trough decline.
    """
    wealth = (1 + returns).cumprod()
    running_max = wealth.cummax()
    drawdown = (wealth - running_max) / running_max
    max_dd = drawdown.min()
    max_dd_date = drawdown.idxmin()
    
    return {
        'max_drawdown_pct': max_dd * 100,
        'max_drawdown_date': max_dd_date.strftime('%Y-%m-%d'),
        'drawdown_series': drawdown
    }


# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 65)
    print("  ANÁLISIS DE RIESGO DE PORTAFOLIO — IPSA")
    print("  VaR · CVaR · Monte Carlo · Sharpe · Drawdown")
    print("=" * 65)
    
    # Generate data
    prices, returns, tickers = generate_correlated_returns()
    
    # Portfolio weights
    weights, values, total_value = portfolio_weights(prices)
    port_ret = portfolio_returns(returns, weights)
    
    print(f"\n💼 COMPOSICIÓN DEL PORTAFOLIO (Valor total: ${total_value:,.0f} CLP)")
    print("-" * 65)
    for ticker in tickers:
        w = weights[ticker]
        v = values[ticker]
        print(f"  {ticker:12s} | Peso: {w*100:5.1f}% | Valor: ${v:>15,.0f} | Sector: {PORTFOLIO[ticker]['sector']}")
    
    print(f"\n📊 MÉTRICAS DE RIESGO (Portafolio)")
    print("-" * 65)
    
    conf = 0.95
    
    hist_var_1d = historical_var(port_ret, conf, 1)
    param_var_1d = parametric_var(port_ret, conf, 1)
    cvar = expected_shortfall(port_ret, conf)
    mc = monte_carlo_var(port_ret, 50000, conf, 10)
    sharpe = sharpe_ratio(port_ret)
    sortino = sortino_ratio(port_ret)
    dd = max_drawdown(port_ret)
    
    print(f"  VaR Histórico 1d  95%   : {hist_var_1d*100:+.2f}%  (${hist_var_1d*total_value:,.0f} CLP)")
    print(f"  VaR Paramétrico 1d 95%  : {param_var_1d*100:+.2f}%  (${param_var_1d*total_value:,.0f} CLP)")
    print(f"  CVaR (Expected Shortfall): {cvar*100:+.2f}%  (${cvar*total_value:,.0f} CLP)")
    print(f"  VaR Monte Carlo 10d 95%  : {mc['var_pct']*100:+.2f}% ({mc['simulations']:,} simulaciones)")
    print(f"  CVaR Monte Carlo 10d     : {mc['cvar_pct']*100:+.2f}%")
    print(f"  Sharpe Ratio (anual)     : {sharpe:.4f}")
    print(f"  Sortino Ratio (anual)    : {sortino:.4f}")
    print(f"  Max Drawdown             : {dd['max_drawdown_pct']:.2f}%  (ocurrió: {dd['max_drawdown_date']})")
    
    print(f"\n📈 CORRELACIONES ENTRE ACTIVOS")
    print("-" * 65)
    corr_matrix = returns.corr()
    print(corr_matrix.round(3).to_string())
    
    print("\n✅ Análisis completado. Ver dashboard.html para visualización completa.")
