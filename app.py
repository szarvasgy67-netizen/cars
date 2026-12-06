import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Európai Autó TCO, Értékvesztés & Státusz Kalkulátor", page_icon="🚗", layout="wide")

st.title("🚗 Európai Autó Ár / Értékvesztés / Megbízhatóság / Státusz Kalkulátor")
st.markdown(
    "Hasonlítsd össze az európai eladási toplisták legnépszerűbb modelljeit **kategóriánként**, "
    "**5 és 10 éves valós nettó költség**, **vállalati státuszérték** és **típushibák** alapján!"
)

@st.cache_data
def load_data():
    return pd.read_csv("cars_data.csv")

try:
    df_all = load_data()
except FileNotFoundError:
    st.error("Hiányzik a `cars_data.csv` fájl a repóból! Töltsd fel az adatbázis fájlt is.")
    st.stop()

# Oldalsáv - Szűrők
st.sidebar.header("🔍 Szűrők")
osszes_kat = sorted(df_all["Kategoria"].unique().tolist())
valasztott_kat = st.sidebar.multiselect(
    "Kategóriák kiválasztása:",
    options=osszes_kat,
    default=osszes_kat[:2]  # Alapból az első 2 kategória aktív a gyors áttekintéshez
)

kereses = st.sidebar.text_input("Keresés modellre (pl. Mondeo, Octavia, RAV4):")

df = df_all.copy()
if valasztott_kat:
    df = df[df["Kategoria"].isin(valasztott_kat)]
if kereses:
    df = df[df["Modell"].str.contains(kereses, case=False, na=False)]

if df.empty:
    st.warning("Nincs a szűrésnek megfelelő autó. Válassz ki legalább egy kategóriát!")
    st.stop()

st.sidebar.header("⏱️ Vizsgált időtáv")
idotav = st.sidebar.radio("Mennyi ideig tartod meg az autót?", ["5 év", "10 év"], index=1)

st.sidebar.header("⚖️ Prioritások (Súlyozás)")
w_netto_koltseg = st.sidebar.slider("Valós nettó költség (Értékvesztés + Szerviz)", 0, 100, 40)
w_uj_ar = st.sidebar.slider("Kezdeti tőkeigény (Új ár)", 0, 100, 20)
w_statusz = st.sidebar.slider("Státusz és presztízs", 0, 100, 40)

# Kalkulációk
if idotav == "5 év":
    df["Ertekvesztes"] = df["Uj_ar"] - df["Ertek_5ev"]
    df["Szerviz_koltseg"] = df["Szerviz_5ev"]
    df["Maradvanyertek"] = df["Ertek_5ev"]
    honapok = 60
else:
    df["Ertekvesztes"] = df["Uj_ar"] - df["Ertek_10ev"]
    df["Szerviz_koltseg"] = df["Szerviz_10ev"]
    df["Maradvanyertek"] = df["Ertek_10ev"]
    honapok = 120

df["Netto_TCO"] = df["Ertekvesztes"] + df["Szerviz_koltseg"]
df["Havi_buko_eFt"] = (df["Netto_TCO"] * 1000) / honapok

# Normalizálás
df["Pont_TCO"] = 100 * (df["Netto_TCO"].max() - df["Netto_TCO"]) / (df["Netto_TCO"].max() - df["Netto_TCO"].min() + 0.01)
df["Pont_Ar"] = 100 * (df["Uj_ar"].max() - df["Uj_ar"]) / (df["Uj_ar"].max() - df["Uj_ar"].min() + 0.01)
df["Pont_Statusz"] = df["Statusz"] * 10

osszsuly = max(w_netto_koltseg + w_uj_ar + w_statusz, 1)
df["Index"] = (
    df["Pont_TCO"] * w_netto_koltseg +
    df["Pont_Ar"] * w_uj_ar +
    df["Pont_Statusz"] * w_statusz
) / osszsuly

df = df.sort_values(by="Index", ascending=False).reset_index(drop=True)
df.index += 1

# 1. Táblázat
st.subheader(f"🏆 Rangsor ({idotav}s távlatban – {len(df)} találat)")
tablazat = df[[
    "Modell", "Kategoria", "Index", "Uj_ar", "Maradvanyertek", "Ertekvesztes",
    "Szerviz_koltseg", "Netto_TCO", "Havi_buko_eFt", "Statusz", "Pozicio"
]].copy()

tablazat.columns = [
    "Modell", "Kategória", "Index (0-100)", "Új ár (M Ft)", f"Érték {idotav} múlva (M Ft)",
    "Értékvesztés (M Ft)", "Szerviz & hiba (M Ft)", "Valós nettó bukó (M Ft)",
    "Havi átlagköltség (eFt)", "Státusz (1-10)", "Tipikus pozíció"
]

st.dataframe(
    tablazat.style.format({
        "Index (0-100)": "{:.1f}",
        "Új ár (M Ft)": "{:.1f}",
        f"Érték {idotav} múlva (M Ft)": "{:.1f}",
        "Értékvesztés (M Ft)": "{:.1f}",
        "Szerviz & hiba (M Ft)": "{:.1f}",
        "Valós nettó bukó (M Ft)": "{:.1f}",
        "Havi átlagköltség (eFt)": "{:.0f}",
        "Státusz (1-10)": "{:.1f}",
    }),
    use_container_width=True,
    height=440
)

# 2. Grafikon és Típushibák
col1, col2 = st.columns([1.2, 1])

with col1:
    st.subheader(f"📊 Státusz vs. {idotav}s Valós Nettó Költség")
    fig = px.scatter(
        df,
        x="Netto_TCO",
        y="Statusz",
        size="Index",
        color="Kategoria",
        hover_name="Modell",
        hover_data={"Havi_buko_eFt": ":.0f", "Szerviz_koltseg": ":.1f", "Index": ":.1f"},
        labels={
            "Netto_TCO": f"{idotav}s valós bukó: Értékvesztés + Szerviz (M Ft)",
            "Statusz": "Státusz érték (1-10)",
            "Kategoria": "Kategória"
        },
        height=460
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("🔧 Mi romlik el benne nagy valószínűséggel?")
    valasztott = st.selectbox("Válassz modellt a részletes hibalistához:", df["Modell"].tolist())
    sor = df[df["Modell"] == valasztott].iloc[0]

    st.metric(
        label=f"{valasztott} – Havi átlagos értékvesztés + szerviz ({idotav})",
        value=f"{sor['Havi_buko_eFt']:.0f} ezer Ft / hó",
        delta=f"Maradványérték {idotav} múlva: {sor['Maradvanyertek']:.1f} M Ft",
        delta_color="off"
    )
    st.warning(f"**Jellemző típushibák és kockázatok:**\n\n{sor['Tipushibak']}")
    st.info(f"**Tipikus profil:** {sor['Pozicio']} (Státusz: {sor['Statusz']}/10)")
