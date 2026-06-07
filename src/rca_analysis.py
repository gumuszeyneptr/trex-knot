
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def pareto_ciz(df_alert, makine_uid=None):
    """
    Belirli bir makine veya tüm fabrika için alarm türlerine göre Pareto şeması çizer.
    """
    if makine_uid:
        df = df_alert[df_alert["unit_uid"] == makine_uid].copy()
    else:
        df = df_alert.copy()

    # Alert datasındaki mesaj/isim sütununu bul
    kategori_sutunu = "name" if "name" in df.columns else df.columns[1]

    # Alarmları say ve büyükten küçüğe sırala
    ozet = df[kategori_sutunu].value_counts().reset_index()
    ozet.columns = ["Alarm_Turu", "Frekans"]
    
    # Kümülatif yüzde hesaplama (80/20 kuralı için)
    ozet["Kümülatif_Yüzde"] = ozet["Frekans"].cumsum() / ozet["Frekans"].sum() * 100

    # Pareto Grafiği (Çift Eksenli)
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Çubuk Grafik (Frekans)
    fig.add_trace(
        go.Bar(x=ozet["Alarm_Turu"], y=ozet["Frekans"], name="Frekans", marker_color="steelblue"),
        secondary_y=False,
    )

    # Çizgi Grafik (Kümülatif Yüzde)
    fig.add_trace(
        go.Scatter(x=ozet["Alarm_Turu"], y=ozet["Kümülatif_Yüzde"], name="Kümülatif %", 
                   mode="lines+markers", line=dict(color="red", width=3)),
        secondary_y=True,
    )

    fig.update_layout(
        title_text=f"Kök Neden Analizi (Pareto) - {'Tüm Fabrika' if not makine_uid else makine_uid[:12]}",
        xaxis_title="Alarm / Arıza Türü",
        hovermode="x unified"
    )
    fig.update_yaxes(title_text="Olay Sayısı (Frekans)", secondary_y=False)
    fig.update_yaxes(title_text="Kümülatif Yüzde (%)", range=[0, 105], secondary_y=True)

    return fig, ozet