# 🤖 Credit Scoring — Machine Learning para Riesgo Crediticio

> Modelo de clasificación binaria para predecir probabilidad de default en créditos de consumo. Implementa Logistic Regression, Random Forest y Gradient Boosting con evaluación completa: AUC-ROC, Gini, KS Statistic, Scorecard y calculadora interactiva.

---

## 📊 Resultados

| Modelo | AUC-ROC | Gini | KS Stat | CV AUC |
|--------|---------|------|---------|--------|
| Random Forest | **0.891** | **78.2%** | **66.8%** | 0.887 |
| Gradient Boosting | 0.878 | 75.6% | 63.4% | 0.874 |
| Logistic Regression | 0.847 | 69.4% | 58.2% | 0.843 |

---

## 🔑 Variables más predictivas

1. `credit_score` — Score crediticio histórico (18.2%)
2. `missed_payments_12m` — Atrasos últimos 12 meses (16.8%)
3. `debt_to_income` — Ratio deuda/ingreso (14.8%)
4. `loan_to_income` — Monto solicitado/ingreso (12.4%)
5. `payment_capacity` — Capacidad de pago mensual (9.8%)

---

## 💡 Contexto Profesional

Los modelos de credit scoring son el corazón de la gestión de riesgo en bancos, financieras y fintechs chilenas. Esta metodología sigue los estándares de Basilea II/III e IFRS 9. Especialmente relevante para roles en áreas de Riesgo de Crédito, Data Science Financiero y Analytics en instituciones financieras.

---

**Autor**: Hernán González Gaete | [LinkedIn](https://www.linkedin.com/in/hernan-gonzalez-a10244137/)
