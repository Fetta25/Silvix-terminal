import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os
from fpdf import FPDF 

# CONFIGURATION LOGO ET ONGLET 
logo_path = "images/logo.png"
st.set_page_config(
    page_title="Silvix Terminal",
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

# génération du rapport pdf 
def create_pdf(cap, rend, vol, sha, var, m_dd, weights, assets, note):
    pdf = FPDF()
    pdf.add_page()
    
    # Header Silvix
    pdf.set_fill_color(30, 30, 30)
    pdf.rect(0, 0, 210, 40, 'F')
    pdf.set_font("Arial", 'B', 24)
    pdf.set_text_color(194, 168, 120)
    pdf.text(10, 25, "SILVIX TERMINAL")
    
    pdf.set_font("Arial", '', 10)
    pdf.set_text_color(150, 150, 150)
    pdf.text(10, 32, f"RAPPORT D'ANALYSE STRATEGIQUE - {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    
    # Section 1 : Performance
    pdf.set_y(50)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "1. ANALYSE DE PERFORMANCE", 0, 1, 'L')
    pdf.set_font("Arial", '', 12)
    pdf.ln(5)
    pdf.cell(0, 10, f"Capital Initial : {cap:,.0f} $", 0, 1)
    pdf.cell(0, 10, f"Rendement Annuel : {rend:.2%}", 0, 1)
    pdf.cell(0, 10, f"Volatilite Annuelle : {vol:.2%}", 0, 1)
    pdf.cell(0, 10, f"Ratio de Sharpe : {sha:.2f}", 0, 1)
    pdf.cell(0, 10, f"Value at Risk (1j) : {var:,.0f} $", 0, 1)
    pdf.cell(0, 10, f"Pire chute historique (Max DD) : {m_dd:.2%}", 0, 1)
    
    # Section 2 : Allocation
    pdf.ln(10)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "2. ALLOCATION DES ACTIFS", 0, 1, 'L')
    pdf.set_font("Arial", '', 12)
    pdf.ln(5)
    for a, w in zip(assets, weights):
        pdf.cell(0, 8, f"- {a} : {w:.1%}", 0, 1)
    
    # Section 3 : Diagnostic
    pdf.ln(10)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "3. DIAGNOSTIC", 0, 1, 'L')
    pdf.set_font("Arial", 'I', 11)
    pdf.ln(5)
    pdf.multi_cell(0, 10, note.replace('<b>', '').replace('</b>', '').replace('<div class="analyst-box">', '').replace('</div>', ''))
    
    # Footer
    pdf.set_y(-30)
    pdf.set_font("Arial", 'I', 8)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 10, "Ce document est genere automatiquement par la plateforme Silvix. Les performances passees ne garantissent pas les resultats futurs.", 0, 0, 'C')
    
    return pdf.output(dest='S').encode('latin-1', 'replace')

# MOTEUUUUUUR DE DONNÉES
@st.cache_data(ttl=3600)
def load_all_data(tickers):
    all_series = []
    search_list = list(set(list(tickers) + ["^GSPC"]))
    for t in search_list:
        try:
            df = yf.download(t, start="2019-01-01", progress=False, auto_adjust=True)
            if not df.empty:
                series = df['Close'].copy()
                if isinstance(series, pd.DataFrame): series = series.iloc[:, 0]
                series.name = str(t)
                all_series.append(series)
        except: continue
    if not all_series: return pd.DataFrame()
    final_df = pd.concat(all_series, axis=1).ffill().dropna()
    final_df.columns = [str(c) for c in final_df.columns]
    return final_df

# LA NAVIGATION 
if 'page' not in st.session_state: st.session_state.page = "MARKET"
# pour éviter l'AttributeError
if 'user_poids' not in st.session_state: st.session_state.user_poids = None

#  HEADER 
t_col1, t_col2, t_col3 = st.columns([1, 3, 1])
with t_col1:
    if os.path.exists(logo_path): st.image(logo_path, width=220)
    else: st.markdown('<div style="font-size:28px; color:#c2a878; font-weight:700; margin-top:10px;">SILVIX</div>', unsafe_allow_html=True)

with t_col2:
    n1, n2, n3, n4 = st.columns(4)
    if n1.button("TABLEAU DE BORD DU MARCHÉ"): st.session_state.page = "MARKET"
    if n2.button("MON PORTEFEUILLE"): st.session_state.page = "PORTFOLIO"
    if n3.button("PRÉVISIONS DU MARCHÉ"): st.session_state.page = "PROJECTION"
    if n4.button("OPTIMISATION QUANTITATIVE"): st.session_state.page = "OPTIM"

with t_col3:
    if st.session_state.page == "MARKET":
        if st.button("RAFRAÎCHIR", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

ASSETS_POOL = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META", "NFLX", "ADBE", "PYPL", "BTC-USD", "ETH-USD", "GC=F", "SI=F", "CL=F", "^GSPC", "^IXIC", "^FCHI", "EURUSD=X"]

# PAGE 1 : MARCHÉ 
if st.session_state.page == "MARKET":
    st.markdown('<div class="welcome-title">BIENVENUE SUR SILVIX</div>', unsafe_allow_html=True)
    st.markdown("<div class='welcome-sub'>Platforme d'analyse financière</div>", unsafe_allow_html=True)
    selected_mkt = st.multiselect("Analyse comparative", ASSETS_POOL, default=["^GSPC", "BTC-USD", "GC=F"])
    df_mkt = load_all_data(selected_mkt)
    if not df_mkt.empty:
        cols_plot = [c for c in df_mkt.columns if c in selected_mkt]
        fig = px.line(df_mkt[cols_plot]/df_mkt[cols_plot].iloc[0]*100, template="plotly_dark", color_discrete_sequence=["#c2a878", "#a3a3a3", "#7fb77e", "#ffffff"])
        fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=500, hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="analyst-box">Analyse : La performance relative permet d’évaluer la force du momentum des actifs sélectionnés par rapport à l’indice de référence (^GSPC).</div>', unsafe_allow_html=True)

# LA PAGE 2 : PORTEFEUILLE
elif st.session_state.page == "PORTFOLIO":
    st.subheader("Stratégie d'allocation")
    c_side, c_main = st.columns([1, 3.2])
    with c_side:
        capital = st.number_input("Capital initial ($)", value=10000, step=1000)
        selection = st.multiselect(" Actifs sélectionnés", ASSETS_POOL, default=["AAPL", "^GSPC"])
        poids_saisis = {str(a): st.number_input(f"{a} (%)", 0.0, 100.0, float(100//len(selection)), 0.1, key=f"inp_{a}") for a in selection}
        if round(sum(poids_saisis.values()), 2) != 100.0:
            st.error(f"Erreur d'allocation : {sum(poids_saisis.values()):.2f}% (Doit faire 100%)")
            st.stop()

    df_p = load_all_data(selection)
    if not df_p.empty:
        assets_actifs = [a for a in df_p.columns if a in selection]
        w_final = np.array([poids_saisis[a] for a in assets_actifs]) / 100
        st.session_state.user_poids, st.session_state.user_assets, st.session_state.capital = w_final, assets_actifs, capital

        rets = df_p[assets_actifs].pct_change().dropna()
        p_rets = (rets * w_final).sum(axis=1)
        ann_ret, ann_vol = p_rets.mean() * 252, p_rets.std() * np.sqrt(252)
        sharpe = (ann_ret - 0.02) / ann_vol
        var_95 = np.percentile(p_rets, 5) * capital
        cum_ret = (1 + p_rets).cumprod()
        max_dd = ((cum_ret - cum_ret.cummax()) / cum_ret.cummax()).min()

        with c_main:
            st.markdown('<div class="small-header">Évaluation Stratégique</div>', unsafe_allow_html=True)
            ev_col1, ev_col2 = st.columns([1.2, 2])
            with ev_col1:
                if sharpe > 1.5: note, n_col = "A (EXCELLENT)", "#7FB77E"
                elif sharpe > 1: note, n_col = "B (BON)", "#c2a878"
                else: note, n_col = "C (MOYEN)", "#C26D6D"
                fig_gauge = go.Figure(go.Indicator(
                    mode = "gauge+number", value = sharpe,
                    number = {'font': {'size': 35, 'color': '#ffffff'}},
                    title = {'text': f"Score : {note}", 'font': {'size': 14, 'color': n_col}},
                    gauge = {'axis': {'range': [0, 3], 'tickfont': {'size': 10}}, 'bar': {'color': n_col}}
                ))
                fig_gauge.update_layout(height=230, margin=dict(l=35, r=35, t=50, b=20), paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_gauge, use_container_width=True)

            with ev_col2:
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Rendement annuel", f"{ann_ret:.2%}")
                m2.metric("Volatilité annuel", f"{ann_vol:.2%}")
                m3.metric("Ratio de sharpe", f"{sharpe:.2f}")
                m4.metric("VaR (95%, 1 jour)", f"{var_95:,.0f} $")
                
                vol_contrib = (rets.std() * np.sqrt(252)) * w_final
                df_risk = pd.DataFrame({'Actif': assets_actifs, 'Contribution': vol_contrib})
                fig_risk = px.bar(df_risk, x='Contribution', y='Actif', orientation='h', title="Contribution Individuelle au Risque", 
                                  template="plotly_dark", color_discrete_sequence=["#C26D6D"], text_auto='.1%')
                fig_risk.update_layout(height=200, margin=dict(l=0,r=50,t=30,b=0), paper_bgcolor='rgba(0,0,0,0)', 
                                       plot_bgcolor='rgba(0,0,0,0)', xaxis_title=None, yaxis_title=None)
                st.plotly_chart(fig_risk, use_container_width=True)

            cum_bench = (1 + df_p['^GSPC'].pct_change().dropna()).cumprod() * capital
            fig_growth = go.Figure()
            fig_growth.add_trace(go.Scatter(x=cum_ret.index, y=cum_ret*capital, name="Mon Portefeuille", line=dict(color='#c2a878', width=3)))
            fig_growth.add_trace(go.Scatter(x=cum_bench.index, y=cum_bench, name="Indice S&P 500 (Benchmark)", line=dict(color='#555', width=2, dash='dot')))
            fig_growth.update_layout(title="Comparaison de la croissance du portefeuille et du marché (USD)", template="plotly_dark", height=400, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_growth, use_container_width=True)

            report_text = f"Rapport : Un capital initial de {capital}$ aurait atteint {cum_ret.iloc[-1]*capital:,.0f}$ sur la période analysée. La perte maximale observée est de {max_dd:.2%}."
            st.markdown(f'<div class="analyst-box">{report_text}</div>', unsafe_allow_html=True)
            
            pdf_bytes = create_pdf(capital, ann_ret, ann_vol, sharpe, var_95, max_dd, w_final, assets_actifs, report_text)
            st.download_button(label="TÉLÉCHARGER LE RAPPORT PDF", data=pdf_bytes, file_name=f"Silvix_Rapport.pdf", mime="application/pdf")

            cl, cr = st.columns(2)
            with cl: st.plotly_chart(px.pie(names=assets_actifs, values=w_final, hole=.6, title="Répartition", template="plotly_dark", color_discrete_sequence=px.colors.sequential.Oryel), use_container_width=True)
            with cr: st.plotly_chart(px.imshow(rets.corr(), text_auto=".2f", title="Corrélation", template="plotly_dark", color_continuous_scale="RdBu_r"), use_container_width=True)

# PAGES 3 et 4 
elif st.session_state.page == "PROJECTION":
    st.subheader("Simulation de Monte Carlo")
    if st.session_state.user_poids is None: st.warning("Configurez votre portefeuille d'abord."); st.stop()
    col_f1, col_f2 = st.columns(2)
    n_traj = col_f1.number_input("Nombre de simulations", 100, 10000, 1000)
    target = col_f2.number_input("Objectif de rendement ($)", 2000)
    if st.button("LANCER LA SIMULATION"):
        r_f = (load_all_data(st.session_state.user_assets)[st.session_state.user_assets].pct_change().dropna() * st.session_state.user_poids).sum(axis=1)
        sims = np.zeros((252, n_traj)); sims[0] = st.session_state.capital
        for t in range(1, 252): sims[t] = sims[t-1] * (1 + np.random.normal(r_f.mean(), r_f.std(), n_traj))
        fig_mc = go.Figure()
        for i in range(min(n_traj, 50)): fig_mc.add_trace(go.Scatter(y=sims[:,i], mode='lines', line=dict(width=1), opacity=0.3))
        fig_mc.update_layout(template="plotly_dark", title="Projection sur 1 an", showlegend=False, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_mc, use_container_width=True)
        st.success(f"Probabilité d'atteindre l'objectif : {(sims[-1] >= st.session_state.capital + target).sum() / n_traj:.2%}")

elif st.session_state.page == "OPTIM":
    st.subheader("Optimisation de Markowitz")
    if st.session_state.user_poids is None: st.warning("Configurez votre portefeuille d'abord."); st.stop()
    n_opt = st.number_input("Nombre de simulations", 500, 15000, 2000)
    if st.button("LANCER L'ANALYSE"):
        r_opt = load_all_data(st.session_state.user_assets)[st.session_state.user_assets].pct_change().dropna()
        res = np.zeros((3, n_opt)); weights_record = []
        for i in range(n_opt):
            w = np.random.random(len(st.session_state.user_assets)); w /= w.sum(); weights_record.append(w)
            res[0,i] = np.sum(r_opt.mean() * 252 * w); res[1,i] = np.sqrt(np.dot(w.T, np.dot(r_opt.cov() * 252, w))); res[2,i] = (res[0,i] - 0.02) / res[1,i]
        idx_max = res[2].argmax()
        fig_opt = px.scatter(x=res[1,:], y=res[0,:], color=res[2,:], template="plotly_dark", labels={'x':'Risque','y':'Rendement'})
        fig_opt.add_trace(go.Scatter(x=[res[1,idx_max]], y=[res[0,idx_max]], mode='markers', marker=dict(color='white', size=15, symbol='star')))
        fig_opt.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_opt, use_container_width=True)
        st.success(f"Portefeuille optimal : Rendement {res[0,idx_max]:.2%} | Risque {res[1,idx_max]:.2%}")
        cols = st.columns(len(st.session_state.user_assets))
        for i, a in enumerate(st.session_state.user_assets): cols[i].metric(f"Idéal {a}", f"{weights_record[idx_max][i]:.1%}")

# LEFOOTER 
st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
st.markdown(f"<div style='text-align:center; color:#444; font-size:11px; padding-bottom:30px;'>© 2026 SILVIX TERMINAL | PLATFORME D'ANALYSE FINANCIÈRE | CONÇU PAR ALI AMAR FETTA</div>", unsafe_allow_html=True)