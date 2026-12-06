import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Európai Autó TCO, Értékvesztés & Státusz Kalkulátor", page_icon="🚗", layout="wide")

st.title("🚗 Európai Autó Ár / Értékvesztés / Megbízhatóság / Státusz Kalkulátor")
st.markdown(
    "Hasonlítsd össze az európai eladási toplisták legnépszerűbb modelljeit **kategóriánként**, "
    "**5 és 10 éves valós nettó költség**, **vállalati státuszérték** és **típushibák** alapján!"
)

def load_data():
    return pd.read_csv("cars_data.csv")

try:
    df_all = load_data()
except FileNotFoundError:
    st.error("Hiányzik a `cars_data.csv` fájl a repóból!")
    st.stop()

# Oldalsáv - Szűrők
st.sidebar.header("🔍 Szűrők")
osszes_kat = sorted(df_all["Kategoria"].unique().tolist())
valasztott_kat = st.sidebar.multiselect(
    "Kategóriák kiválasztása:",
    options=osszes_kat,
    default=osszes_kat[:4]  # Alapból az első 4 kategória aktív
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

# --- ÚJ RÉSZ: Kategóriára szabott vagy egyéni súlyozás ---
st.sidebar.header("⚖️ Prioritások (Súlyozás)")
suly_mod = st.sidebar.radio(
    "Hogyan számoljon az algoritmus?",
    ["Automatikus (típusra szabott alapbeállítás)", "Egyéni (csúszkákkal állítható)"]
)

# Kategóriánkénti tipikus vásárlói súlyok (Költség %, Új ár %, Státusz %)
kategoria_sulyok = {
    "1. Kisautók (Top 15)": (45, 45, 10),
    "2. Kompakt kategória (Top 20)": (45, 35, 20),
    "3. SUV-ok (Top 25)": (40, 30, 30),
    "4. Közép & Felsőkategória (Top 20)": (35, 20, 45),
    "5. Szuperluxus & Szupersport": (15, 10, 75),
}

if suly_mod == "Egyéni (csúszkákkal állítható)":
    w_netto_koltseg = st.sidebar.slider("Valós nettó költség (Értékvesztés + Szerviz)", 0, 100, 40)
    w_uj_ar = st.sidebar.slider("Kezdeti tőkeigény (Új ár)", 0, 100, 20)
    w_statusz = st.sidebar.slider("Státusz és presztízs", 0, 100, 40)
else:
    st.sidebar.info(
        "**Alapértelmezett súlyok (Költség / Ár / Státusz):**\n"
        "- **Kisautók:** 45% / 45% / 10%\n"
        "- **Kompaktok:** 45% / 35% / 20%\n"
        "- **SUV-ok:** 40% / 30% / 30%\n"
        "- **Közép & Felső:** 35% / 20% / 45%\n"
        "- **Szuperluxus:** 15% / 10% / 75%"
    )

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

# Súlyozott Index számítása soronként
def szamol_index(row):
    if suly_mod == "Egyéni (csúszkákkal állítható)":
        wk, wa, ws = w_netto_koltseg, w_uj_ar, w_statusz
    else:
        wk, wa, ws = kategoria_sulyok.get(row["Kategoria"], (40, 20, 40))
    osszsuly = max(wk + wa + ws, 1)
    return (row["Pont_TCO"] * wk + row["Pont_Ar"] * wa + row["Pont_Statusz"] * ws) / osszsuly

df["Index"] = df.apply(szamol_index, axis=1)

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
