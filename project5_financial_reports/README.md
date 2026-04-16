# 📋 Financial Report Automation Engine

> Script que automatiza la generación mensual de reportes financieros desde datos CSV crudos. Calcula KPIs, varianzas YoY/MoM, márgenes P&L y exporta un reporte Excel multi-hoja formateado. Diseñado para eliminar el trabajo manual de reportería en equipos de finanzas.

---

## 🎯 ¿Por qué importa?

En la mayoría de las empresas chilenas medianas, el cierre mensual de gestión toma 2-4 días de trabajo manual en Excel. Este script lo automatiza completamente: ingresa los datos crudos en CSV, ejecuta el script y obtiene el reporte listo en segundos.

---

## ✅ Funcionalidades

- **P&L automatizado**: Revenue, COGS, Gross Profit, EBITDA, EBIT, Net Income
- **Márgenes**: Gross, EBITDA, EBIT y Net Margin calculados automáticamente
- **Varianza MoM**: Cambio absoluto y porcentual mes contra mes
- **Varianza YoY**: Mismo mes año anterior, comparación directa
- **Resumen anual**: Agregación y crecimiento anual
- **KPIs ejecutivos**: Tabla rápida para el CFO/Gerente Financiero
- **Export Excel**: Multi-hoja con formateo profesional

---

## 📁 Output del reporte Excel

| Hoja | Contenido |
|------|-----------|
| Resumen Anual | P&L agregado por año con márgenes y crecimientos |
| P&L Mensual | Todos los meses con márgenes |
| Varianza MoM | Cambios mes a mes absolutos y % |
| Datos Crudos | Raw data de origen |

---

## ▶️ Cómo ejecutar

```bash
pip install pandas numpy openpyxl
python financial_report_automation.py
# Output: financial_report_output.xlsx
```

---

## 💡 Contexto Profesional

Durante mi experiencia como **Ingeniero Consultor (2021–2024)**, rediseñé procesos de reportería para múltiples PYMEs, reduciendo tiempos de procesamiento administrativo en un 20%. Este script formaliza esa metodología para equipos de finanzas en cualquier empresa.

---

**Autor**: Hernán González Gaete | [LinkedIn](https://www.linkedin.com/in/hernan-gonzalez-a10244137/)
