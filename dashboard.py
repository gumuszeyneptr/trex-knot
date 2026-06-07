import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json, sys, os, time
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, os.path.dirname(__file__))
from src.config import FILES
from src.riemann_detector import RiemannEarlyWarning, simulate_sensor_from_stoppage
from src.agent import knot_agent, oee_analiz, whatif_analiz, anomali_analiz

st.set_page_config(page_title="KNOT", page_icon="🔗", layout="wide")

@st.cache_data
def load_data():
    oee = pd.read_csv(FILES["oee_summary"])
    oee["trans_date"] = pd.to_datetime(oee["trans_date"])
    stop = pd.read_csv(FILES["stoppage_slice"], low_memory=False)
    stop["started_on"] = pd.to_datetime(stop["started_on"], errors="coerce")
    stop["duration_minutes"] = stop["duration_milliseconds"] / 60000
    return oee, stop

def parse_json(val, key):
    try:
        d = json.loads(val)
        v = d.get(key)
        return float(v) if v is not None else None
    except:
        return None

oee_df, stop_df = load_data()

# EKSI DEGERLERI FIXLEYEN KISIM BURASI (.clip(lower=0.0, upper=1.0) eklendi)
oee_df["A_val"] = oee_df["availability"].apply(lambda x: parse_json(x, "A")).clip(lower=0.0, upper=1.0)
oee_df["P_val"] = oee_df["performance"].apply(lambda x: parse_json(x, "P")).clip(lower=0.0, upper=1.0)
oee_df["Q_val"] = oee_df["quality"].apply(lambda x: parse_json(x, "Q")).clip(lower=0.0, upper=1.0)
oee_df["oee"] = oee_df["oee"].clip(lower=0.0, upper=1.0)

makine_df = oee_df[oee_df["level"] == 1].copy()

st.sidebar.title("KNOT")
st.sidebar.caption("Kestirimci Bakim ve OEE Analiz Sistemi")
st.sidebar.markdown("---")
auto_refresh = st.sidebar.toggle("🔄 Otomatik Yenile", value=False)
refresh_rate = st.sidebar.slider("Yenileme (sn)", 10, 120, 30) if auto_refresh else 30
sayfa = st.sidebar.radio("Sayfa", [
    "Genel Bakis",
    "Durus Analizi",
    "What-If",
    "KNOT Erken Uyari",
    "3D Manifold",
    "AI Agent",
])

if sayfa == "Genel Bakis":
    st.title("OEE Genel Bakis")
    ozet = makine_df.groupby("unit_uid").agg(
        OEE=("oee","mean"),
        Kullanilabilirlik=("A_val","mean"),
        Performans=("P_val","mean"),
    ).round(3).reset_index()
    ozet["Makine"] = ozet["unit_uid"].str[:8] + "..."
    c1,c2,c3 = st.columns(3)
    c1.metric("Ort. OEE", f"{ozet['OEE'].mean():.1%}")
    c2.metric("Ort. Kullanilabilirlik", f"{ozet['Kullanilabilirlik'].mean():.1%}")
    c3.metric("Makine Sayisi", f"{len(ozet)}")
    fig = px.bar(ozet.sort_values("OEE"), x="OEE", y="Makine",
                 orientation="h", color="OEE", color_continuous_scale="RdYlGn",
                 title="Makine Bazinda OEE")
    fig.add_vline(x=0.85, line_dash="dash", line_color="red", annotation_text="Hedef %85")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(ozet.drop("unit_uid",axis=1).set_index("Makine"), use_container_width=True)

elif sayfa == "Durus Analizi":
    st.title("Durus Analizi")
    plansiz = stop_df[stop_df["is_planned"]=="f"].copy()
    c1,c2,c3 = st.columns(3)
    c1.metric("Toplam Durus", f"{len(stop_df):,}")
    c2.metric("Plansiz Durus", f"{len(plansiz):,}")
    c3.metric("Toplam Sure", f"{plansiz['duration_minutes'].sum()/60:.0f} saat")
    ozet_p = plansiz.groupby("unit_uid")["duration_minutes"].sum().reset_index()
    ozet_p["Makine"] = ozet_p["unit_uid"].str[:8]+"..."
    fig = px.bar(ozet_p.sort_values("duration_minutes"), x="duration_minutes", y="Makine",
                 orientation="h", color="duration_minutes", color_continuous_scale="Reds",
                 title="Makine Bazinda Plansiz Durus (dakika)")
    st.plotly_chart(fig, use_container_width=True)
    plansiz["ay"] = plansiz["started_on"].dt.to_period("M").astype(str)
    zaman = plansiz.groupby("ay")["duration_minutes"].sum().reset_index()
    fig2 = px.line(zaman, x="ay", y="duration_minutes", title="Aylik Trend", markers=True)
    st.plotly_chart(fig2, use_container_width=True)

elif sayfa == "What-If":
    st.title("What-If Simulasyonu")
    azaltma = st.slider("Plansiz Durus Azaltma Orani (%)", 10, 90, 50) / 100
    maliyet = st.number_input("Makine Saati Maliyeti (TL)", 100, 5000, 500, 50)
    plansiz = stop_df[stop_df["is_planned"]=="f"].copy()
    ozet = plansiz.groupby("unit_uid")["duration_minutes"].sum().reset_index()
    ozet["Makine"] = ozet["unit_uid"].str[:8]+"..."
    ozet["Simule"] = ozet["duration_minutes"] * (1 - azaltma)
    ozet["Kazanilan_saat"] = (ozet["duration_minutes"] - ozet["Simule"]) / 60
    toplam = ozet["Kazanilan_saat"].sum()

    mevcut_A = makine_df["A_val"].mean()
    mevcut_P = makine_df["P_val"].mean()
    mevcut_oee = makine_df["oee"].mean()
    toplam_plansiz_dk = plansiz["duration_minutes"].sum()
    kazanilan_dk = toplam * 60
    delta_A = (kazanilan_dk / max(toplam_plansiz_dk, 1)) * (1 - mevcut_A)
    simule_A = min(mevcut_A + delta_A, 1.0)
    simule_oee = simule_A * mevcut_P * 1.0
    delta_oee = simule_oee - mevcut_oee

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Kazanilan Sure", f"{toplam:,.0f} saat")
    c2.metric("Finansal Etki", f"{toplam*maliyet:,.0f} TL")
    c3.metric("Azaltma", f"%{azaltma*100:.0f}")
    c4.metric("OEE Artisi (Tahmini)", f"+{delta_oee:.1%}")

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Mevcut", x=ozet["Makine"], y=ozet["duration_minutes"], marker_color="tomato"))
    fig.add_trace(go.Bar(name="Simulasyon", x=ozet["Makine"], y=ozet["Simule"], marker_color="steelblue"))
    fig.update_layout(barmode="group", title="Mevcut vs Simulasyon")
    st.plotly_chart(fig, use_container_width=True)

elif sayfa == "KNOT Erken Uyari":
    st.title("KNOT Erken Uyari Sistemi")
    makineler = stop_df["unit_uid"].unique()
    secilen = st.selectbox("Makine Sec", makineler, format_func=lambda x: x[:20]+"...")
    c1,c2,c3 = st.columns(3)
    n_points = c1.slider("Simulasyon Noktasi", 200, 1000, 500, 50)
    window_size = c2.slider("Pencere Boyutu", 5, 30, 10, 1)
    uyari_pencere = c3.slider("Uyari Penceresi (dk)", 5, 60, 15, 5)

    if st.button("KNOT Analizini Baslat", type="primary"):
        with st.spinner("Hesaplaniyor..."):
            sensor_cols = ["Sicaklik","Basinc","X_Eksen","Motor_Akimi"]
            df_sim = simulate_sensor_from_stoppage(stop_df, secilen, n_points)
            split = int(len(df_sim)*0.70)
            model = RiemannEarlyWarning(window_size=window_size, stride=max(1,window_size//2))
            model.fit_baseline(df_sim.iloc[:split], sensor_cols)
            sonuclar = model.predict(df_sim.iloc[split:])
        alarm_sayisi = int(sonuclar["Alarm"].sum())
        ort_skor = sonuclar["Erken_Uyari_Skoru"].mean()
        c1,c2,c3 = st.columns(3)
        c1.metric("Toplam Pencere", len(sonuclar))
        c2.metric("Alarm Sayisi", alarm_sayisi)
        c3.metric("Ort. Uyari Skoru", f"{ort_skor:.1f}/100")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=sonuclar["Pencere_ID"], y=sonuclar["Erken_Uyari_Skoru"],
                                 mode="lines+markers", name="Uyari Skoru",
                                 line=dict(color="orange", width=2)))
        alarmlar = sonuclar[sonuclar["Alarm"]]
        fig.add_trace(go.Scatter(x=alarmlar["Pencere_ID"], y=alarmlar["Erken_Uyari_Skoru"],
                                 mode="markers", name="Alarm",
                                 marker=dict(color="red", size=12, symbol="x")))
        fig.add_hline(y=50, line_dash="dash", line_color="red", annotation_text="Alarm Esigi")
        fig.update_layout(title=f"KNOT Geodezik Sapma", yaxis=dict(range=[0,100]))
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(sonuclar, use_container_width=True)

elif sayfa == "3D Manifold":
    st.title("3D SPD Manifold")
    makineler = stop_df["unit_uid"].unique()
    secilen = st.selectbox("Makine Sec", makineler, format_func=lambda x: x[:20]+"...")
    n_points = st.slider("Nokta Sayisi", 100, 500, 300, 50)
    if st.button("3D Manifold Ciz", type="primary"):
        with st.spinner("Hesaplaniyor..."):
            sensor_cols = ["Sicaklik","Basinc","X_Eksen","Motor_Akimi"]
            df_sim = simulate_sensor_from_stoppage(stop_df, secilen, n_points)
            window = 10
            feats, labels = [], []
            for i in range(0, len(df_sim)-window, 5):
                w = df_sim[sensor_cols].iloc[i:i+window].values
                cov = np.cov(w.T)
                feats.append([cov[0,0], cov[1,1], cov[0,1]])
                labels.append("Anomali" if df_sim["is_anomali"].iloc[i+window//2] else "Normal")
            df_3d = pd.DataFrame(feats, columns=["Var_Sicaklik","Var_Basinc","Cov"])
            df_3d["Durum"] = labels
        fig = px.scatter_3d(df_3d, x="Var_Sicaklik", y="Var_Basinc", z="Cov",
                            color="Durum", color_discrete_map={"Normal":"royalblue","Anomali":"crimson"},
                            title="KNOT SPD Manifold", opacity=0.8)
        fig.update_traces(marker=dict(size=5))
        fig.update_layout(height=650)
        st.plotly_chart(fig, use_container_width=True)

elif sayfa == "AI Agent":
    st.title("KNOT AI Analiz Asistani")
    plansiz = stop_df[stop_df["is_planned"]=="f"].copy()
    top_makine = plansiz.groupby("unit_uid")["duration_minutes"].sum().idxmax()
    top_sure = plansiz.groupby("unit_uid")["duration_minutes"].sum().max() / 60
    ozet = makine_df.groupby("unit_uid").agg(OEE=("oee","mean"), A=("A_val","mean"), P=("P_val","mean")).round(3)
    st.info(f"En kritik makine: {top_makine[:20]}... — {top_sure:.0f} saat plansiz durus")
    st.markdown("---")
    st.subheader("Hizli Analiz")
    c1,c2,c3 = st.columns(3)
    if c1.button("En Kotu Makineyi Analiz Et"):
        with st.spinner("AI analiz ediyor..."):
            oee_val = float(ozet.loc[top_makine,"OEE"]) if top_makine in ozet.index else 0
            a_val = float(ozet.loc[top_makine,"A"]) if top_makine in ozet.index else 0
            p_val = float(ozet.loc[top_makine,"P"]) if top_makine in ozet.index else 0
            cevap = oee_analiz(top_makine, oee_val, a_val, p_val, top_sure)
        st.success(cevap)
    if c2.button("What-If Finansal Analiz"):
        with st.spinner("AI hesapliyor..."):
            toplam_saat = plansiz["duration_minutes"].sum() / 60 * 0.5
            cevap = whatif_analiz(toplam_saat, toplam_saat * 500, 0.5)
        st.success(cevap)
    if c3.button("Genel Durum Raporu"):
        with st.spinner("AI rapor yaziyor..."):
            baglam = f"Makine: {stop_df['unit_uid'].nunique()}, Plansiz durus: {len(plansiz):,} adet / {plansiz['duration_minutes'].sum()/60:.0f} saat, OEE: %{ozet['OEE'].mean()*100:.1f}, Kritik: {top_makine[:16]} ({top_sure:.0f} saat)"
            cevap = knot_agent("Bu fabrikanin genel durumunu degerlendir ve 3 oncelikli aksiyon oner.", baglam)
        st.success(cevap)
    st.markdown("---")
    st.subheader("Serbest Soru Sor")
    if "chat_gecmisi" not in st.session_state:
        st.session_state.chat_gecmisi = []
    for msg in st.session_state.chat_gecmisi:
        with st.chat_message(msg["rol"]):
            st.write(msg["icerik"])
    soru = st.chat_input("Sorunuzu yazin...")
    if soru:
        st.session_state.chat_gecmisi.append({"rol": "user", "icerik": soru})
        with st.chat_message("user"):
            st.write(soru)
        with st.chat_message("assistant"):
            with st.spinner("KNOT AI dusunuyor..."):
                baglam = f"Makine: {stop_df['unit_uid'].nunique()}, Plansiz: {plansiz['duration_minutes'].sum()/60:.0f} saat, OEE: %{ozet['OEE'].mean()*100:.1f}, Kritik: {top_makine[:16]} ({top_sure:.0f} saat)"
                cevap = knot_agent(soru, baglam)
            st.write(cevap)
            st.session_state.chat_gecmisi.append({"rol": "assistant", "icerik": cevap})

if auto_refresh:
    time.sleep(refresh_rate)
    st.rerun()