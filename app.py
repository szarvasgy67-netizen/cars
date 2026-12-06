import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Autó TCO, Státusz & Lízing Kalkulátor Pro", page_icon="🚗", layout="wide")

st.title("🚗 Autó Ár / Értékvesztés / Státusz & Pénzügyi Kalkulátor Pro")
st.markdown(
    "Komplex döntéstámogató rendszer: **Új és használt TCO rangsor**, **státusz-elemzés**, "
    "**céges/magán lízingkalkulátor** és **teljes éves fenntartási költség (üzemanyag, adók, biztosítás)**."
)

def load_data():
    return pd.read_csv("cars_data.csv")

try:
    df_all = load_data()
except FileNotFoundError:
    st.error("Hiányzik a `cars_data.csv` fájl a repóból!")
    st.stop()

# ==========================================
# OLDALSÁV - SZŰRŐK ÉS ÉLECIKLUS BEÁLLÍTÁSOK
# ==========================================
st.sidebar.header("🔍 Szűrők")
osszes_kat = sorted(df_all["Kategoria"].unique().tolist())
valasztott_kat = st.sidebar.multiselect(
    "Kategóriák kiválasztása:",
    options=osszes_kat,
    default=osszes_kat[:4]
)
kereses = st.sidebar.text_input("Keresés modellre (pl. Mondeo, X1, RAV4):")

df = df_all.copy()
if valasztott_kat:
    df = df[df["Kategoria"].isin(valasztott_kat)]
if kereses:
    df = df[df["Modell"].str.contains(kereses, case=False, na=False)]

if df.empty:
    st.warning("Nincs a szűrésnek megfelelő autó. Válassz ki legalább egy kategóriát!")
    st.stop()

st.sidebar.header("⏱️ Vásárlási mód és időtáv")
eletciklus = st.sidebar.radio(
    "Milyen életciklust vizsgáljunk?",
    [
        "Új autó (0 → 5 éves korig)",
        "Új autó (0 → 10 éves korig)",
        "Használt vétel (5 → 10 éves korig)"
    ],
    index=1
)

st.sidebar.header("⚖️ Prioritások (Súlyozás)")
suly_mod = st.sidebar.radio(
    "Súlyozási mód:",
    ["Automatikus (típusra szabott alapbeállítás)", "Egyéni (csúszkákkal állítható)"]
)

kategoria_sulyok = {
    "1. Kisautók (Top 15)": (45, 45, 10),
    "2. Kompakt kategória (Top 20)": (45, 35, 20),
    "3. SUV-ok (Top 25)": (40, 30, 30),
    "4. Közép & Felsőkategória (Top 20)": (35, 20, 45),
    "5. Szuperluxus & Szupersport": (15, 10, 75),
}

if suly_mod == "Egyéni (csúszkákkal állítható)":
    w_netto_koltseg = st.sidebar.slider("Valós nettó költség (Értékvesztés + Szerviz)", 0, 100, 40)
    w_uj_ar = st.sidebar.slider("Kezdeti tőkeigény (Vételár)", 0, 100, 20)
    w_statusz = st.sidebar.slider("Státusz és presztízs", 0, 100, 40)
else:
    st.sidebar.caption(
        "**Kategóriánkénti alap súlyok (Költség / Ár / Státusz):**\n"
        "Kisautó: 45/45/10 | Kompakt: 45/35/20 | SUV: 40/30/30 | Közép/Felső: 35/20/45 | Luxus: 15/10/75"
    )

# ==========================================
# KALKULÁCIÓK AZ ÉLETCIKLUS ALAPJÁN
# ==========================================
if eletciklus == "Új autó (0 → 5 éves korig)":
    df["Vetelar"] = df["Uj_ar"]
    df["Maradvanyertek"] = df["Ertek_5ev"]
    df["Szerviz_koltseg"] = df["Szerviz_5ev"]
    df["Aktualis_Statusz"] = df["Statusz"]
    honapok = 60
elif eletciklus == "Új autó (0 → 10 éves korig)":
    df["Vetelar"] = df["Uj_ar"]
    df["Maradvanyertek"] = df["Ertek_10ev"]
    df["Szerviz_koltseg"] = df["Szerviz_10ev"]
    df["Aktualis_Statusz"] = df["Statusz"]
    honapok = 120
else:  # Használt vétel (5 -> 10 éves korig)
    df["Vetelar"] = df["Ertek_5ev"]
    df["Maradvanyertek"] = df["Ertek_10ev"]
    df["Szerviz_koltseg"] = (df["Szerviz_10ev"] - df["Szerviz_5ev"]).clip(lower=0.3)
    df["Aktualis_Statusz"] = (df["Statusz"] * 0.88).round(1)
    honapok = 60

df["Ertekvesztes"] = df["Vetelar"] - df["Maradvanyertek"]
df["Netto_TCO"] = df["Ertekvesztes"] + df["Szerviz_koltseg"]
df["Havi_buko_eFt"] = (df["Netto_TCO"] * 1000) / honapok

# Részindexek (0-100)
df["Pont_TCO"] = 100 * (df["Netto_TCO"].max() - df["Netto_TCO"]) / (df["Netto_TCO"].max() - df["Netto_TCO"].min() + 0.01)
df["Pont_Ar"] = 100 * (df["Vetelar"].max() - df["Vetelar"]) / (df["Vetelar"].max() - df["Vetelar"].min() + 0.01)
df["Pont_Statusz"] = df["Aktualis_Statusz"] * 10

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

# ==========================================
# FŐ FELÜLET - 3 ÜZLETI MODUL (TABS)
# ==========================================
tab1, tab2, tab3 = st.tabs([
    "🏆 1. Rangsor, Részindexek & Típushibák",
    "🏦 2. Lízing & Hitel Kalkulátor (Céges ÁFA-val)",
    "🧾 3. Teljes Éves Fenntartás & Párbaj"
])

# ------------------------------------------
# TAB 1: RANGSOR & TÍPUSHIBÁK
# ------------------------------------------
with tab1:
    st.subheader(f"🏆 Rangsor – {eletciklus} ({len(df)} modell)")
    tablazat = df[[
        "Modell", "Kategoria", "Index", "Pont_TCO", "Pont_Ar", "Pont_Statusz",
        "Vetelar", "Maradvanyertek", "Ertekvesztes", "Szerviz_koltseg",
        "Netto_TCO", "Havi_buko_eFt", "Aktualis_Statusz"
    ]].copy()

    tablazat.columns = [
        "Modell", "Kategória", "Összetett Index", "Költség pont", "Ár pont", "Státusz pont",
        "Vételár (M Ft)", "Eladási érték (M Ft)", "Értékvesztés (M Ft)", "Szerviz & hiba (M Ft)",
        "Valós bukó (M Ft)", "Havi bukó (eFt)", "Státusz (1-10)"
    ]

    st.dataframe(
        tablazat.style.format({
            "Összetett Index": "{:.1f}",
            "Költség pont": "{:.0f}",
            "Ár pont": "{:.0f}",
            "Státusz pont": "{:.0f}",
            "Vételár (M Ft)": "{:.1f}",
            "Eladási érték (M Ft)": "{:.1f}",
            "Értékvesztés (M Ft)": "{:.1f}",
            "Szerviz & hiba (M Ft)": "{:.1f}",
            "Valós bukó (M Ft)": "{:.1f}",
            "Havi bukó (eFt)": "{:.0f}",
            "Státusz (1-10)": "{:.1f}",
        }),
        use_container_width=True,
        height=420
    )

    col1, col2 = st.columns([1.2, 1])
    with col1:
        st.subheader("📊 Státusz vs. Valós Nettó Költség")
        fig = px.scatter(
            df,
            x="Netto_TCO",
            y="Aktualis_Statusz",
            size="Index",
            color="Kategoria",
            hover_name="Modell",
            hover_data={"Havi_buko_eFt": ":.0f", "Szerviz_koltseg": ":.1f", "Index": ":.1f"},
            labels={
                "Netto_TCO": "Valós nettó bukó: Értékvesztés + Szerviz (M Ft)",
                "Aktualis_Statusz": "Státusz érték (1-10)",
                "Kategoria": "Kategória"
            },
            height=440
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🔧 Típushibák és kockázatok")
        valasztott = st.selectbox("Válassz modellt:", df["Modell"].tolist(), key="tab1_select")
        sor = df[df["Modell"] == valasztott].iloc[0]

        st.metric(
            label=f"{valasztott} – Havi átlagos értékvesztés + szerviz",
            value=f"{sor['Havi_buko_eFt']:.0f} ezer Ft / hó",
            delta=f"Vételár: {sor['Vetelar']:.1f} M Ft → Eladási érték: {sor['Maradvanyertek']:.1f} M Ft",
            delta_color="off"
        )
        st.warning(f"**Jellemző típushibák:**\n\n{sor['Tipushibak']}")
        st.info(f"**Tipikus pozíció:** {sor['Pozicio']} (Státusz: {sor['Aktualis_Statusz']}/10)")
# ------------------------------------------
# TAB 2: LÍZING & HITEL KALKULÁTOR
# ------------------------------------------
with tab2:
    st.subheader("🏦 Céges Lízing & Magán Kölcsön Kalkulátor")
    st.markdown("Számold ki bármelyik modell havi finanszírozási díját, a kamatköltséget és a céges ÁFA-megtakarítást!")

    c_left, c_right = st.columns([1, 1.2])

    with c_left:
        lizing_auto = st.selectbox("Válassz autót a finanszírozáshoz:", df_all["Modell"].tolist(), key="lizing_auto")
        auto_sor = df_all[df_all["Modell"] == lizing_auto].iloc[0]

        alap_ar_brutto = st.number_input(
            "Vételár (Bruttó M Ft):",
            min_value=1.0, max_value=300.0,
            value=float(auto_sor["Uj_ar"]), step=0.5
        )
        vasarlo_tipus = st.radio("Vásárló típusa:", ["Céges (Nyílt végű pénzügyi lízing)", "Magánszemély (Hitel / Zárt végű lízing)"])

        onero_szazalek = st.slider("Önerő (%):", 10, 70, 25, step=5)
        futamido_ho = st.selectbox("Futamidő (hónap):", [24, 36, 48, 60, 72, 84], index=3)

        javasolt_maradvany_pct = int(min(max((auto_sor["Ertek_5ev"] / auto_sor["Uj_ar"]) * 100 * 0.7, 0), 50))
        if "Nyílt végű" in vasarlo_tipus:
            maradvany_szazalek = st.slider("Maradványérték a futamidő végén (%):", 0, 50, javasolt_maradvany_pct, step=5)
            ceges_uzleti_arany = st.slider("Céges használat aránya útnyilvántartással (%):", 0, 100, 80, step=10)
        else:
            maradvany_szazalek = 0
            ceges_uzleti_arany = 0

        thm_kamat = st.slider("Éves kamatláb / THM (%):", 0.0, 20.0, 7.5, step=0.5)

    with c_right:
        brutto_ft = alap_ar_brutto * 1_000_000
        netto_ft = brutto_ft / 1.27
        afa_ft = brutto_ft - netto_ft

        is_bev = any(x in lizing_auto for x in ["Tesla", "ID.3", "Born", "EX30", "MG4", "BYD Atto", "Electric"])
        if "Nyílt végű" in vasarlo_tipus:
            if is_bev:
                visszaigenyelheto_afa = afa_ft
                afa_megjegyzes = "Tisztán elektromos (BEV): az ÁFA 100%-a visszaigényelhető!"
            else:
                visszaigenyelheto_afa = afa_ft * (ceges_uzleti_arany / 100.0)
                afa_megjegyzes = f"Útnyilvántartás ({ceges_uzleti_arany}%) alapján visszaigényelt ÁFA."
            finanszirozott_alap = brutto_ft - visszaigenyelheto_afa
        else:
            visszaigenyelheto_afa = 0
            afa_megjegyzes = "Magánszemélyként az ÁFA nem igényelhető vissza."
            finanszirozott_alap = brutto_ft

        onero_ft = finanszirozott_alap * (onero_szazalek / 100.0)
        maradvany_ft = finanszirozott_alap * (maradvany_szazalek / 100.0)
        hitelosszeg = finanszirozott_alap - onero_ft

        havi_kamat = (thm_kamat / 100.0) / 12.0
        if havi_kamat > 0:
            pv_maradvany = maradvany_ft / ((1 + havi_kamat) ** futamido_ho)
            torlesztendo_toke = hitelosszeg - pv_maradvany
            havi_torleszto = torlesztendo_toke * (havi_kamat * ((1 + havi_kamat) ** futamido_ho)) / (((1 + havi_kamat) ** futamido_ho) - 1)
        else:
            havi_torleszto = (hitelosszeg - maradvany_ft) / futamido_ho

        osszes_visszafizetett = onero_ft + (havi_torleszto * futamido_ho) + maradvany_ft
        osszes_kamat = osszes_visszafizetett - finanszirozott_alap

        st.markdown("### 💳 Finanszírozási összefoglaló")
        m1, m2, m3 = st.columns(3)
        m1.metric("Havi nettó törlesztő", f"{havi_torleszto/1000:,.0f} ezer Ft / hó")
        m2.metric("Kezdő önerő", f"{onero_ft/1_000_000:,.2f} M Ft")
        m3.metric("Maradványérték", f"{maradvany_ft/1_000_000:,.2f} M Ft")

        m4, m5, m6 = st.columns(3)
        m4.metric("Visszaigényelt ÁFA előny", f"{visszaigenyelheto_afa/1_000_000:,.2f} M Ft")
        m5.metric("Teljes kamatköltség", f"{osszes_kamat/1_000_000:,.2f} M Ft")
        m6.metric("Valós tőke + kamat teher", f"{osszes_visszafizetett/1_000_000:,.2f} M Ft")

        st.info(f"**Adózási megjegyzés:** {afa_megjegyzes}")

# ------------------------------------------
# TAB 3: TELJES ÉVES FENNTARTÁS & PÁRBAJ
# ------------------------------------------
with tab3:
    st.subheader("🧾 Valós Éves Fenntartási Költség & Két Autó Összehasonlítása")
    st.markdown("Add meg a használati szokásaidat, és hasonlíts össze **két konkrét autót** egymás mellett (pl. a családi flottátokat)!")

    p1, p2, p3, p4 = st.columns(4)
    eves_km = p1.number_input("Éves futásteljesítmény (km):", 5000, 100000, 20000, step=2500)
    uzemanyag_ar = p2.number_input("Benzin / Dízel ár (Ft/liter):", 450, 900, 610, step=10)
    aram_ar_otthon = p3.number_input("Otthoni áram ár (Ft/kWh):", 35, 150, 70, step=5)
    aram_ar_utcai = p4.number_input("Utcai villámtöltő ár (Ft/kWh):", 150, 400, 240, step=10)

    def becsult_fogyasztas_es_ado(modell_nev, vetelar_mft):
        if any(x in modell_nev for x in ["Tesla", "ID.3", "Born", "EX30", "MG4", "BYD Atto", "Electric"]):
            hajtas = "Tisztán elektromos (BEV)"
            fogy_l = 0.0
            fogy_kwh = 17.5
            cegautoado_ho = 0
        elif any(x in modell_nev for x in ["PHEV", "Plug-in", "25e", "30e", "330e", "530e", "50e", "T8", "450h+", "DM-i", "Across"]):
            hajtas = "Plug-in Hybrid (PHEV)"
            fogy_l = 3.2
            fogy_kwh = 11.0
            cegautoado_ho = 22000
        elif "Hybrid" in modell_nev or "e:HEV" in modell_nev or "300h" in modell_nev or "350h" in modell_nev or "e-Power" in modell_nev:
            hajtas = "Öntöltő Hybrid (HEV)"
            fogy_l = 5.4
            fogy_kwh = 0.0
            cegautoado_ho = 28000
        else:
            hajtas = "Benzin / Dízel (ICE)"
            fogy_l = 7.2 if vetelar_mft < 25 else 9.8
            fogy_kwh = 0.0
            cegautoado_ho = 32000 if vetelar_mft < 25 else 54000
        return hajtas, fogy_l, fogy_kwh, cegautoado_ho

    col_a, col_b = st.columns(2)

    def auto_kartya(oszlop, cim, alap_index):
        with oszlop:
            st.markdown(f"### {cim}")
            m_nev = st.selectbox("Modell:", df_all["Modell"].tolist(), index=alap_index, key=f"select_{cim}")
            s = df_all[df_all["Modell"] == m_nev].iloc[0]

            hajtas, fogy_l, fogy_kwh, cegautoado_ho = becsult_fogyasztas_es_ado(m_nev, s["Uj_ar"])
            st.caption(f"Érzékelt hajtáslánc: **{hajtas}** | Státusz: **{s['Statusz']}/10**")

            c1, c2 = st.columns(2)
            l_100 = c1.number_input("Átlagfogyasztás (liter/100 km):", 0.0, 25.0, fogy_l, step=0.2, key=f"l_{cim}_{m_nev}")
            kwh_100 = c2.number_input("Áramfogyasztás (kWh/100 km):", 0.0, 35.0, fogy_kwh, step=0.5, key=f"kwh_{cim}_{m_nev}")

            otthoni_arany = st.slider("Otthoni töltés aránya (%):", 0, 100, 80, step=10, key=f"ott_{cim}_{m_nev}") if kwh_100 > 0 else 100
            casco_kgfb_ev = st.number_input("Éves CASCO + KGFB (ezer Ft):", 80, 2500, int(s["Uj_ar"] * 22), step=20, key=f"bizt_{cim}_{m_nev}")
            ado_gumi_ev = st.number_input("Éves adók + gumi amortizáció (ezer Ft):", 50, 1500, int((cegautoado_ho * 12 / 1000) + 120), step=20, key=f"ado_{cim}_{m_nev}")

            eves_uzemanyag_eft = ((eves_km / 100.0) * l_100 * uzemanyag_ar) / 1000.0
            atlag_aram_ar = (aram_ar_otthon * (otthoni_arany / 100.0)) + (aram_ar_utcai * (1 - otthoni_arany / 100.0))
            eves_aram_eft = ((eves_km / 100.0) * kwh_100 * atlag_aram_ar) / 1000.0

            eves_ertekvesztes_eft = ((s["Uj_ar"] - s["Ertek_10ev"]) / 10.0) * 1000.0
            eves_szerviz_eft = (s["Szerviz_10ev"] / 10.0) * 1000.0

            osszes_eves_eft = eves_uzemanyag_eft + eves_aram_eft + casco_kgfb_ev + ado_gumi_ev + eves_ertekvesztes_eft + eves_szerviz_eft
            havi_teljes_eft = osszes_eves_eft / 12.0
            km_koltseg_ft = (osszes_eves_eft * 1000.0) / eves_km

            st.success(
                f"**Teljes valós fenntartási költség:**\n"
                f"- **Évente:** {osszes_eves_eft:,.0f} ezer Ft ({osszes_eves_eft/1000:,.2f} M Ft)\n"
                f"- **Havonta:** **{havi_teljes_eft:,.0f} ezer Ft / hó**\n"
                f"- **1 km valós költsége:** **{km_koltseg_ft:,.0f} Ft / km**"
            )
            with st.expander("Részletes éves bontás (ezer Ft/év)"):
                st.write(f"- Értékvesztés (10 éves átlag): **{eves_ertekvesztes_eft:,.0f} eFt**")
                st.write(f"- Szerviz és javítás: **{eves_szerviz_eft:,.0f} eFt**")
                st.write(f"- Üzemanyag + Áram: **{(eves_uzemanyag_eft + eves_aram_eft):,.0f} eFt**")
                st.write(f"- CASCO + KGFB: **{casco_kgfb_ev:,.0f} eFt**")
                st.write(f"- Adók + Gumiabroncs: **{ado_gumi_ev:,.0f} eFt**")

    modellek = df_all["Modell"].tolist()
    idx1 = next((i for i, m in enumerate(modellek) if "Mondeo" in m), 0)
    idx2 = next((i for i, m in enumerate(modellek) if "PHEV" in m and "X1" in m), min(1, len(modellek)-1))

    auto_kartya(col_a, "🅰️ 1. Autó (pl. Saját / Jelenlegi)", idx1)
    auto_kartya(col_b, "🅱️ 2. Autó (pl. Feleség / Kiszemelt)", idx2)

