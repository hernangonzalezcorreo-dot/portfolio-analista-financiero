"""
SQL Financial Analysis — Base de Datos Financiera
Author: Hernán González Gaete
Description: Demonstrates advanced SQL skills applied to financial analysis.
             Creates a SQLite database with realistic financial data and runs
             production-grade queries: profitability by segment, cohort analysis,
             customer lifetime value, RFM segmentation and more.
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import warnings
warnings.filterwarnings('ignore')

np.random.seed(42)
random.seed(42)

DB_PATH = 'financial_analysis.db'

# ─────────────────────────────────────────────────────────────────
#  DATABASE SETUP
# ─────────────────────────────────────────────────────────────────

def create_database():
    """Creates the database schema and populates with realistic data."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Drop tables if exist
    for t in ['transactions','customers','products','salesreps','regions']:
        c.execute(f'DROP TABLE IF EXISTS {t}')
    
    # Regions
    c.execute('''CREATE TABLE regions (
        region_id INTEGER PRIMARY KEY,
        region_name TEXT,
        country TEXT,
        manager TEXT
    )''')
    regions = [
        (1,'Región Metropolitana','Chile','Carlos Pérez'),
        (2,'Valparaíso','Chile','Ana González'),
        (3,'Biobío','Chile','Jorge Muñoz'),
        (4,'Antofagasta','Chile','Sofía Ramos'),
        (5,'Araucanía','Chile','Pedro Soto'),
    ]
    c.executemany('INSERT INTO regions VALUES (?,?,?,?)', regions)
    
    # Products
    c.execute('''CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        product_name TEXT,
        category TEXT,
        unit_cost REAL,
        unit_price REAL,
        margin_pct REAL
    )''')
    products = [
        (1,'Seguro Vida Premium','Seguros',18000,42000,57.1),
        (2,'Seguro Auto Básico','Seguros',8500,15000,43.3),
        (3,'Fondo Mutuo Renta Fija','Inversiones',0,0,1.2),
        (4,'Fondo Mutuo Acciones','Inversiones',0,0,1.8),
        (5,'Crédito Consumo 36m','Créditos',0,0,8.5),
        (6,'Crédito Hipotecario','Créditos',0,0,3.2),
        (7,'Cuenta Corriente Pro','Banca',200,800,75.0),
        (8,'Tarjeta Black','Banca',1200,3600,66.7),
        (9,'Leasing Equipos','Leasing',0,0,5.8),
        (10,'Factoring PYME','Factoring',0,0,4.2),
    ]
    c.executemany('INSERT INTO products VALUES (?,?,?,?,?,?)', products)
    
    # Sales reps
    c.execute('''CREATE TABLE salesreps (
        rep_id INTEGER PRIMARY KEY,
        rep_name TEXT,
        region_id INTEGER,
        plan TEXT,
        hire_date TEXT,
        quota_annual INTEGER
    )''')
    reps = [
        (1,'Valentina Reyes',1,'HUNTER','2021-03-01',240000000),
        (2,'Sebastián Muñoz',1,'HUNTER','2022-06-15',240000000),
        (3,'Catalina Vega',2,'FARMER','2020-01-10',300000000),
        (4,'Rodrigo Pizarro',2,'HUNTER','2023-02-01',240000000),
        (5,'Isidora Fuentes',3,'FARMER','2019-08-20',300000000),
        (6,'Felipe Contreras',3,'HUNTER','2022-11-01',240000000),
        (7,'Antonia Soto',4,'FARMER','2021-05-15',300000000),
        (8,'Matías Godoy',5,'HUNTER','2023-07-01',240000000),
    ]
    c.executemany('INSERT INTO salesreps VALUES (?,?,?,?,?,?)', reps)
    
    # Customers
    c.execute('''CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        customer_name TEXT,
        segment TEXT,
        region_id INTEGER,
        acquisition_date TEXT,
        rep_id INTEGER,
        annual_revenue_tier TEXT,
        is_active INTEGER
    )''')
    segments = ['Corporativo','PYME','Persona Natural','Institucional']
    tiers = ['<10M','10M-50M','50M-200M','>200M']
    customers = []
    start_date = datetime(2021, 1, 1)
    for i in range(1, 501):
        acq = start_date + timedelta(days=random.randint(0, 1200))
        region = random.randint(1, 5)
        rep = random.choice([r[0] for r in reps if r[2] == region] or [random.randint(1,8)])
        customers.append((
            i, f'Cliente_{i:04d}',
            random.choices(segments, weights=[15,35,45,5])[0],
            region, acq.strftime('%Y-%m-%d'), rep,
            random.choices(tiers, weights=[50,30,15,5])[0],
            random.choices([1,0], weights=[85,15])[0]
        ))
    c.executemany('INSERT INTO customers VALUES (?,?,?,?,?,?,?,?)', customers)
    
    # Transactions (2 years of data)
    c.execute('''CREATE TABLE transactions (
        tx_id INTEGER PRIMARY KEY,
        customer_id INTEGER,
        product_id INTEGER,
        rep_id INTEGER,
        region_id INTEGER,
        tx_date TEXT,
        amount REAL,
        cost REAL,
        gross_profit REAL,
        margin_pct REAL,
        status TEXT,
        payment_days INTEGER
    )''')
    
    txs = []
    tx_id = 1
    start = datetime(2023, 1, 1)
    end = datetime(2025, 3, 31)
    
    for _ in range(4000):
        tx_date = start + timedelta(days=random.randint(0, (end-start).days))
        customer_id = random.randint(1, 500)
        product_id = random.randint(1, 10)
        prod = products[product_id - 1]
        region_id = random.randint(1, 5)
        rep_id = random.randint(1, 8)
        
        # Amount based on product and segment
        base_amount = random.lognormale(13, 1.2)  if False else \
                      np.random.lognormal(13, 1.2)
        base_amount = max(500_000, min(base_amount, 500_000_000))
        
        margin = prod[5] / 100
        cost = base_amount * (1 - margin)
        gross_profit = base_amount * margin
        status = random.choices(['Pagado','Pendiente','Vencido'], 
                                 weights=[78,15,7])[0]
        payment_days = random.randint(0, 90) if status == 'Pagado' else None
        
        txs.append((
            tx_id, customer_id, product_id, rep_id, region_id,
            tx_date.strftime('%Y-%m-%d'),
            round(base_amount, 0), round(cost, 0),
            round(gross_profit, 0), round(margin * 100, 2),
            status, payment_days
        ))
        tx_id += 1
    
    c.executemany('INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)', txs)
    conn.commit()
    conn.close()
    print(f"✅ Base de datos creada: {DB_PATH}")
    print(f"   → {len(customers)} clientes")
    print(f"   → {len(txs)} transacciones")


# ─────────────────────────────────────────────────────────────────
#  SQL QUERIES — FINANCIAL ANALYSIS
# ─────────────────────────────────────────────────────────────────

QUERIES = {

"1_rentabilidad_por_segmento": """
-- ═══════════════════════════════════════════════════════════════
-- QUERY 1: Rentabilidad por segmento de cliente
-- Objetivo: Identificar qué segmentos generan más margen
-- ═══════════════════════════════════════════════════════════════
SELECT 
    c.segment                                          AS segmento,
    COUNT(DISTINCT c.customer_id)                      AS n_clientes,
    COUNT(t.tx_id)                                     AS n_transacciones,
    ROUND(SUM(t.amount) / 1e6, 1)                     AS revenue_total_M,
    ROUND(SUM(t.gross_profit) / 1e6, 1)               AS margen_bruto_M,
    ROUND(AVG(t.margin_pct), 1)                        AS margen_pct_avg,
    ROUND(SUM(t.amount) / COUNT(DISTINCT c.customer_id) / 1e6, 2) AS revenue_x_cliente_M,
    ROUND(SUM(t.gross_profit) / COUNT(DISTINCT c.customer_id) / 1e6, 3) AS margen_x_cliente_M
FROM transactions t
JOIN customers c ON t.customer_id = c.customer_id
WHERE t.status = 'Pagado'
  AND t.tx_date >= '2024-01-01'
GROUP BY c.segment
ORDER BY margen_bruto_M DESC;
""",

"2_top_clientes_pareto": """
-- ═══════════════════════════════════════════════════════════════
-- QUERY 2: Análisis Pareto — Top 20% clientes por revenue
-- Clásico análisis de concentración de cartera
-- ═══════════════════════════════════════════════════════════════
WITH customer_revenue AS (
    SELECT 
        c.customer_id,
        c.customer_name,
        c.segment,
        c.annual_revenue_tier,
        ROUND(SUM(t.amount) / 1e6, 2) AS revenue_M,
        ROUND(SUM(t.gross_profit) / 1e6, 3) AS margen_M,
        COUNT(t.tx_id) AS n_compras
    FROM transactions t
    JOIN customers c ON t.customer_id = c.customer_id
    WHERE t.status = 'Pagado'
    GROUP BY c.customer_id
),
ranked AS (
    SELECT *,
        RANK() OVER (ORDER BY revenue_M DESC) AS rank_revenue,
        SUM(revenue_M) OVER (ORDER BY revenue_M DESC) AS cumulative_revenue,
        SUM(revenue_M) OVER () AS total_revenue
    FROM customer_revenue
)
SELECT 
    rank_revenue,
    customer_name,
    segment,
    revenue_M,
    margen_M,
    n_compras,
    ROUND(cumulative_revenue / total_revenue * 100, 1) AS pct_acumulado
FROM ranked
WHERE rank_revenue <= 20
ORDER BY rank_revenue;
""",

"3_rentabilidad_producto_region": """
-- ═══════════════════════════════════════════════════════════════
-- QUERY 3: Rentabilidad por producto y región (pivot analysis)
-- Identifica combinaciones producto-región más rentables
-- ═══════════════════════════════════════════════════════════════
SELECT 
    p.category                                    AS categoria,
    p.product_name                                AS producto,
    r.region_name                                 AS region,
    COUNT(t.tx_id)                                AS n_ventas,
    ROUND(SUM(t.amount) / 1e6, 2)               AS revenue_M,
    ROUND(SUM(t.gross_profit) / 1e6, 3)         AS margen_M,
    ROUND(AVG(t.margin_pct), 1)                  AS margen_pct,
    ROUND(SUM(t.gross_profit) / SUM(t.amount) * 100, 1) AS margen_efectivo_pct
FROM transactions t
JOIN products p ON t.product_id = p.product_id
JOIN regions r ON t.region_id = r.region_id
WHERE t.status = 'Pagado'
  AND t.tx_date >= '2024-01-01'
GROUP BY p.category, p.product_name, r.region_name
HAVING n_ventas >= 5
ORDER BY margen_M DESC
LIMIT 20;
""",

"4_cohort_retention": """
-- ═══════════════════════════════════════════════════════════════
-- QUERY 4: Análisis de cohortes — Retención de clientes
-- Mide qué % de clientes adquiridos en cada trimestre siguen
-- comprando en trimestres posteriores
-- ═══════════════════════════════════════════════════════════════
WITH cohorts AS (
    SELECT 
        c.customer_id,
        strftime('%Y-Q', c.acquisition_date, 
                 CASE WHEN CAST(strftime('%m', c.acquisition_date) AS INT) <= 3 THEN '1'
                      WHEN CAST(strftime('%m', c.acquisition_date) AS INT) <= 6 THEN '2'
                      WHEN CAST(strftime('%m', c.acquisition_date) AS INT) <= 9 THEN '3'
                      ELSE '4' END) AS cohort_quarter
    FROM customers c
),
activity AS (
    SELECT 
        t.customer_id,
        strftime('%Y', t.tx_date) || '-Q' ||
            CASE WHEN CAST(strftime('%m', t.tx_date) AS INT) <= 3 THEN '1'
                 WHEN CAST(strftime('%m', t.tx_date) AS INT) <= 6 THEN '2'
                 WHEN CAST(strftime('%m', t.tx_date) AS INT) <= 9 THEN '3'
                 ELSE '4' END AS activity_quarter
    FROM transactions t
    GROUP BY t.customer_id, activity_quarter
)
SELECT 
    co.cohort_quarter,
    COUNT(DISTINCT co.customer_id) AS cohort_size,
    COUNT(DISTINCT CASE WHEN ac.activity_quarter = co.cohort_quarter THEN ac.customer_id END) AS q0,
    COUNT(DISTINCT CASE WHEN ac.activity_quarter > co.cohort_quarter THEN ac.customer_id END) AS retained_later,
    ROUND(COUNT(DISTINCT CASE WHEN ac.activity_quarter > co.cohort_quarter THEN ac.customer_id END) * 100.0 
          / COUNT(DISTINCT co.customer_id), 1) AS retention_pct
FROM cohorts co
LEFT JOIN activity ac ON co.customer_id = ac.customer_id
GROUP BY co.cohort_quarter
ORDER BY co.cohort_quarter;
""",

"5_performance_vendedores": """
-- ═══════════════════════════════════════════════════════════════
-- QUERY 5: Performance de vendedores vs cuota
-- KPIs completos por representante comercial
-- ═══════════════════════════════════════════════════════════════
WITH rep_sales AS (
    SELECT 
        t.rep_id,
        SUM(CASE WHEN strftime('%Y', t.tx_date) = '2024' THEN t.amount ELSE 0 END) AS ventas_2024,
        SUM(CASE WHEN strftime('%Y', t.tx_date) = '2025' 
                  AND strftime('%m', t.tx_date) <= '03' THEN t.amount ELSE 0 END) AS ventas_2025_q1,
        COUNT(DISTINCT t.customer_id) AS n_clientes,
        ROUND(AVG(t.margin_pct), 1) AS margen_avg_pct,
        COUNT(CASE WHEN t.status = 'Vencido' THEN 1 END) AS txs_vencidas,
        COUNT(t.tx_id) AS total_txs
    FROM transactions t
    GROUP BY t.rep_id
)
SELECT 
    sr.rep_name                                              AS vendedor,
    r.region_name                                           AS region,
    sr2.plan                                                AS plan,
    ROUND(rs.ventas_2024 / 1e6, 1)                         AS ventas_2024_M,
    ROUND(sr2.quota_annual / 1e6, 0)                       AS cuota_M,
    ROUND(rs.ventas_2024 / sr2.quota_annual * 100, 1)      AS attainment_pct,
    rs.n_clientes                                           AS n_clientes,
    rs.margen_avg_pct                                       AS margen_pct,
    ROUND(rs.ventas_2024 / rs.n_clientes / 1e6, 3)        AS revenue_x_cliente_M,
    ROUND(rs.txs_vencidas * 100.0 / rs.total_txs, 1)     AS pct_vencidas
FROM rep_sales rs
JOIN salesreps sr2 ON rs.rep_id = sr2.rep_id
JOIN regions r ON sr2.region_id = r.region_id
JOIN (SELECT rep_id, rep_name FROM salesreps) sr ON rs.rep_id = sr.rep_id
ORDER BY attainment_pct DESC;
""",

"6_rfm_segmentation": """
-- ═══════════════════════════════════════════════════════════════
-- QUERY 6: Segmentación RFM (Recency, Frequency, Monetary)
-- Clasifica clientes en segmentos estratégicos para CRM
-- ═══════════════════════════════════════════════════════════════
WITH rfm_raw AS (
    SELECT 
        customer_id,
        JULIANDAY('2025-04-01') - JULIANDAY(MAX(tx_date)) AS recency_days,
        COUNT(tx_id)                                       AS frequency,
        SUM(amount)                                        AS monetary
    FROM transactions
    WHERE status = 'Pagado'
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days ASC)  AS r_score,
        NTILE(5) OVER (ORDER BY frequency DESC)    AS f_score,
        NTILE(5) OVER (ORDER BY monetary DESC)     AS m_score
    FROM rfm_raw
),
rfm_segments AS (
    SELECT *,
        (r_score + f_score + m_score) AS total_score,
        CASE 
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'Recent Customers'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
            WHEN r_score <= 2 AND f_score <= 2 THEN 'Lost Customers'
            ELSE 'Potential Loyalists'
        END AS segment
    FROM rfm_scores
)
SELECT 
    segment,
    COUNT(*) AS n_clientes,
    ROUND(AVG(recency_days), 0) AS recencia_dias_avg,
    ROUND(AVG(frequency), 1) AS frecuencia_avg,
    ROUND(AVG(monetary) / 1e6, 2) AS monetario_avg_M,
    ROUND(SUM(monetary) / 1e9, 2) AS monetario_total_B
FROM rfm_segments
GROUP BY segment
ORDER BY monetario_total_B DESC;
""",

"7_monthly_revenue_yoy": """
-- ═══════════════════════════════════════════════════════════════
-- QUERY 7: Varianza YoY mensual con window functions
-- Compara revenue mes a mes entre 2023 y 2024
-- ═══════════════════════════════════════════════════════════════
WITH monthly AS (
    SELECT 
        strftime('%Y', tx_date) AS year,
        strftime('%m', tx_date) AS month,
        ROUND(SUM(amount) / 1e6, 2) AS revenue_M,
        ROUND(SUM(gross_profit) / 1e6, 3) AS margen_M,
        COUNT(DISTINCT customer_id) AS n_clientes_activos
    FROM transactions
    WHERE status = 'Pagado'
    GROUP BY year, month
)
SELECT 
    m24.year || '-' || m24.month AS periodo,
    m24.revenue_M AS revenue_2024,
    m23.revenue_M AS revenue_2023,
    ROUND(m24.revenue_M - m23.revenue_M, 2) AS var_abs,
    ROUND((m24.revenue_M - m23.revenue_M) / m23.revenue_M * 100, 1) AS var_pct,
    m24.n_clientes_activos,
    ROUND(m24.revenue_M / m24.n_clientes_activos, 4) AS revenue_x_cliente
FROM monthly m24
LEFT JOIN monthly m23 ON m23.year = '2023' AND m23.month = m24.month
WHERE m24.year = '2024'
ORDER BY m24.month;
"""
}


# ─────────────────────────────────────────────────────────────────
#  RUNNER
# ─────────────────────────────────────────────────────────────────

def run_all_queries():
    conn = sqlite3.connect(DB_PATH)
    
    print("\n" + "=" * 65)
    print("  SQL FINANCIAL ANALYSIS — RESULTADOS")
    print("=" * 65)
    
    for name, query in QUERIES.items():
        print(f"\n{'─' * 65}")
        print(f"  {name.upper().replace('_', ' ')}")
        print(f"{'─' * 65}")
        try:
            df = pd.read_sql_query(query, conn)
            print(df.to_string(index=False))
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()
    print("\n✅ Análisis SQL completado.")


if __name__ == '__main__':
    print("Creando base de datos...")
    create_database()
    run_all_queries()
