# 📉 Portfolio Risk Analysis — VaR, Monte Carlo & Sharpe

> Análisis cuantitativo de riesgo de un portafolio de acciones del IPSA usando VaR histórico, paramétrico, simulación Monte Carlo, Expected Shortfall, Sharpe Ratio, Sortino Ratio y Maximum Drawdown.

---

## 🎯 Metodologías implementadas

| Métrica | Método | Descripción |
|---------|--------|-------------|
| VaR 1d (95%) | Histórico | Percentil 5 de retornos históricos |
| VaR 1d (95%) | Paramétrico | Normal(μ,σ) con z-score |
| VaR 10d (95%) | Monte Carlo | 50,000 trayectorias GBM |
| CVaR / ES | Histórico | Promedio de pérdidas > VaR |
| Sharpe Ratio | Anual | (μ - rf) / σ × √252, rf=TPM 5% |
| Sortino Ratio | Anual | Solo penaliza volatilidad negativa |
| Max Drawdown | Cumulativo | Caída máxima pico a valle |

---

## 💡 Contexto Profesional

Esta metodología es utilizada diariamente por mesas de riesgo de bancos, AFPs y family offices chilenos. La experiencia como **Operador de Mesa de Dinero en BancoEstado (2019–2021)** me permitió aplicar estos conceptos en tiempo real bajo condiciones de mercado reales.

---

**Autor**: Hernán González Gaete | [LinkedIn](https://www.linkedin.com/in/hernan-gonzalez-a10244137/)
