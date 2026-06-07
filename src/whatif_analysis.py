import pandas as pd
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
from src.config import OUTPUT_DIR
from src.data_loader import load_oee_summary, load_stoppage

def parse_availability_json(val):
    try:
        d = json.loads(val)
        return {
            "A":            d.get("A"),
            "WorkTotal":    d.get("WorkTotal"),
            "PlannedStop":  d.get("PlannedStop"),
            "UnPlannedStop":d.get("UnPlannedStop"),
        }
    except:
        return {"A": None, "WorkTotal": None, "PlannedStop": None, "UnPlannedStop": None}

def whatif_plansiz_azalt(df_stop, azaltma_orani=0.5):
    """
    W1 Senaryosu: Plansız duruşları %X azaltırsak OEE ne olur?
    azaltma_orani: 0.5 = %50 azaltma
    """
    print(f"\n{'='*60}")
    print(f"📊 WHAT-IF W1: Plansız Duruşları %{int(azaltma_orani*100)} Azalt")
    print(f"{'='*60}")

    plansiz = df_stop[df_stop["is_planned"] == "f"].copy()

    # Makine bazında mevcut durum
    baseline = plansiz.groupby("unit_uid")["duration_minutes"].sum()

    # Simülasyon: azaltma sonrası
    simule = baseline * (1 - azaltma_orani)

    # Kazanılan süre
    kazanilan = baseline - simule

    ozet = pd.DataFrame({
        "Mevcut_Durus_dk":  baseline.round(1),
        "Simule_Durus_dk":  simule.round(1),
        "Kazanilan_dk":     kazanilan.round(1),
        "Kazanilan_saat":   (kazanilan / 60).round(1),
    }).sort_values("Kazanilan_saat", ascending=False)

    print(ozet.to_string())

    # Finansal etki (varsayım: makine saati = 500 TL)
    saat_maliyeti = 500
    toplam_kazanc = ozet["Kazanilan_saat"].sum() * saat_maliyeti
    print(f"\n💰 Toplam Kazanılan Süre: {ozet['Kazanilan_saat'].sum():.0f} saat")
    print(f"💰 Tahmini Finansal Etki: {toplam_kazanc:,.0f} TL")
    print(f"   (Varsayım: {saat_maliyeti} TL/saat makine maliyeti)")

    return ozet

def whatif_grafik(ozet):
    fig, ax = plt.subplots(figsize=(12, 7))
    x = range(len(ozet))
    width = 0.35
    bars1 = ax.barh([i + width/2 for i in x], ozet["Mevcut_Durus_dk"],
                    width, label="Mevcut", color="tomato", alpha=0.8)
    bars2 = ax.barh([i - width/2 for i in x], ozet["Simule_Durus_dk"],
                    width, label="Simülasyon (%50 azaltma)", color="steelblue", alpha=0.8)
    ax.set_yticks(list(x))
    ax.set_yticklabels([uid[:12] for uid in ozet.index], fontsize=8)
    ax.set_xlabel("Dakika")
    ax.set_title("What-If W1: Plansız Duruş Azaltma Simülasyonu")
    ax.legend()
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "whatif_w1.png")
    plt.savefig(path)
    print(f"\n💾 Grafik kaydedildi: {path}")

if __name__ == "__main__":
    df_oee  = load_oee_summary()
    df_stop = load_stoppage()
    ozet = whatif_plansiz_azalt(df_stop, azaltma_orani=0.5)
    whatif_grafik(ozet)