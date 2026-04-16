# 📡 Real-Time Market Dashboard — Chile

> Dashboard de mercado en tiempo real que conecta a Yahoo Finance API y mindicador.cl para mostrar precios IPSA, USD/CLP, UF, tasas BCCh y curva soberana. Actualización automática cada 60 segundos.

---

## 🔌 Fuentes de datos reales

| Fuente | Datos | Acceso |
|--------|-------|--------|
| Yahoo Finance (yfinance) | Precios IPSA, USD/CLP | Gratuito, sin API key |
| mindicador.cl | UF, UTM, IPC, USD, EUR | Gratuito, sin API key |
| BCCh (SI3) | Curva soberana, TPM | Público |

---

## ▶️ Cómo ejecutar

```bash
pip install yfinance pandas requests
python market_data.py
# Genera market_snapshot.json con datos reales
# Abrir dashboard.html en browser para visualización
```

---

## 💡 Contexto Profesional

La capacidad de conectar modelos financieros a datos reales en tiempo real distingue a un analista senior de uno junior. Esta habilidad es directamente aplicable en mesas de trading, áreas de riesgo, FP&A y cualquier rol que requiera monitoreo continuo de variables de mercado.

---

**Autor**: Hernán González Gaete | [LinkedIn](https://www.linkedin.com/in/hernan-gonzalez-a10244137/)
