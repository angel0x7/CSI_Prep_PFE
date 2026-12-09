"""
WISEE · écran de veille de nuit pour un EHPAD (Streamlit).

Lancement, depuis la racine du dépôt :
    streamlit run interface/app.py
puis ouvrir http://localhost:8501 (tout reste en local sur le PC).

L'écran principal est celui d'un veilleur de nuit : les chambres de l'étage, la chambre
équipée avec la résidente placée sur le plan, son activité, les alertes et le journal.
Il déroule un enregistrement réel « comme en direct » (veille.py, même calcul que le vrai
direct interface/direct.py), avec des modèles qui n'ont jamais vu ce qui est rejoué.

Barre latérale (repliée par défaut) : vitesse, mode démonstration (vraie position et
score, pour le jury) et écran technique (courbes et chiffres de tout le scénario).
"""
import json
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import veille  # noqa: E402
st.set_page_config(page_title="WISEE · Veille de nuit", page_icon="🌙", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown("""<style>
.block-container {padding: 1.2rem 1.4rem 0.4rem; max-width: 1560px;}
header[data-testid='stHeader'] {background: transparent;}
[data-testid='stToolbar'], [data-testid='stAppDeployButton'], footer {display: none;}
</style>""", unsafe_allow_html=True)

FOND, PANNEAU, TEXTE = "#0b1015", "#131a22", "#e8ecf0"
SOMBRE = dict(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=PANNEAU, font=dict(color=TEXTE))


def version_calcul() -> str:
    """Empreinte du code de calcul : le cache se vide tout seul quand veille.py, direct.py ou
    baseline_rf.py changent (le menu « Clear cache » de Streamlit est masqué)."""
    import hashlib
    h = hashlib.sha1()
    for f in (ICI / "veille.py", ICI / "direct.py", ICI.parent / "model/localisation/baseline_rf.py"):
        h.update(f.read_bytes())
    return h.hexdigest()[:12]


@st.cache_data(show_spinner="Connexion aux capteurs de la chambre 101… (première ouverture : environ 1 minute)",
               persist="disk")
def charger(nom: str, version: str) -> dict:
    return veille.scenario(nom)


# ------------------------------------------------------------ barre latérale
with st.sidebar:
    st.header("Réglages")
    ecran = st.radio("Écran", ["Veille de nuit", "Technique"], horizontal=True)
    nom = st.selectbox("Enregistrement diffusé", list(veille.SCENARIOS))
    vitesse = st.select_slider("Vitesse", options=[1, 2, 4, 8], value=1,
                               format_func=lambda v: "temps réel" if v == 1 else f"×{v}")
    demo = st.toggle("Mode démonstration (vraie position et score)", value=False)
    st.caption("L'écran déroule un enregistrement réel comme un direct ; "
               "il reboucle à la fin. Le modèle n'a jamais vu ce qui est diffusé.")

sc = charger(nom, version_calcul())

# ------------------------------------------------------------ veille de nuit
if ecran == "Veille de nuit":
    pas = [{"t": p["t"], "e": p["etat"], "pos": p["position"], "conf": p["confiance"],
            "fps": [p["fps"][rx] for rx in veille.b.RX], "v": p["verite"] if demo else None} for p in sc["pas"]]
    donnees = {"pas": pas, "pas_s": sc["pas_s"], "vitesse": vitesse, "demo": demo,
               "resident": "Mme B.", "chambre": "101"}
    page = (ICI / "veille.html").read_text(encoding="utf-8").replace(
        "/*__DONNEES__*/null", json.dumps(donnees, ensure_ascii=False))
    components.html(page, height=880, scrolling=False)

# ------------------------------------------------------------ écran technique
else:
    bl = veille.bilan(sc["pas"])
    st.subheader("Ce que vaut l'écran de veille sur cet enregistrement")
    st.caption(f"{sc['nom']} · {', '.join(sc['segments'])} · données jamais vues par les modèles")
    c = st.columns(4)
    c[0].metric("Chambre vide reconnue", f"{bl['vide_vue'] / bl['vide']:.0%}", f"{bl['vide']} pas de 0,5 s", delta_color="off")
    c[1].metric("Fausse « chambre vide »", f"{bl['fausse_absence'] / bl['occupe']:.1%}",
                "du temps où elle est là", delta_color="off")
    c[2].metric("Position affichée (debout)", f"{bl['affiche'] / bl['debout']:.0%}",
                f"seuil de fiabilité {sc['seuil_confiance']:.0%}", delta_color="off")
    c[3].metric("Position juste quand affichée", f"{bl['case_juste'] / bl['affiche']:.0%} case",
                f"{bl['zone_juste'] / bl['affiche']:.0%} zone (quart de chambre)", delta_color="off")

    pas = sc["pas"]
    t = [p["t"] for p in pas]
    fonds = {"absent": "rgba(148,163,184,.16)", "mouvement": "rgba(245,158,11,.14)"}

    def bandes(fig):
        debut = 0
        for k in range(1, len(pas) + 1):
            if k == len(pas) or pas[k]["etat"] != pas[debut]["etat"]:
                if pas[debut]["etat"] in fonds:
                    fig.add_vrect(x0=pas[debut]["t"], x1=pas[k - 1]["t"] + sc["pas_s"],
                                  fillcolor=fonds[pas[debut]["etat"]], line_width=0)
                debut = k

    fig = go.Figure(go.Scatter(x=t, y=[p["changement"] for p in pas], mode="lines", line=dict(color=TEXTE, width=1.2)))
    fig.add_hline(y=sc["seuil_changement"], line_dash="dash", line_color="#2dd4bf",
                  annotation_text=f"seuil {sc['seuil_changement']} dB (pièces vides {', '.join(sc['reference_vide'])})")
    bandes(fig)
    fig.update_layout(**SOMBRE, height=260, margin=dict(l=10, r=10, t=40, b=10), showlegend=False,
                      title="Écart au spectre de la chambre vide (dB) · fond gris : affichée vide, orange : mouvement",
                      xaxis_title="temps (s)")
    st.plotly_chart(fig, width="stretch")

    fig = go.Figure()
    for rx, couleur in zip(veille.b.RX, [TEXTE, "#2dd4bf", "#f59e0b", "#a78bfa"]):
        fig.add_trace(go.Scatter(x=t, y=[p["ecarts"][rx] if p["ecarts"] else None for p in pas], mode="lines",
                                 name=rx, line=dict(color=couleur, width=1)))
    bandes(fig)
    fig.update_layout(**SOMBRE, height=240, margin=dict(l=10, r=10, t=40, b=10),
                      title="Écart à la pièce vide, par récepteur (dB) · un RX qui reste plat ne voit presque rien",
                      xaxis_title="temps (s)")
    st.plotly_chart(fig, width="stretch")

    fig = go.Figure(go.Scatter(x=t, y=[p["indice"] for p in pas], mode="lines", line=dict(color=TEXTE, width=1.2)))
    bandes(fig)
    fig.update_layout(**SOMBRE, height=220, margin=dict(l=10, r=10, t=40, b=10), showlegend=False,
                      title="Indice de mouvement (seuil appris sur la calibration)", xaxis_title="temps (s)")
    st.plotly_chart(fig, width="stretch")

    fig = go.Figure()
    for rx, couleur in zip(veille.b.RX, [TEXTE, "#2dd4bf", "#f59e0b", "#a78bfa"]):
        fig.add_trace(go.Scatter(x=t, y=[p["fps"][rx] for p in pas], mode="lines", name=rx, line=dict(color=couleur, width=1)))
    fig.update_layout(**SOMBRE, height=220, margin=dict(l=10, r=10, t=40, b=10), title="Réception (trames/s)",
                      xaxis_title="temps (s)", yaxis=dict(range=[0, 110]))
    st.plotly_chart(fig, width="stretch")

    st.markdown("**Modèles utilisés pour chaque partie rejouée**")
    st.dataframe(sc["calibrations"], hide_index=True)
    st.caption(
        f"Position : LDA sur l'amplitude moyenne (fenêtres de 2 s), entraînée sur les autres ordres de la séance ; "
        f"affichée seulement si sa probabilité dépasse {sc['seuil_confiance']:.0%}. "
        f"Chambre vide : écart du spectre à la pièce vide au-dessous du seuil pendant {sc['absence_s']} s, "
        f"la personne ayant été vue en dernier près de la porte (rangée A). Les fausses « chambre vide » "
        f"arrivent quand la personne reste immobile sur une case où le signal change peu "
        f"(07/12 : A3, B4, B1, D3, C2 ; aucune ligne émetteur-récepteur utile n'y passe).")
