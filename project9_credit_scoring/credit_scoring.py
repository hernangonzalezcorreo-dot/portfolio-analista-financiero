"""
Credit Scoring Model — Machine Learning para Riesgo Crediticio
Author: Hernán González Gaete
Description: Binary classification model to predict credit default risk.
             Uses Logistic Regression and Random Forest with full evaluation:
             ROC-AUC, Gini coefficient, KS statistic, confusion matrix,
             feature importance and scorecard generation.
"""

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (roc_auc_score, roc_curve, confusion_matrix,
                              classification_report, precision_recall_curve)
from sklearn.calibration import calibration_curve
import warnings
warnings.filterwarnings('ignore')

np.random.seed(2025)

# ─────────────────────────────────────────────────────────────────
#  SYNTHETIC CREDIT DATA GENERATOR
# ─────────────────────────────────────────────────────────────────

def generate_credit_dataset(n_samples: int = 5000) -> pd.DataFrame:
    """
    Generates realistic credit applicant dataset with known default patterns.
    Features are calibrated to mimic real Chilean consumer credit behavior.
    """
    # Core demographics
    age = np.random.randint(22, 72, n_samples)
    income_monthly = np.random.lognormal(13.2, 0.6, n_samples).clip(200_000, 8_000_000)
    employment_years = np.random.exponential(4, n_samples).clip(0, 35)
    
    # Credit history
    credit_score = np.random.normal(620, 80, n_samples).clip(300, 850).astype(int)
    existing_debt = np.random.lognormal(13.5, 0.8, n_samples).clip(0, 50_000_000)
    debt_to_income = existing_debt / (income_monthly * 12)
    n_credit_lines = np.random.randint(0, 8, n_samples)
    missed_payments_12m = np.random.poisson(0.4, n_samples).clip(0, 6)
    
    # Loan characteristics
    loan_amount = np.random.lognormal(14.5, 0.7, n_samples).clip(500_000, 30_000_000)
    loan_to_income = loan_amount / (income_monthly * 12)
    loan_term_months = np.random.choice([12, 24, 36, 48, 60], n_samples,
                                         p=[0.1, 0.2, 0.35, 0.25, 0.1])
    
    # Employment type
    employment_type = np.random.choice(
        ['Dependiente', 'Independiente', 'Jubilado', 'Desempleado'],
        n_samples, p=[0.58, 0.28, 0.10, 0.04]
    )
    
    # Build feature matrix
    df = pd.DataFrame({
        'age': age,
        'income_monthly': income_monthly.astype(int),
        'employment_years': employment_years.round(1),
        'employment_type': employment_type,
        'credit_score': credit_score,
        'existing_debt': existing_debt.astype(int),
        'debt_to_income': debt_to_income.round(4),
        'n_credit_lines': n_credit_lines,
        'missed_payments_12m': missed_payments_12m,
        'loan_amount': loan_amount.astype(int),
        'loan_to_income': loan_to_income.round(4),
        'loan_term_months': loan_term_months,
    })
    
    # Generate default probability (logistic function of key risk factors)
    log_odds = (
        -3.5
        + (300 - df['credit_score']) * 0.015
        + df['debt_to_income'] * 2.8
        + df['missed_payments_12m'] * 0.9
        + df['loan_to_income'] * 1.4
        - df['employment_years'] * 0.08
        - (df['income_monthly'] / 1_000_000) * 0.4
        + (df['employment_type'] == 'Desempleado').astype(int) * 2.2
        + (df['employment_type'] == 'Independiente').astype(int) * 0.5
        + np.random.normal(0, 0.5, n_samples)
    )
    default_prob = 1 / (1 + np.exp(-log_odds))
    df['default'] = (np.random.uniform(0, 1, n_samples) < default_prob).astype(int)
    df['default_prob_true'] = default_prob.round(4)
    
    return df


# ─────────────────────────────────────────────────────────────────
#  FEATURE ENGINEERING
# ─────────────────────────────────────────────────────────────────

def prepare_features(df: pd.DataFrame) -> tuple:
    """
    Encodes categoricals, creates derived features and splits dataset.
    """
    df = df.copy()
    
    # Encode employment type
    emp_dummies = pd.get_dummies(df['employment_type'], prefix='emp', drop_first=True)
    df = pd.concat([df.drop('employment_type', axis=1), emp_dummies], axis=1)
    
    # Derived features
    df['payment_capacity'] = df['income_monthly'] / (df['loan_amount'] / df['loan_term_months'])
    df['credit_utilization'] = df['existing_debt'] / (df['income_monthly'] * 36)
    df['age_income_ratio'] = df['age'] / (df['income_monthly'] / 1_000_000)
    df['risk_score'] = (df['missed_payments_12m'] * 3 + 
                         df['debt_to_income'] * 10 - 
                         df['employment_years'] * 0.5)
    
    feature_cols = [c for c in df.columns if c not in ['default', 'default_prob_true']]
    X = df[feature_cols]
    y = df['default']
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    return X_train, X_test, y_train, y_test, X_train_scaled, X_test_scaled, scaler, feature_cols


# ─────────────────────────────────────────────────────────────────
#  MODEL TRAINING & EVALUATION
# ─────────────────────────────────────────────────────────────────

def gini_coefficient(y_true, y_pred_prob) -> float:
    """Gini = 2 * AUC - 1. Standard metric in credit risk."""
    auc = roc_auc_score(y_true, y_pred_prob)
    return (2 * auc - 1) * 100


def ks_statistic(y_true, y_pred_prob) -> float:
    """
    Kolmogorov-Smirnov statistic: max separation between
    cumulative distributions of defaulters and non-defaulters.
    """
    fpr, tpr, _ = roc_curve(y_true, y_pred_prob)
    return (tpr - fpr).max() * 100


def train_and_evaluate(X_train_scaled, X_test_scaled, y_train, y_test,
                        feature_cols, X_test) -> dict:
    """
    Trains Logistic Regression and Random Forest, evaluates both.
    """
    results = {}
    
    models = {
        'Logistic Regression': LogisticRegression(C=0.5, max_iter=500, random_state=42),
        'Random Forest':       RandomForestClassifier(n_estimators=200, max_depth=8,
                                                       min_samples_leaf=20, random_state=42),
        'Gradient Boosting':   GradientBoostingClassifier(n_estimators=150, max_depth=4,
                                                            learning_rate=0.05, random_state=42),
    }
    
    for name, model in models.items():
        if name == 'Logistic Regression':
            model.fit(X_train_scaled, y_train)
            y_prob = model.predict_proba(X_test_scaled)[:, 1]
            y_pred = model.predict(X_test_scaled)
        else:
            model.fit(X_train_scaled, y_train)
            y_prob = model.predict_proba(X_test_scaled)[:, 1]
            y_pred = model.predict(X_test_scaled)
        
        auc = roc_auc_score(y_test, y_prob)
        gini = gini_coefficient(y_test, y_prob)
        ks = ks_statistic(y_test, y_prob)
        fpr, tpr, thresholds = roc_curve(y_test, y_prob)
        cm = confusion_matrix(y_test, y_pred)
        
        # Cross-validation
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        cv_scores = cross_val_score(model, X_train_scaled, y_train,
                                     cv=cv, scoring='roc_auc')
        
        # Feature importance
        if hasattr(model, 'feature_importances_'):
            importance = pd.Series(model.feature_importances_, index=feature_cols)
        elif hasattr(model, 'coef_'):
            importance = pd.Series(np.abs(model.coef_[0]), index=feature_cols)
        else:
            importance = None
        
        results[name] = {
            'model': model,
            'auc': auc,
            'gini': gini,
            'ks': ks,
            'fpr': fpr,
            'tpr': tpr,
            'confusion_matrix': cm,
            'cv_auc_mean': cv_scores.mean(),
            'cv_auc_std': cv_scores.std(),
            'y_prob': y_prob,
            'feature_importance': importance.sort_values(ascending=False).head(10) if importance is not None else None,
            'report': classification_report(y_test, y_pred, output_dict=True),
        }
    
    return results


def generate_scorecard(model, scaler, feature_cols, base_score=600,
                        pdo=20, base_odds=50) -> pd.DataFrame:
    """
    Converts Logistic Regression coefficients to a points-based scorecard.
    Standard methodology in consumer credit (Basel, IFRS 9).
    
    Score = Base + Points for each characteristic
    PDO (Points to Double Odds): points change that doubles default odds.
    """
    factor = pdo / np.log(2)
    offset = base_score - factor * np.log(base_odds)
    
    if hasattr(model, 'coef_'):
        coefs = model.coef_[0]
        intercept = model.intercept_[0]
        
        rows = []
        for feat, coef in zip(feature_cols, coefs):
            points = -coef * factor
            rows.append({'Feature': feat, 'Coefficient': round(coef, 4),
                         'Points_per_unit': round(points, 2)})
        
        scorecard = pd.DataFrame(rows).sort_values('Points_per_unit', ascending=False)
        scorecard['Interpretation'] = scorecard['Points_per_unit'].apply(
            lambda x: '↑ REDUCE riesgo' if x > 0 else '↓ AUMENTA riesgo'
        )
        return scorecard
    return pd.DataFrame()


# ─────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 65)
    print("  CREDIT SCORING MODEL — ML PARA RIESGO CREDITICIO")
    print("=" * 65)
    
    print("\n📊 Generando dataset...")
    df = generate_credit_dataset(5000)
    print(f"  Dataset: {len(df)} aplicantes | {df['default'].mean()*100:.1f}% tasa de default")
    
    print("\n🔧 Preparando features...")
    X_train, X_test, y_train, y_test, \
    X_train_sc, X_test_sc, scaler, feat_cols = prepare_features(df)
    print(f"  Train: {len(X_train)} | Test: {len(X_test)}")
    
    print("\n🤖 Entrenando modelos...")
    results = train_and_evaluate(X_train_sc, X_test_sc, y_train, y_test,
                                  feat_cols, X_test)
    
    print("\n\n📈 MÉTRICAS DE EVALUACIÓN")
    print("-" * 65)
    print(f"  {'Modelo':25s} {'AUC':>8s} {'Gini':>8s} {'KS':>8s} {'CV AUC':>10s}")
    print("-" * 65)
    for name, r in results.items():
        print(f"  {name:25s} {r['auc']:>8.4f} {r['gini']:>7.1f}% {r['ks']:>7.1f}% {r['cv_auc_mean']:>9.4f} ±{r['cv_auc_std']:.4f}")
    
    print("\n\n🌲 FEATURE IMPORTANCE — RANDOM FOREST")
    print("-" * 65)
    rf_importance = results['Random Forest']['feature_importance']
    if rf_importance is not None:
        for feat, imp in rf_importance.items():
            bar = '█' * int(imp * 100)
            print(f"  {feat:30s}: {bar} {imp:.4f}")
    
    print("\n\n📋 CONFUSION MATRIX — RANDOM FOREST")
    print("-" * 65)
    cm = results['Random Forest']['confusion_matrix']
    print(f"  True Neg (Correcto pagar):     {cm[0,0]:>5d}")
    print(f"  False Pos (Falsa alarma):       {cm[0,1]:>5d}")
    print(f"  False Neg (Default no detectado):{cm[1,0]:>5d}")
    print(f"  True Pos (Default detectado):   {cm[1,1]:>5d}")
    
    precision = cm[1,1] / (cm[1,1] + cm[0,1])
    recall = cm[1,1] / (cm[1,1] + cm[1,0])
    print(f"\n  Precisión: {precision:.1%} | Recall: {recall:.1%}")
    
    print("\n\n🃏 SCORECARD (Logistic Regression)")
    print("-" * 65)
    lr = results['Logistic Regression']['model']
    sc = generate_scorecard(lr, scaler, feat_cols)
    print(sc.to_string(index=False))
    
    print("\n✅ Modelo completado.")
