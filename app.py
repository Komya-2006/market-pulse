"""
Market Pulse – interface Streamlit opérationnelle
"""
import streamlit as st
import pandas as pd
from pathlib import Path

from market_pulse.pipeline import run_pulse, update_all, load_score_history, load_local_prices, load_local_fx
from market_pulse.report import report_to_markdown
from market_pulse.config import DEFAULT_MARKET

st.set_page_config(page_title="Market Pulse", layout="wide", page_icon="📡")
st.title("📡 Market Pulse")
st.caption(DEFAULT_MARKET.display_name + " · système opérationnel")

with st.sidebar:
    st.header("Contrôles")
    horizon = st.slider("Horizon (mois)", 1, 6, 3)
    if st.button("🔄 Mettre à jour les données"):
        with st.spinner("Téléchargement Pink Sheet + BCE…"):
            status = update_all("riz", try_online=True)
        st.json(status)
    show_tech = st.checkbox("Détails techniques", value=False)
    show_md = st.checkbox("Rapport Markdown", value=False)

with st.spinner("Calcul en cours…"):
    result = run_pulse(product="riz", horizon=horizon, use_online_if_needed=True)

report = result["report"]
prices_s = load_local_prices("riz")
fx_s = load_local_fx()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Score", f"{report['score']:.0f}/100")
c2.metric("État", report["state_label"])
c3.metric("Prix", f"{result['last_price']:.1f}", help=report.get("unit", ""))
c4.metric("P(hausse)", f"{report['p_up']*100:.0f} %")
c5.metric("Source", result.get("data_source", "?"))

st.markdown("---")
st.subheader(f"{report['emoji']} {report['tension_label']}")

col_a, col_b = st.columns([1.4, 1])
with col_a:
    st.markdown("### Situation")
    st.markdown(report["situation"])
    st.markdown("### Principaux signaux")
    if report["drivers"]:
        for d in report["drivers"]:
            st.markdown(d)
    else:
        st.markdown("_Aucun signal marqué._")
    st.markdown("### Conséquences probables")
    for c in report["consequences"]:
        st.markdown(f"- {c}")

with col_b:
    st.markdown("### Probabilités")
    st.bar_chart(report["probabilities"])
    st.markdown("### Fourchette (P10–P90)")
    fc = report["forecast"]
    st.write({
        "P10": fc.get("p10"),
        "P25": fc.get("p25"),
        "Médiane": fc.get("p50"),
        "P75": fc.get("p75"),
        "P90": fc.get("p90"),
    })

st.markdown("### Actions suggérées")
ac1, ac2, ac3 = st.columns(3)
for col, (actor, acts) in zip([ac1, ac2, ac3], report["actions"].items()):
    with col:
        st.markdown(f"**{actor.capitalize()}**")
        for a in acts:
            st.markdown(f"- {a}")

st.markdown("---")
st.subheader("Données de marché")
if prices_s is not None and len(prices_s) > 0:
    chart_df = pd.DataFrame({"Prix USD/t": prices_s.astype(float)}).tail(60)
    st.line_chart(chart_df)
if fx_s is not None and len(fx_s) > 0:
    st.caption("EUR/USD (BCE) – 36 derniers mois")
    st.line_chart(pd.DataFrame({"EURUSD": fx_s.astype(float)}).tail(36))

hist = load_score_history()
if len(hist) > 0:
    st.subheader("Historique des scores Market Pulse")
    st.line_chart(hist.set_index("date")["score"])

with st.expander("⚠️ Avertissements et limites"):
    for w in report["warnings"]:
        st.markdown(f"- {w}")
    st.caption("Outil de veille. Ne constitue pas une recommandation d'achat ou de vente.")

if show_tech:
    st.subheader("Technique")
    st.json({
        "components": report.get("components"),
        "missing": report.get("missing_components"),
        "coverage": report.get("history_coverage"),
        "n_obs": result.get("n_obs"),
        "last_eurusd": result.get("last_eurusd"),
    })

if show_md:
    st.code(report_to_markdown(report), language="markdown")
