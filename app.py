import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Autó Ár / Érték / Státusz Kalkulátor", page_icon="🚗", layout="wide")

st.title("🚗 Autó Ár / Megbízhatóság / Státusz Rangsoroló")
st.markdown("Hasonlítsd össze a modelleket **új ár**, **10 éves várható szerviz- és hibaköltség**, valamint **vállalati/társadalmi státuszérték** alapján!")

# Alap adatbázis (bővíthető)
default_data = [
    {"Modell": "Suzuki Vitara 1.4 Hybrid", "Uj_ar_mFt": 8.5, "Szerviz_10ev_mFt": 1.4, "Statusz_pont": 3.5, "Tipikus_felhasznalo": "Magánvásárló / Területi képviselő"},
    {"Modell": "Toyota Corolla 1.8 Hybrid", "Uj_ar_mFt": 11.5, "Szerviz_10ev_mFt": 1.5, "Statusz_pont": 5.5, "Tipikus_felhasznalo": "Középvezető / Flotta alap"},
    {"Modell": "Mazda6 2.5 Takumi", "Uj_ar_mFt": 14.8, "Szerviz_10ev_mFt": 1.8, "Statusz_pont": 7.5, "Tipikus_felhasznalo": "Osztályvezető / Igényes magán"},
    {"Modell": "Škoda Superb L&K 2.0 TDI", "Uj_ar_mFt": 18.5, "Szerviz_10ev_mFt": 3.2, "Statusz_pont": 8.0, "Tipikus_felhasznalo": "Felsővezető / Cégvezető"},
    {"Modell": "Lexus ES 300h", "Uj_ar_mFt": 22.0, "Szerviz_10ev_mFt": 1.9, "Statusz_pont": 9.0, "Tipikus_felhasznalo": "Cégvezető / Prémium racionális"},
    {"Modell": "BMW 320d / 330e (G20)", "Uj_ar_mFt": 21.5, "Szerviz_10ev_mFt": 3.8, "Statusz_pont": 9.2, "Tipikus_felhasznalo": "Senior Manager / Ügyvezető"},
    {"Modell": "Ford Mondeo Hybrid Vignale (ref.)", "Uj_ar_mFt": 15.5, "Szerviz_10ev_mFt": 2.0, "Statusz_pont": 7.6, "Tipikus_felhasznalo": "Osztályvezető / Kiemelt flotta"},
    {"Modell": "VW Passat Elegance 2.0 TDI", "Uj_ar_mFt": 17.5, "Szerviz_10ev_mFt": 3.1, "Tipikus_felhasznalo": "Közép- és felsővezető"},
    {"Modell": "Toyota Camry 2.5 Hybrid", "Uj_ar_mFt": 17.8, "Szerviz_10ev_mFt": 1.7, "Statusz_pont": 7.4, "Tipikus_felhasznalo": "Felsővezető / Diplomácia"},
    {"Modell": "Volvo V60 Inscription", "Uj_ar_mFt": 20.5, "Szerviz_10ev_mFt": 3.6, "Statusz_pont": 8.8, "Tipikus_felhasznalo": "Senior Manager / Cégvezető"},
]

df = pd.DataFrame(default_data)

# Oldalsáv - Súlyozási csúszkák
st.sidebar.header("⚖️ Személyes prioritások (Súlyozás)")
w_ar = st.sidebar.slider("Új vételár fontossága", 0, 100, 35)
w_megbizhatosag = st.sidebar.slider("10 éves szervizköltség (megbízhatóság)", 0, 100, 35)
w_statusz = st.sidebar.slider("Státusz és presztízs fontossága", 0, 100, 30)

st.sidebar.markdown("---")
st.sidebar.info(
    "**Státusz skála (1–10):**\n"
    "- **1–4:** Népautó, flottás alapmodell\n"
    "- **5–7:** Középvezetői, igényes polgári\n"
    "- **8–10:** Felsővezetői, ügyvezetői prémium"
)

# Új autó hozzáadása űrlap
with st.expander("➕ Saját autó hozzáadása a listához"):
    c1, c2, c3, c4, c5 = st.columns(5)
    uj_nev = c1.text_input("Modell neve", "Honda Civic e:HEV")
    uj_ar = c2.number_input("Új ár (M Ft)", 4.0, 60.0, 13.5, step=0.5)
    uj_szerviz = c3.number_input("10 éves szerviz/hiba (M Ft)", 0.5, 15.0, 1.8, step=0.1)
    uj_statusz = c4.slider("Státusz pont (1-10)", 1.0, 10.0, 6.5, step=0.5)
    uj_profil = c5.text_input("Tipikus felhasználó", "Középvezető")
    if st.button("Hozzáadás a rangsorhoz"):
        new_row = pd.DataFrame([{
            "Modell": uj_nev,
            "Uj_ar_mFt": uj_ar,
            "Szerviz_10ev_mFt": uj_szerviz,
            "Statusz_pont": uj_statusz,
            "Tipikus_felhasznalo": uj_profil
        }])
        st.session_state["custom_df"] = pd.concat(
            [st.session_state.get("custom_df", df), new_row], ignore_index=True
        )

if "custom_df" in st.session_state:
    df = st.session_state["custom_df"]

# Normalizálás (0-100 skálára)
# Alacsonyabb ár = magasabb pontszám
df["Ar_pont"] = 100 * (df["Uj_ar_mFt"].max() - df["Uj_ar_mFt"]) / (df["Uj_ar_mFt"].max() - df["Uj_ar_mFt"].min() + 0.01)
# Alacsonyabb 10 éves szervizköltség = magasabb pontszám
df["Megbizhatosag_pont"] = 100 * (df["Szerviz_10ev_mFt"].max() - df["Szerviz_10ev_mFt"]) / (df["Szerviz_10ev_mFt"].max() - df["Szerviz_10ev_mFt"].min() + 0.01)
# Magasabb státusz = magasabb pontszám
df["Statusz_norm"] = df["Statusz_pont"] * 10

osszsuly = w_ar + w_megbizhatosag + w_statusz
if osszsuly == 0:
    osszsuly = 1

df["Osszpontszam"] = (
    df["Ar_pont"] * w_ar +
    df["Megbizhatosag_pont"] * w_megbizhatosag +
    df["Statusz_norm"] * w_statusz
) / osszsuly

df["TCO_10ev_mFt"] = df["Uj_ar_mFt"] + df["Szerviz_10ev_mFt"]
df = df.sort_values(by="Osszpontszam", ascending=False).reset_index(drop=True)
df.index += 1

# Megjelenítés
col_table, col_chart = st.columns([1.2, 1])

with col_table:
    st.subheader("🏆 Kalkulált Top Lista")
    display_df = df[["Modell", "Osszpontszam", "Uj_ar_mFt", "Szerviz_10ev_mFt", "TCO_10ev_mFt", "Statusz_pont", "Tipikus_felhasznalo"]].copy()
    display_df.columns = ["Modell", "Index (0-100)", "Új ár (M Ft)", "10 év szerviz (M Ft)", "10 év összköltség (M Ft)", "Státusz (1-10)", "Tipikus pozíció"]
    st.dataframe(display_df.style.format({
        "Index (0-100)": "{:.1f}",
        "Új ár (M Ft)": "{:.1f}",
        "10 év szerviz (M Ft)": "{:.1f}",
        "10 év összköltség (M Ft)": "{:.1f}",
        "Státusz (1-10)": "{:.1f}"
    }), use_container_width=True)

with col_chart:
    st.subheader("📊 Státusz vs. 10 éves összköltség")
    fig = px.scatter(
        df,
        x="TCO_10ev_mFt",
        y="Statusz_pont",
        size="Osszpontszam",
        color="Modell",
        hover_name="Modell",
        labels={"TCO_10ev_mFt": "10 éves teljes költség (M Ft)", "Statusz_pont": "Státusz érték (1-10)"},
        height=450
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
