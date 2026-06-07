import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY")) # Güvenlik için key'i .env'den alacak şekilde ayarladım

def analiz_et(soru: str, baglam: str) -> str:
    """
    Groq Llama3 ile makine verisi analizi.
    soru: kullanıcının sorusu
    baglam: OEE, duruş, anomali verileri
    """
    sistem_prompt = """Sen trexCloud endüstriyel OEE ve kestirimci bakım uzmanısın.
CNC ve lazer kesim makineleri hakkında Türkçe, kısa ve net analizler yaparsın.
Verilen verilere göre somut öneriler sunarsın. Teknik ama anlaşılır konuş.
Her cevabı 3-5 cümleyle sınırla."""

    mesaj = f"""Makine verisi:
{baglam}

Soru: {soru}"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": sistem_prompt},
                {"role": "user",   "content": mesaj},
            ],
            max_tokens=300,
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Agent hatası: {e}"

def oee_analiz(makine_uid: str, oee: float, kullanilabilirlik: float,
               performans: float, plansiz_saat: float) -> str:
    baglam = f"""
Makine: {makine_uid[:16]}
OEE: %{oee*100:.1f}
Kullanılabilirlik: %{kullanilabilirlik*100:.1f}
Performans: %{performans*100:.1f}
Plansız Duruş: {plansiz_saat:.0f} saat
"""
    return analiz_et("Bu makinenin en kritik sorunu nedir ve ne yapılmalı?", baglam)

def anomali_analiz(alarm_sayisi: int, ort_skor: float, makine: str) -> str:
    baglam = f"""
Makine: {makine[:16]}
Riemann Erken Uyarı Sistemi tespitleri:
- Alarm sayısı: {alarm_sayisi}
- Ortalama uyarı skoru: {ort_skor:.1f}/100
- Yöntem: SPD Manifold + LWF Kovaryans + IsolationForest
"""
    return analiz_et(
        "Bu anomali tespitleri ne anlama geliyor? Operatöre ne yapmasını önerirsin?",
        baglam
    )

def whatif_analiz(kazanilan_saat: float, finansal_etki: float, azaltma: float) -> str:
    baglam = f"""
What-If Simülasyonu Sonuçları:
- Plansız duruş azaltma oranı: %{azaltma*100:.0f}
- Kazanılan üretim süresi: {kazanilan_saat:,.0f} saat
- Tahmini finansal etki: {finansal_etki:,.0f} TL
"""
    return analiz_et(
        "Bu tasarrufu sağlamak için hangi 3 adımı öncelikli olarak atmalıyız?",
        baglam
    )

def knot_agent(soru: str, baglam: str) -> str:
    """Genel amaçlı agent — dashboard'dan her türlü soru için."""
    return analiz_et(soru, baglam)
