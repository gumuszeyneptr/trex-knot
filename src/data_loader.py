import pandas as pd
from src.config import FILES

def load_oee_summary():
    df = pd.read_csv(FILES["oee_summary"])
    df["trans_date"] = pd.to_datetime(df["trans_date"])
    print(f"✅ OEE Summary: {df.shape[0]} satır | {df['unit_uid'].nunique()} makine")
    return df

def load_stoppage():
    df = pd.read_csv(FILES["stoppage_slice"], low_memory=False)
    df["started_on"] = pd.to_datetime(df["started_on"], errors="coerce")
    df["ended_on"]   = pd.to_datetime(df["ended_on"],   errors="coerce")
    df["duration_minutes"] = df["duration_milliseconds"] / 60000
    print(f"✅ Stoppage: {df.shape[0]} satır | Plansız: {(df['is_planned']=='False').sum()}")
    return df

def load_counter():
    df = pd.read_csv(FILES["counter_slice"], low_memory=False)
    df["slice_on"] = pd.to_datetime(df["slice_on"], errors="coerce")
    print(f"✅ Counter: {df.shape[0]} satır")
    return df

def load_workorder():
    df = pd.read_csv(FILES["workorder"], low_memory=False)
    print(f"✅ Workorder: {df.shape[0]} satır")
    return df

def load_alert():
    df = pd.read_csv(FILES["alert"], low_memory=False, encoding="latin-1")
    print(f"✅ Alert: {df.shape[0]} satır")
    return df

def load_all():
    print("📦 Tüm tablolar yükleniyor...\n")
    return {
        "oee":       load_oee_summary(),
        "stoppage":  load_stoppage(),
        "counter":   load_counter(),
        "workorder": load_workorder(),
        "alert":     load_alert(),
    }