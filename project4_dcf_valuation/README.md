# 🏢 DCF Valuation Model — Falabella S.A.

> Modelo de Flujo de Caja Descontado completo para Falabella S.A. (FALABELLA.SN) con proyecciones a 5 años, análisis de sensibilidad WACC/g, escenarios Bull/Base/Bear y valorización del patrimonio por acción.

---

## 🔢 Estructura del modelo

### 1. WACC (Costo Ponderado de Capital)
- **Costo del equity (Ke)**: CAPM → rf + β × ERP
  - rf: Yield BTP 10 años BCCh = 5.00%
  - β: 1.15 (Falabella vs IPSA)
  - ERP: 6.00% (Damodaran — Chile)
- **Costo de deuda (Kd)**: 7.50% pre-tax × (1 - 27%)
- **Estructura de capital**: 60% equity / 40% deuda

### 2. Proyección FCF (5 años)
```
FCFF = NOPAT + D&A - ΔCapex - ΔNWC
NOPAT = EBIT × (1 - t)
```

### 3. Valor Terminal
```
TV = FCFn × (1+g) / (WACC - g)
```
Gordon Growth Model con tasa perpetua.

### 4. Precio por Acción
```
Enterprise Value = ΣPV(FCFFs) + PV(Terminal Value)
Equity Value = EV - Net Debt
Precio = Equity Value / Shares Outstanding
```

---

## 📊 Resultados por escenario

| Escenario | WACC | g terminal | EV (CLP bn) | Precio/Acción |
|-----------|------|-----------|-------------|---------------|
| Bull      | 9.6% | 3.5% | ~11,800 | ~$5,680 |
| Base      | 10.1%| 3.0% | ~9,200  | ~$4,350 |
| Bear      | 11.1%| 2.0% | ~6,800  | ~$3,120 |

*Precio mercado referencial: ~CLP 4,200 (en línea con Base case)*

---

## 💡 Contexto Profesional

La construcción de modelos DCF es la habilidad central de cualquier analista financiero que trabaje en banca de inversión, corporate finance o gestión de activos. Este modelo sigue el estándar CFA Level 2 / investment banking.

---

**Autor**: Hernán González Gaete | [LinkedIn](https://www.linkedin.com/in/hernan-gonzalez-a10244137/)
