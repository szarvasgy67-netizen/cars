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
# TAB 3: TELJES ÉVES FENNTARTÁS & PÁRBAJ (VALÓS ADATOKKAL)
# ------------------------------------------
with tab3:
    st.subheader("🧾 Valós Éves Fenntartási Költség & Két Autó Összehasonlítása")
    st.markdown("Írd be a **saját valós adataidat** (fedélzeti számítógépes fogyasztás, biztosítás, adók), sablonbecslések nélkül!")

    p1, p2, p3, p4 = st.columns(4)
    eves_km = p1.number_input("Éves futásteljesítmény (km):", 1000, 150000, 20000, step=1000)
    uzemanyag_ar = p2.number_input("Üzemanyagár (Ft/liter):", 400, 1000, 610, step=10)
    aram_ar_otthon = p3.number_input("Otthoni áramár (Ft/kWh):", 30, 200, 70, step=5)
    aram_ar_utcai = p4.number_input("Utcai töltőár (Ft/kWh):", 100, 450, 240, step=10)

    col_a, col_b = st.columns(2)

    def auto_kartya(oszlop, cim, alap_index):
        with oszlop:
            st.markdown(f"### {cim}")
            m_nev = st.selectbox("Modell kiválasztása:", df_all["Modell"].tolist(), index=alap_index, key=f"select_{cim}")
            s = df_all[df_all["Modell"] == m_nev].iloc[0]

            vetel_kor = st.radio(
                "Vásárláskori életkor:",
                ["Újonnan (0 évesen)", "1,5–2 évesen", "5 évesen"],
                horizontal=True,
                key=f"kor_{cim}"
            )

            st.caption(f"Kategória: **{s['Kategoria']}** | Státusz: **{s['Statusz']}/10**")

            c1, c2 = st.columns(2)
            l_100 = c1.number_input("Valós benzinfogyasztás (l/100 km):", 0.0, 30.0, 0.0, step=0.1, key=f"l_{cim}")
            kwh_100 = c2.number_input("Valós áramfogyasztás (kWh/100 km):", 0.0, 40.0, 0.0, step=0.5, key=f"kwh_{cim}")

            otthoni_arany = st.slider("Otthoni töltés aránya (%):", 0, 100, 80, step=5, key=f"ott_{cim}") if kwh_100 > 0 else 100

            c3, c4 = st.columns(2)
            casco_kgfb_ev = c3.number_input("Éves CASCO + KGFB (ezer Ft):", 0, 3000, 0, step=10, key=f"bizt_{cim}")
            ado_gumi_szerviz_ev = c4.number_input("Éves adó + szerviz + gumi (ezer Ft):", 0, 3000, 0, step=10, key=f"ado_{cim}")

            # Értékvesztés számítása az adatbázis alapján
            if vetel_kor == "Újonnan (0 évesen)":
                eves_ertekvesztes_eft = ((s["Uj_ar"] - s["Ertek_10ev"]) / 10.0) * 1000.0
            elif vetel_kor == "1,5–2 évesen":
                vetel_2ev = s["Uj_ar"] * 0.78
                eves_ertekvesztes_eft = ((vetel_2ev - s["Ertek_10ev"]) / 8.5) * 1000.0
            else:
                eves_ertekvesztes_eft = ((s["Ertek_5ev"] - s["Ertek_10ev"]) / 5.0) * 1000.0

            eves_uzemanyag_eft = ((eves_km / 100.0) * l_100 * uzemanyag_ar) / 1000.0
            atlag_aram_ar = (aram_ar_otthon * (otthoni_arany / 100.0)) + (aram_ar_utcai * (1 - otthoni_arany / 100.0))
            eves_aram_eft = ((eves_km / 100.0) * kwh_100 * atlag_aram_ar) / 1000.0

            osszes_eves_eft = eves_uzemanyag_eft + eves_aram_eft + casco_kgfb_ev + ado_gumi_szerviz_ev + eves_ertekvesztes_eft
            havi_teljes_eft = osszes_eves_eft / 12.0
            km_koltseg_ft = (osszes_eves_eft * 1000.0) / eves_km

            st.success(
                f"**Teljes valós fenntartási költség:**\n"
                f"- **Évente:** {osszes_eves_eft:,.0f} ezer Ft ({osszes_eves_eft/1000:,.2f} M Ft)\n"
                f"- **Havonta:** **{havi_teljes_eft:,.0f} ezer Ft / hó**\n"
                f"- **1 km valós költsége:** **{km_koltseg_ft:,.0f} Ft / km**"
            )
            with st.expander("Részletes éves bontás (ezer Ft/év)"):
                st.write(f"- Becsült éves értékvesztés: **{eves_ertekvesztes_eft:,.0f} eFt**")
                st.write(f"- Üzemanyag + Áram: **{(eves_uzemanyag_eft + eves_aram_eft):,.0f} eFt**")
                st.write(f"- CASCO + KGFB: **{casco_kgfb_ev:,.0f} eFt**")
                st.write(f"- Adó + Szerviz + Gumi: **{ado_gumi_szerviz_ev:,.0f} eFt**")

    modellek = df_all["Modell"].tolist()
    idx1 = next((i for i, m in enumerate(modellek) if "Mondeo" in m), 0)
    idx2 = next((i for i, m in enumerate(modellek) if "PHEV" in m and "X1" in m), min(1, len(modellek)-1))

    auto_kartya(col_a, "🅰️ 1. Autó (pl. Saját / Jelenlegi)", idx1)
    auto_kartya(col_b, "🅱️ 2. Autó (pl. Feleség / Kiszemelt)", idx2)

    # --- EXPORT / LETÖLTÉS GOMBOK (CSV + PDF) ---
    st.markdown("---")
    st.subheader("📥 Összehasonlító riport letöltése")

    def riport_sor(cim, alap_index):
        m_nev = st.session_state.get(f"select_{cim}", modellek[alap_index])
        s = df_all[df_all["Modell"] == m_nev].iloc[0]
        vetel_kor = st.session_state.get(f"kor_{cim}", "Újonnan (0 évesen)")
        l_100 = st.session_state.get(f"l_{cim}", 0.0)
        kwh_100 = st.session_state.get(f"kwh_{cim}", 0.0)
        otthoni_arany = st.session_state.get(f"ott_{cim}", 80) if kwh_100 > 0 else 100
        casco_kgfb_ev = st.session_state.get(f"bizt_{cim}", 0)
        ado_gumi_szerviz_ev = st.session_state.get(f"ado_{cim}", 0)

        if vetel_kor == "Újonnan (0 évesen)":
            eves_ertekvesztes_eft = ((s["Uj_ar"] - s["Ertek_10ev"]) / 10.0) * 1000.0
        elif vetel_kor == "1,5–2 évesen":
            eves_ertekvesztes_eft = (((s["Uj_ar"] * 0.78) - s["Ertek_10ev"]) / 8.5) * 1000.0
        else:
            eves_ertekvesztes_eft = ((s["Ertek_5ev"] - s["Ertek_10ev"]) / 5.0) * 1000.0

        eves_uzemanyag_eft = ((eves_km / 100.0) * l_100 * uzemanyag_ar) / 1000.0
        atlag_aram_ar = (aram_ar_otthon * (otthoni_arany / 100.0)) + (aram_ar_utcai * (1 - otthoni_arany / 100.0))
        eves_aram_eft = ((eves_km / 100.0) * kwh_100 * atlag_aram_ar) / 1000.0
        osszes_eves_eft = eves_uzemanyag_eft + eves_aram_eft + casco_kgfb_ev + ado_gumi_szerviz_ev + eves_ertekvesztes_eft

        return {
            "Szerep": cim,
            "Modell": m_nev,
            "Kategória": s["Kategoria"],
            "Státusz (1-10)": s["Statusz"],
            "Vásárlási mód": vetel_kor,
            "Éves futás (km)": eves_km,
            "Éves értékvesztés (eFt)": round(eves_ertekvesztes_eft, 1),
            "Éves üzemanyag + áram (eFt)": round(eves_uzemanyag_eft + eves_aram_eft, 1),
            "Éves CASCO + KGFB (eFt)": casco_kgfb_ev,
            "Éves adó + szerviz + gumi (eFt)": ado_gumi_szerviz_ev,
            "Teljes éves költség (eFt)": round(osszes_eves_eft, 1),
            "Teljes havi költség (eFt)": round(osszes_eves_eft / 12.0, 1),
            "1 km valós költsége (Ft)": round((osszes_eves_eft * 1000.0) / eves_km, 0),
            "Jellemző típushibák": s["Tipushibak"]
        }

    r1 = riport_sor("🅰️ 1. Autó (pl. Saját / Jelenlegi)", idx1)
    r2 = riport_sor("🅱️ 2. Autó (pl. Feleség / Kiszemelt)", idx2)
    riport_df = pd.DataFrame([r1, r2])

    from fpdf import FPDF
    def ekezet_tiszta(szoveg):
        csere = {"ő": "o", "Ő": "O", "ű": "u", "Ű": "U", "🅰️": "[1]", "🅱️": "[2]"}
        for k, v in csere.items():
            szoveg = str(szoveg).replace(k, v)
        return szoveg.encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, ekezet_tiszta("Auto Koltseg, Ertekvesztes es Statusz Riport"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, ekezet_tiszta(f"Eves futasteljesitmeny: {eves_km:,} km | Uzemanyag: {uzemanyag_ar} Ft/l"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    for r in [r1, r2]:
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_x(pdf.l_margin)
        pdf.cell(0, 9, ekezet_tiszta(f"{r['Szerep']}: {r['Modell']}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        sorok = [
            f"Kategoria: {r['Kategória']} | Statusz: {r['Státusz (1-10)']}/10 | Vasarlas: {r['Vásárlási mód']}",
            f"Eves ertekvesztes: {r['Éves értékvesztés (eFt)']} eFt | Uzemanyag+Aram: {r['Éves üzemanyag + áram (eFt)']} eFt",
            f"CASCO+KGFB: {r['Éves CASCO + KGFB (eFt)']} eFt | Ado+Szerviz+Gumi: {r['Éves adó + szerviz + gumi (eFt)']} eFt",
            f"OSSZES EVES KOLTSEG: {r['Teljes éves költség (eFt)']} eFt ({r['Teljes havi költség (eFt)']} eFt / ho | {r['1 km valós költsége (Ft)']:.0f} Ft/km)",
            f"Jellemzo tipushibak: {r['Jellemző típushibák']}"
        ]
        for s_txt in sorok:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(0, 6, ekezet_tiszta(s_txt), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

    pdf_bytes = bytes(pdf.output())
    csv_export = riport_df.to_csv(index=False, sep=";").encode("utf-8-sig")

    b1, b2 = st.columns(2)
    b1.download_button(
        label="⬇️ Letöltés Excel / CSV formátumban",
        data=csv_export,
        file_name="auto_koltseg_parbaj.csv",
        mime="text/csv"
    )
    b2.download_button(
        label="📄 Letöltés nyomtatható PDF riportként",
        data=pdf_bytes,
        file_name="auto_koltseg_parbaj.pdf",
        mime="application/pdf"
    )



