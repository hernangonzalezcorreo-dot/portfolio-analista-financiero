# 📊 Fixed Income Analytics — Mercado Soberano Chileno

> Análisis cuantitativo de renta fija con valorización de bonos, cálculo de duración, convexidad, curva de rendimiento y stress testing. Enfocado en instrumentos del Banco Central de Chile y el Tesoro (BTP, BCU, BTU).

---

## 🎯 ¿Qué hace este proyecto?

Este proyecto implementa desde cero el motor de pricing de bonos de renta fija utilizado en mesas de dinero. Incluye:

- **Valorización de bonos**: precio limpio/sucio a partir de YTM
- **Medidas de riesgo**: Duration Modificada, Convexidad, DV01
- **Curva soberana**: construcción e interpolación de la curva CLP y UF
- **Stress testing**: impacto en precio ante shocks de +100, +200 y −100 pbs
- **Dashboard interactivo**: visualización en HTML sin dependencias externas
- **Calculadora de bonos**: herramienta para valorizar cualquier bono on-the-fly

---

## 📁 Estructura

```
project1_bond_analysis/
├── bond_analysis.py      # Motor de cálculo (Python puro + NumPy/SciPy)
├── dashboard.html        # Dashboard interactivo (HTML/JS standalone)
└── README.md
```

---

## 🛠️ Stack Técnico

| Herramienta | Uso |
|-------------|-----|
| Python 3.11 | Engine de cálculo numérico |
| NumPy | Vectorización de cálculos |
| SciPy (Brent) | Solución numérica de YTM |
| Pandas | Análisis tabular y exportación |
| Chart.js | Visualización en dashboard |

---

## 🔑 Conceptos Financieros Implementados

### 1. Precio de un Bono

```
P = Σ [C / (1+y/m)^t] + FV / (1+y/m)^n
```

Donde `C` es el flujo del cupón, `y` el YTM, `m` la frecuencia de pagos, `n` el número total de períodos.

### 2. Duration Modificada

```
D_mod = D_mac / (1 + y/m)
```

Interpretación: ante una suba de tasas de 1%, el precio del bono cae aproximadamente `D_mod %`.

### 3. Convexidad

Corrección de segundo orden al efecto de la duración. Bonos con mayor convexidad son más deseables: pierden menos cuando suben las tasas y ganan más cuando bajan.

### 4. DV01 (Dollar Value of 1 Basis Point)

```
DV01 = D_mod × Precio × 0.0001
```

Medida estándar de riesgo en mesas de dinero: cuántos pesos pierde (o gana) una posición por cada punto base de movimiento en la tasa.

---

## 📈 Instrumentos Analizados

| Código | Tipo | Moneda | Plazo | Rating |
|--------|------|--------|-------|--------|
| BTP-0327 | Tesoro nominal | CLP | 2 años | A |
| BTP-0330 | Tesoro nominal | CLP | 5 años | A |
| BTP-0335 | Tesoro nominal | CLP | 10 años | A |
| BCU-0330 | Banco Central real | UF | 5 años | AAA |
| BCU-0340 | Banco Central real | UF | 15 años | AAA |
| BTU-0335 | Tesoro real | UF | 10 años | A+ |

---

## ▶️ Cómo ejecutar

```bash
# Instalar dependencias
pip install numpy pandas scipy

# Ejecutar análisis completo
python bond_analysis.py

# Ver dashboard
# Abrir dashboard.html en cualquier navegador (sin servidor necesario)
```

---

## 💡 Contexto Profesional

Este análisis replica la metodología utilizada en mesas de renta fija de bancos y corredoras de bolsa chilenas. Durante mi experiencia como **Operador de Mesa de Dinero en BancoEstado Corredores de Bolsa (2019–2021)**, apliqué diariamente estos conceptos en la gestión de carteras para clientes corporativos e institucionales.

El código está diseñado para ser extensible hacia:
- Integración con APIs de la CMF o Bolsa de Comercio de Santiago
- Backtesting de estrategias de renta fija
- Análisis de portafolios de AFPs o compañías de seguros

---

**Autor**: Hernán González Gaete | Ingeniero Civil Industrial | [LinkedIn](https://www.linkedin.com/in/hernan-gonzalez-a10244137/)
