# 🗄️ SQL Financial Analytics — Análisis de Cartera

> Base de datos financiera SQLite con 500 clientes, 4,000 transacciones y 7 queries de producción que demuestran dominio avanzado de SQL aplicado a análisis financiero real.

---

## 📋 Queries implementadas

| # | Query | Técnicas SQL |
|---|-------|-------------|
| 1 | Rentabilidad por segmento | GROUP BY, JOIN, agregaciones |
| 2 | Análisis Pareto (top 20%) | CTE, RANK(), SUM() acumulativo |
| 3 | Rentabilidad producto × región | JOIN múltiple, HAVING |
| 4 | Cohortes de retención | CTE, CASE, DATE functions |
| 5 | Performance vendedores vs cuota | CTE, múltiples JOINs, KPIs |
| 6 | Segmentación RFM | NTILE(), Window Functions, CASE |
| 7 | Varianza YoY mensual | Self-join, cálculos de varianza |

---

## ▶️ Ejecutar

```bash
pip install pandas sqlite3
python sql_analysis.py
# Crea financial_analysis.db y ejecuta todos los queries
```

---

## 💡 Contexto Profesional

SQL es la herramienta más demandada en cualquier rol de analista financiero. Este proyecto demuestra capacidad para extraer insights de bases de datos transaccionales, construir pipelines de análisis y responder preguntas de negocio complejas directamente desde los datos.

---

**Autor**: Hernán González Gaete | [LinkedIn](https://www.linkedin.com/in/hernan-gonzalez-a10244137/)
