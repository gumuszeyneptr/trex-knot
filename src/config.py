import os

# Proje kök dizini
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Veri klasörü
DATA_DIR = os.path.join(BASE_DIR, "data")

# Çıktı klasörü
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

# Veri dosyaları
FILES = {
    "oee_summary":    os.path.join(DATA_DIR, "trex_mes_oee_summary.csv"),
    "stoppage_slice": os.path.join(DATA_DIR, "trex_mes_stoppage_slice.csv"),
    "counter_slice":  os.path.join(DATA_DIR, "trex_mes_counter_slice.csv"),
    "workorder":      os.path.join(DATA_DIR, "trex_mes_workorder.csv"),
    "alert":          os.path.join(DATA_DIR, "trex_mes_alert.csv"),
    "device":         os.path.join(DATA_DIR, "trex_mes_device.csv"),
    "unit":           os.path.join(DATA_DIR, "trex_mes_unit.csv"),
}

# Analiz parametreleri
WINDOW_MINUTES = 15        # RCA için arıza öncesi pencere
OEE_TARGET = 0.85          # Hedef OEE değeri
CONTAMINATION = 0.05       # Anomali oranı tahmini