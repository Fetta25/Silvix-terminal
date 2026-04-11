import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os

# --- 1. CONFIGURATION (LOGO ET ONGLET) ---
logo_path = "images/logo.png"
st.set_page_config(
    page_title="Silvix | Terminal Stratégique",
    page_icon=logo_path if os.path.exists(logo_path) else "📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Chargement du CSS
try:
    with open("style.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except:
    pass

# --- 2. MOTEUR DE DONNÉES (FORCE LE NETTOYAGE DES COLONNES) ---
@st.cache_data(ttl=3600)
def load_all_data(tickers):
    all_series = []
    for t in tickers:
        try:
            df = yf.download(t, start="2021-01-01", progress=False, auto_adjust=True)
            if not df.empty:
                # On extrait la colonne Close et on FORCE son nom à être le ticker (string simple)
                series = df['Close'].copy()
                if isinstance(series, pd.DataFrame): # Sécurité si yfinance renvoie un DF
                    series = series.iloc[:, 0]
                series.name = str(t)
                all_series.append(series)
        except: continue
    
    if not all_series: return pd.DataFrame()
    
    # Fusion des séries en un DataFrame propre
    final_df = pd.concat(all_series, axis=1).ffill().dropna()
    # Nettoyage final des noms de colonnes pour éviter les tuples
    final_df.columns = [str(c) for c in final_df.columns]
    return final_df

# --- NAVIGATION ---
if 'page' not in st.session_state: st.session_state.page = "MARKET"
if 'user_poids' not in st.session_state: st.session_state.user_poids = None

# --- 3. HEADER ---
t_col1, t_col2, t_col3 = st.columns([1, 3, 1])
with t_col1:
    if os.path.exists(logo_path): st.image(logo_path, width=220)
    else: st.markdown('<div style="font-size:28px; color:#c2a878; font-weight:700; margin-top:10px;">SILVIX</div>', unsafe_allow_html=True)

with t_col2:
    n1, n2, n3, n4 = st.columns(4)
    if n1.button("DASHBOARD MARCHÉ"): st.session_state.page = "MARKET"
    if n2.button("MON PORTEFEUILLE"): st.session_state.page = "PORTFOLIO"
    if n3.button("PROJECTIONS FUTURES"): st.session_state.page = "PROJECTION"
    if n4.button("OPTIMISATION QUANT"): st.session_state.page = "OPTIM"

with t_col3:
    if st.button("RAFRAÎCHIR", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

# --- LISTE DES ACTIFS ---
ASSETS_POOL = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META", "NFLX", "ADBE", "PYPL",
    "BTC-USD", "ETH-USD", "GC=F", "SI=F", "CL=F", "^GSPC", "^IXIC", "^FCHI", "EURUSD=X"
]

# --- PAGE 1 : MARCHÉ ---
if st.session_state.page == "MARKET":
    st.markdown('<div class="welcome-title">BIENVENUE SUR SILVIX</div>', unsafe_allow_html=True)
    st.markdown('<div class="welcome-sub">TERMINAL DE SURVEILLANCE STRATÉGIQUE DES MARCHÉS</div>', unsafe_allow_html=True)
    selected_mkt = st.multiselect("Analyse comparative", ASSETS_POOL, default=["^GSPC", "BTC-USD", "GC=F"])
    df_mkt = load_all_data(selected_mkt)
    if not df_mkt.empty:
        fig = px.line(df_mkt/df_mkt.iloc[0]*100, template="plotly_dark", color_discrete_sequence=["#c2a878", "#a3a3a3", "#7fb77e", "#ffffff"])
        fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=500, hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="analyst-box">Analyse : La performance relative permet d’évaluer la force du momentum des actifs sélectionnés par rapport à l’indice de référence (^GSPC).</div>', unsafe_allow_html=True)

# --- PAGE 2 : PORTEFEUILLE ---
elif st.session_state.page == "PORTFOLIO":
    st.subheader("Analyse de la Stratégie d'Allocation")
    c_side, c_main = st.columns([1, 2.5])
    
    with c_side:
        capital = st.number_input("Capital Initial ($)", value=10000, step=1000)
        selection = st.multiselect("Sélection d'Actifs", ASSETS_POOL, default=["AAPL", "TSLA", "BTC-USD", "^GSPC"])
        
        # Saisie des poids dans un dictionnaire
        poids_saisis = {}
        for a in selection:
            val = st.number_input(f"Allocation {a} (%)", min_value=0, max_value=100, value=100//len(selection), key=f"inp_{a}")
            poids_saisis[str(a)] = val
        
        total_p = sum(poids_saisis.values())
        if total_p != 100:
            st.error(f"Erreur d'allocation : {total_p}% (Doit faire 100%)")
            st.stop()

    # Calculs avec synchronisation blindée
    df_p = load_all_data(selection)
    if not df_p.empty:
        # On ne garde que les tickers qui ont réellement des données
        assets_actifs = df_p.columns.tolist()
        w_final = np.array([poids_saisis[a] for a in assets_actifs]) / 100
        
        # Sauvegarde pour les autres onglets
        st.session_state.user_poids = w_final
        st.session_state.user_assets = assets_actifs
        st.session_state.capital = capital

        rets = df_p.pct_change().dropna()
        p_rets = (rets * w_final).sum(axis=1)
        ann_ret, ann_vol = p_rets.mean() * 252, p_rets.std() * np.sqrt(252)
        sharpe = (ann_ret - 0.02) / ann_vol
        var_95 = np.percentile(p_rets, 5) * capital
        cum_ret = (1 + p_rets).cumprod()
        max_dd = ((cum_ret - cum_ret.cummax()) / cum_ret.cummax()).min()

        with c_main:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("RENDEMENT ANNUEL", f"{ann_ret:.2%}")
            m2.metric("VOLATILITÉ ANNUELLE", f"{ann_vol:.2%}")
            m3.metric("RATIO DE SHARPE", f"{sharpe:.2f}")
            m4.metric("VaR 95% (1J)", f"{var_95:,.0f} $")

            st.plotly_chart(px.area(cum_ret*capital, title="Analyse de la Croissance du Capital (Backtest)", template="plotly_dark").update_traces(line_color='#c2a878', fillcolor='rgba(194, 168, 120, 0.1)'), use_container_width=True)
            st.markdown(f'<div class="analyst-box">Rapport : Votre capital de {capital}$ aurait atteint {cum_ret.iloc[-1]*capital:,.0f}$ sur la période sélectionnée. La perte maximale enregistrée est de {max_dd:.2%}.</div>', unsafe_allow_html=True)
            
            cl, cr = st.columns(2)
            with cl: st.plotly_chart(px.pie(names=assets_actifs, values=w_final, hole=.6, title="Répartition", template="plotly_dark", color_discrete_sequence=px.colors.sequential.Oryel), use_container_width=True)
            with cr: st.plotly_chart(px.imshow(rets.corr(), text_auto=".2f", title="Matrice de Corrélation", template="plotly_dark", color_continuous_scale="RdBu_r"), use_container_width=True)

# --- PAGE 3 : PROJECTION ---
elif st.session_state.page == "PROJECTION":
    st.subheader("Simulation de Monte Carlo")
    if st.session_state.user_poids is None: st.warning("Veuillez configurer votre portefeuille d'abord."); st.stop()
    
    col_f1, col_f2 = st.columns(2)
    n_traj = col_f1.number_input("Nombre de trajectoires", min_value=100, max_value=10000, value=1000, step=500)
    target = col_f2.number_input("Objectif de gain ($)", value=2000)

    if st.button("EXÉCUTER LA PROJECTION"):
        df_f = load_all_data(st.session_state.user_assets)
        r_f = (df_f.pct_change().dropna() * st.session_state.user_poids).sum(axis=1)
        sims = np.zeros((252, n_traj)); sims[0] = st.session_state.capital
        for t in range(1, 252): sims[t] = sims[t-1] * (1 + np.random.normal(r_f.mean(), r_f.std(), n_traj))
        
        fig_mc = go.Figure()
        for i in range(min(n_traj, 50)): fig_mc.add_trace(go.Scatter(y=sims[:,i], mode='lines', line=dict(width=1), opacity=0.3))
        fig_mc.update_layout(template="plotly_dark", title="Projection sur 1 an", showlegend=False)
        st.plotly_chart(fig_mc, use_container_width=True)
        st.success(f"Probabilité d'atteindre l'objectif : {(sims[-1] >= st.session_state.capital + target).sum() / n_traj:.2%}")

# --- PAGE 4 : OPTIMISATION ---
elif st.session_state.page == "OPTIM":
    st.subheader("Optimisation de Markowitz")
    if st.session_state.user_poids is None: st.warning("Veuillez d'abord configurer une stratégie."); st.stop()
    
    n_opt = st.number_input("Nombre de simulations", min_value=500, max_value=15000, value=2000, step=500)
    
    if st.button("LANCER L'ANALYSE"):
        df_opt = load_all_data(st.session_state.user_assets)
        r_opt = df_opt.pct_change().dropna()
        ann_ret_opt, ann_cov_opt = r_opt.mean() * 252, r_opt.cov() * 252
        
        res = np.zeros((3, n_opt))
        weights_record = []
        for i in range(n_opt):
            w = np.random.random(len(st.session_state.user_assets)); w /= w.sum()
            weights_record.append(w)
            r = np.sum(ann_ret_opt * w)
            v = np.sqrt(np.dot(w.T, np.dot(ann_cov_opt, w)))
            res[0,i], res[1,i], res[2,i] = r, v, (r - 0.02) / v
        
        idx_max = res[2].argmax()
        best_w_final = weights_record[idx_max]
        
        fig_opt = px.scatter(x=res[1,:], y=res[0,:], color=res[2,:], template="plotly_dark", labels={'x':'Risque','y':'Rendement'})
        fig_opt.add_trace(go.Scatter(x=[res[1,idx_max]], y=[res[0,idx_max]], mode='markers', marker=dict(color='white', size=15, symbol='star')))
        st.plotly_chart(fig_opt, use_container_width=True)
        
        st.success(f"Portefeuille optimal suggéré : Rendement {res[0,idx_max]:.2%} | Risque {res[1,idx_max]:.2%}")
        st.markdown('<div class="analyst-box">Recommandation d\'Allocation : Pour optimiser le rapport rendement/risque, l’algorithme suggère la répartition suivante :</div>', unsafe_allow_html=True)
        
        cols = st.columns(len(st.session_state.user_assets))
        for i, a in enumerate(st.session_state.user_assets): 
            cols[i].metric(f"Idéal {a}", f"{best_w_final[i]:.1%}")

# --- FOOTER ---
st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
st.markdown(f'<div style="text-align:center; color:#444; font-size:11px; padding-bottom:30px;">© 2026 SILVIX TERMINAL | INSTITUTIONAL DATA SYSTEM | DESIGNED BY ALI AMAR FETTA</div>', unsafe_allow_html=True)