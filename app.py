import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Autó TCO, Értékvesztés & Státusz Kalkulátor", page_icon="🚗", layout="wide")

st.title("🚗 Autó Ár / Értékvesztés / Megbízhatóság / Státusz Kalkulátor")
st.markdown(
    "Kalkuláld ki a **5 és 10 éves valós nettó költséget** (értékvesztés + szerviz), "
    "vesd össze a **státuszértékkel**, és nézd meg a **típushibákat**!"
)

# Bővített adatbázis reális európai/hazai adatokkal (M Ft)
default_data = [
    {
        "Modell": "Suzuki Vitara 1.4 Hybrid",
        "Uj_ar": 8.5,
        "Ertek_5ev": 5.3,
        "Ertek_10ev": 3.1,
        "Szerviz_5ev": 0.5,
        "Szerviz_10ev": 1.4,
        "Statusz": 3.5,
        "Pozicio": "Magánvásárló / Területi képviselő",
        "Tipushibak": "48V indítógenerátor (ritka), futómű szilentek, zörgő műanyagok, kuplung (városi használatnál)"
    },
    {
        "Modell": "Toyota Corolla 1.8 Hybrid",
        "Uj_ar": 11.5,
        "Ertek_5ev": 7.4,
        "Ertek_10ev": 4.4,
        "Szerviz_5ev": 0.6,
        "Szerviz_10ev": 1.5,
        "Statusz": 5.5,
        "Pozicio": "Középvezető / Flotta alap",
        "Tipushibak": "12V kisakkumulátor lemerülés, EGR-szelep kokszosodás, hibrid akku hűtőventilátor eltömődés"
    },
    {
        "Modell": "Mazda6 2.5 Takumi",
        "Uj_ar": 14.8,
        "Ertek_5ev": 8.6,
        "Ertek_10ev": 4.8,
        "Szerviz_5ev": 0.7,
        "Szerviz_10ev": 1.8,
        "Statusz": 7.5,
        "Pozicio": "Osztályvezető / Igényes magán",
        "Tipushibak": "Tükörbehajtó motor fogaskerék, féknyereg szorulás, vékony fényezés (kőfelverődés)"
    },
    {
        "Modell": "Ford Mondeo Hybrid Vignale",
        "Uj_ar": 15.5,
        "Ertek_5ev": 7.2,
        "Ertek_10ev": 3.6,
        "Szerviz_5ev": 0.8,
        "Szerviz_10ev": 2.0,
        "Statusz": 7.6,
        "Pozicio": "Osztályvezető / Kiemelt flotta",
        "Tipushibak": "eCVT váltó csapágy (150e km felett), 12V akkumulátor, ajtózár mikrokapcsolók, futómű lengőkarok"
    },
    {
        "Modell": "Toyota Camry 2.5 Hybrid",
        "Uj_ar": 17.8,
        "Ertek_5ev": 11.2,
        "Ertek_10ev": 6.5,
        "Szerviz_5ev": 0.7,
        "Szerviz_10ev": 1.7,
        "Statusz": 7.4,
        "Pozicio": "Felsővezető / Diplomácia",
        "Tipushibak": "12V segédakkumulátor, első fékbetét/tárcsa gyorsabb kopása a súly miatt, fedélzeti elektronika lassúsága"
    },
    {
        "Modell": "VW Passat Elegance 2.0 TDI",
        "Uj_ar": 17.5,
        "Ertek_5ev": 9.5,
        "Ertek_10ev": 4.7,
        "Szerviz_5ev": 1.0,
        "Szerviz_10ev": 3.1,
        "Statusz": 7.1,
        "Pozicio": "Közép- és felsővezető",
        "Tipushibak": "DSG kettőstömegű lendkerék és mechatronika, AdBlue befecskendező/NOx szenzor, vízpumpa folyás"
    },
    {
        "Modell": "Škoda Superb L&K 2.0 TDI",
        "Uj_ar": 18.5,
        "Ertek_5ev": 10.2,
        "Ertek_10ev": 5.2,
        "Szerviz_5ev": 1.0,
        "Szerviz_10ev": 3.2,
        "Statusz": 8.0,
        "Pozicio": "Felsővezető / Cégvezető",
        "Tipushibak": "DSG kuplung/kettőstömegű, DCC adaptív lengéscsillapító, AdBlue rendszer, SOS modul hiba"
    },
    {
        "Modell": "Volvo V60 Inscription D4/B4",
        "Uj_ar": 20.5,
        "Ertek_5ev": 10.5,
        "Ertek_10ev": 5.0,
        "Szerviz_5ev": 1.2,
        "Szerviz_10ev": 3.6,
        "Statusz": 8.8,
        "Pozicio": "Senior Manager / Cégvezető",
        "Tipushibak": "EGR-hűtő repedés/eltömődés, turbó csövek, 48V mild-hybrid akku (B4), drága légrugó/futómű elemek"
    },
    {
        "Modell": "BMW 320d / 330e (G20)",
        "Uj_ar": 21.5,
        "Ertek_5ev": 11.4,
        "Ertek_10ev": 5.6,
        "Szerviz_5ev": 1.1,
        "Szerviz_10ev": 3.8,
        "Statusz": 9.2,
        "Pozicio": "Senior Manager / Ügyvezető",
        "Tipushibak": "EGR-hűtő visszahívás, xDrive osztómű (összkerekesnél), nagyfeszültségű hűtőkör szelep (330e), DPF"
    },
    {
        "Modell": "Lexus ES 300h",
        "Uj_ar": 22.0,
        "Ertek_5ev": 13.8,
        "Ertek_10ev": 7.8,
        "Szerviz_5ev": 0.8,
        "Szerviz_10ev": 1.9,
        "Statusz": 9.0,
        "Pozicio": "Cégvezető / Prémium racionális",
        "Tipushibak": "12V akkumulátor, kerékcsapágyak, nagy értékű karosszéria/lámpa elemek koccanásnál"
    },
]

if "cars_df" not in st.session_state:
    st.session_state["cars_df"] = pd.DataFrame(default_data)

df = st.session_state["cars_df"].copy()

# Oldalsáv - Időtáv és Súlyozás
st.sidebar.header("⏱️ Vizsgált időtáv")
idotav = st.sidebar.radio("Mennyi ideig tartod meg az autót?", ["5 év", "10 év"], index=1)

st.sidebar.header("⚖️ Prioritások (Súlyozás)")
w_netto_koltseg = st.sidebar.slider("Valós nettó költség (Értékvesztés + Szerviz)", 0, 100, 40)
w_uj_ar = st.sidebar.slider("Kezdeti tőkeigény (Új ár)", 0, 100, 20)
w_statusz = st.sidebar.slider("Státusz és presztízs", 0, 100, 40)

st.sidebar.markdown("---")
st.sidebar.caption(
    "**Hogyan számol a modell?**\n"
    "Valós bukó (Nettó TCO) = Új ár − Maradványérték + Szerviz/hibaköltség."
)

# Új modell hozzáadása
with st.expander("➕ Saját autó vagy használt vétel szimulálása"):
    c1, c2, c3, c4 = st.columns(4)
    nev = c1.text_input("Modell neve", "Honda Civic e:HEV")
    ar = c2.number_input("Vételár (M Ft)", 2.0, 60.0, 13.5, step=0.5)
    e5 = c3.number_input("Érték 5 év múlva (M Ft)", 1.0, 50.0, 8.2, step=0.5)
    e10 = c4.number_input("Érték 10 év múlva (M Ft)", 0.5, 40.0, 4.8, step=0.5)

    c5, c6, c7, c8 = st.columns(4)
    s5 = c5.number_input("5 éves szerviz/hiba (M Ft)", 0.2, 10.0, 0.7, step=0.1)
    s10 = c6.number_input("10 éves szerviz/hiba (M Ft)", 0.5, 20.0, 1.8, step=0.1)
    stat = c7.slider("Státusz (1-10)", 1.0, 10.0, 6.8, step=0.5)
    poz = c8.text_input("Tipikus pozíció", "Középvezető")
    hibak = st.text_input("Jellemző típushibák", "Kormánymű kopogás, kondenzátor sérülékenység, 12V akku")

    if st.button("Hozzáadás a listához"):
        uj_sor = pd.DataFrame([{
            "Modell": nev, "Uj_ar": ar, "Ertek_5ev": e5, "Ertek_10ev": e10,
            "Szerviz_5ev": s5, "Szerviz_10ev": s10, "Statusz": stat,
            "Pozicio": poz, "Tipushibak": hibak
        }])
        st.session_state["cars_df"] = pd.concat([st.session_state["cars_df"], uj_sor], ignore_index=True)
        st.rerun()

# Kalkulációk az idősáv alapján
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

# Normalizálás (0-100)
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

# 1. Fő táblázat
st.subheader(f"🏆 Rangsor ({idotav}s távlatban)")
tablazat = df[[
    "Modell", "Index", "Uj_ar", "Maradvanyertek", "Ertekvesztes",
    "Szerviz_koltseg", "Netto_TCO", "Havi_buko_eFt", "Statusz", "Pozicio"
]].copy()

tablazat.columns = [
    "Modell", "Index (0-100)", "Új ár (M Ft)", f"Érték {idotav} múlva (M Ft)",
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
    use_container_width=True
)

# 2. Grafikonok és Típushibák egymás mellett
col1, col2 = st.columns([1.1, 1])

with col1:
    st.subheader(f"📊 Státusz vs. {idotav}s Valós Nettó Költség")
    fig = px.scatter(
        df,
        x="Netto_TCO",
        y="Statusz",
        size="Index",
        color="Modell",
        hover_name="Modell",
        hover_data={"Havi_buko_eFt": ":.0f", "Szerviz_koltseg": ":.1f", "Index": ":.1f"},
        labels={
            "Netto_TCO": f"{idotav}s valós bukó: Értékvesztés + Szerviz (M Ft)",
            "Statusz": "Státusz érték (1-10)"
        },
        height=450
    )
    fig.update_layout(showlegend=False)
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
    st.info(f"**Tipikus vállalati/társadalmi profil:** {sor['Pozicio']} (Státusz: {sor['Statusz']}/10)")
