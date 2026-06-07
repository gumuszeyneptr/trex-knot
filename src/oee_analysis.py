import pandas as pd
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
from src.config import OUTPUT_DIR
from src.data_loader import load_oee_summary, load_stoppage

def parse_json_field(val, key):
    """JSON sütunundan belirli bir key'i çıkar."""
    try:
        d = json.loads(val)
        return float(d[key]) if d[key] is not None else None
    except:
        return None

def oee_genel_bakis(df):
    df = df[df["level"] == 1].copy()

    # Eksi değerleri önlemek için .clip() eklendi
    df["A_val"] = df["availability"].apply(lambda x: parse_json_field(x, "A")).clip(lower=0.0, upper=1.0)
    df["P_val"] = df["performance"].apply(lambda x: parse_json_field(x, "P")).clip(lower=0.0, upper=1.0)
    df["Q_val"] = df["quality"].apply(lambda x: parse_json_field(x, "Q")).clip(lower=0.0, upper=1.0)
    
    # Ham OEE sütununda da eksi varsa düzelt
    if "oee" in df.columns:
        df["oee"] = df["oee"].clip(lower=0.0, upper=1.0)

    ozet = df.groupby("unit_uid").agg(
        OEE        =("oee",   "mean"),
        Kullanilabilirlik=("A_val", "mean"),
        Performans =("P_val", "mean"),
        Kalite     =("Q_val", "mean"),
    ).round(3).sort_values("OEE")

    print("\n📊 Makine Bazında Ortalama OEE:\n")
    print(ozet.to_string())
    return ozet

def oee_grafik(ozet):
    fig, ax = plt.subplots(figsize=(12, 6))
    ozet["OEE"].plot(kind="barh", ax=ax, color="steelblue")
    ax.axvline(x=0.85, color="red", linestyle="--", label="Hedef %85")
    ax.set_title("Makine Bazında Ortalama OEE")
    ax.set_xlabel("OEE")
    ax.legend()
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "oee_genel.png")
    plt.savefig(path)
    print(f"\n💾 Grafik kaydedildi: {path}")

def plansiz_duruslar(df_stop):
    plansiz = df_stop[df_stop["is_planned"] == "f"].copy()
    ozet = plansiz.groupby("unit_uid")["duration_minutes"].sum().sort_values(ascending=False)
    print("\n🔴 Makine Bazında Toplam Plansız Duruş (dakika):\n")
    print(ozet.round(1).to_string())
    return ozet

def plansiz_grafik(ozet):
    if ozet.empty:
        print("⚠️ Plansız duruş verisi bulunamadı, grafik atlanıyor.")
        return
    fig, ax = plt.subplots(figsize=(12, 6))
    ozet.plot(kind="barh", ax=ax, color="tomato")
    ax.set_title("Makine Bazında Toplam Plansız Duruş")
    ax.set_xlabel("Dakika")
    plt.tight_layout()
    path = os.path.join(OUTPUT_DIR, "plansiz_durus.png")
    plt.savefig(path)
    print(f"💾 Grafik kaydedildi: {path}")

if __name__ == "__main__":
    df_oee  = load_oee_summary()
    df_stop = load_stoppage()
    ozet_oee  = oee_genel_bakis(df_oee)
    oee_grafik(ozet_oee)
    ozet_stop = plansiz_duruslar(df_stop)
    plansiz_grafik(ozet_stop)