"""
Döviz Kuru Takip Programi
Öğrenci Adi: Elif Bozkurt

"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import requests
import json
from datetime import datetime, timedelta
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os

DB_NAME = "doviz_kurlari.db"

def veritabani_olustur():
    # Veritabanını açıp tabloları kuruyoruz
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doviz_kurlari (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tarih TEXT,
            baz_para TEXT,
            hedef_para TEXT,
            kur REAL,
            UNIQUE(tarih, baz_para, hedef_para)
        )
    """)
    conn.commit()
    conn.close()

def veritabanindan_kur_getir(baslangic, bitis, baz, hedef):
    # Tablo adını 'doviz_kurlari' olarak düzelttik
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT tarih, kur FROM doviz_kurlari 
        WHERE baz_para = ? AND hedef_para = ? AND tarih BETWEEN ? AND ?
        ORDER BY tarih ASC
    """, (baz, hedef, baslangic, bitis))
    veriler = cursor.fetchall()
    conn.close()
    return veriler

def verileri_kaydet(tarih, baz_para, kurlar_sozlugu):
    # API'den gelen sözlük verilerini veritabanına döngüyle yazıyoruz
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    for hedef, kur in kurlar_sozlugu.items():
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO doviz_kurlari (tarih, baz_para, hedef_para, kur)
                VALUES (?, ?, ?, ?)
            """, (tarih, baz_para, hedef, kur))
        except:
            pass  # Hata çıkarsa program çökmesin diye geçiyoruz
    conn.commit()
    conn.close()



class DovizUygulamasi(tk.Tk):
    def __init__(self):
        super().__init__()
        
        self.title("Döviz Kuru Takip Sistemi")
        self.geometry("1000x650")
        self.configure(bg="#0d1117") # Koyu tema olsun istedim
        
        veritabani_olustur()
        
        # Para birimleri listesi
        self.para_birimleri = ["USD", "EUR", "TRY", "GBP", "CAD", "JPY"]
        
        # Arayüz elemanlarını oluşturan fonksiyonu çağırıyoruz
        self.arayuz_tasarla()
        
    def arayuz_tasarla(self):
        # Sol Menü Paneli
        sol_panel = tk.Frame(self, bg="#161b22", width=280)
        sol_panel.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        sol_panel.pack_propagate(False)
        
        # Başlık Etiketi
        lbl_baslik = tk.Label(sol_panel, text="KONTROL PANELİ", font=("Arial", 12, "bold"), fg="#c9d1d9", bg="#161b22")
        lbl_baslik.pack(pady=15)
        
        # Baz Para Birimi Seçimi
        tk.Label(sol_panel, text="Baz Para Birimi:", fg="#8b949e", bg="#161b22", font=("Arial", 10)).pack(anchor=tk.W, padx=20, pady=5)
        self.cmb_baz = ttk.Combobox(sol_panel, values=self.para_birimleri, state="readonly")
        self.cmb_baz.pack(fill=tk.X, padx=20)
        self.cmb_baz.set("USD")
        
        # Hedef Para Birimi Seçimi
        tk.Label(sol_panel, text="Hedef Para Birimi:", fg="#8b949e", bg="#161b22", font=("Arial", 10)).pack(anchor=tk.W, padx=20, pady=5)
        self.cmb_hedef = ttk.Combobox(sol_panel, values=self.para_birimleri, state="readonly")
        self.cmb_hedef.pack(fill=tk.X, padx=20)
        self.cmb_hedef.set("TRY")
        
        # Tarih Aralığı Seçenekleri (Kolaylık olsun diye combobox yaptım)
        tk.Label(sol_panel, text="Zaman Aralığı:", fg="#8b949e", bg="#161b22", font=("Arial", 10)).pack(anchor=tk.W, padx=20, pady=5)
        self.cmb_aralik = ttk.Combobox(sol_panel, values=["Son 7 Gün", "Son 30 Gün", "Son 90 Gün"], state="readonly")
        self.cmb_aralik.pack(fill=tk.X, padx=20)
        self.cmb_aralik.set("Son 7 Gün")
        
        # Grafik Türü Seçimi (Ödev isterlerindeki alternatif grafik olayı için)
        tk.Label(sol_panel, text="Grafik Türü:", fg="#8b949e", bg="#161b22", font=("Arial", 10)).pack(anchor=tk.W, padx=20, pady=5)
        self.cmb_grafik_tur = ttk.Combobox(sol_panel, values=["Çizgi", "Çubuk"], state="readonly")
        self.cmb_grafik_tur.pack(fill=tk.X, padx=20)
        self.cmb_grafik_tur.set("Çizgi")
        
        # Verileri Getir Butonu
        btn_getir = tk.Button(sol_panel, text="Verileri Sorgula ve Çiz", command=self.verileri_isleme_al, 
                              bg="#238636", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT, cursor="hand2")
        btn_getir.pack(fill=tk.X, padx=20, pady=25)
        
        # Durum Bilgisi Ekranı
        self.lbl_durum = tk.Label(sol_panel, text="Hazır", fg="#58a6ff", bg="#161b22", font=("Arial", 9, "italic"))
        self.lbl_durum.pack(side=tk.BOTTOM, pady=15)
        
        # Sağ Grafik Alanı
        self.sag_panel = tk.Frame(self, bg="#0d1117")
        self.sag_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # İlk başta boş bir grafik alanı tanımlıyoruz
        self.canvas = None

    def verileri_isleme_al(self):
        # Butona basılınca çalışan ana kontrol fonksiyonu
        baz = self.cmb_baz.get()
        hedef = self.cmb_hedef.get()
        aralik_secim = self.cmb_aralik.get()
        grafik_turu = self.cmb_grafik_tur.get()
        
        if baz == hedef:
            messagebox.showerror("Hata", "Baz ve hedef para birimi aynı olamaz!")
            return
            
        self.lbl_durum.config(text="Veriler kontrol ediliyor...")
        
        # Tarihleri hesaplıyoruz (Ders 6 mantığıyla)
        bitis_tarihi = datetime.now().date()
        if aralik_secim == "Son 7 Gün":
            baslangic_tarihi = bitis_tarihi - timedelta(days=7)
        elif aralik_secim == "Son 30 Gün":
            baslangic_tarihi = bitis_tarihi - timedelta(days=30)
        else:
            baslangic_tarihi = bitis_tarihi - timedelta(days=90)
            
        str_baslangic = baslangic_tarihi.strftime("%Y-%m-%d")
        str_bitis = bitis_tarihi.strftime("%Y-%m-%d")
        
        # Önce lokal veritabanına bakıyoruz (Önbellek mantığı)
        yerel_veriler = veritabanindan_kur_getir(str_baslangic, str_bitis, baz, hedef)
        
        # Gün farkını hesaplayıp eksik veri var mı bakıyoruz
        gun_farki = (bitis_tarihi - baslangic_tarihi).days + 1
        
        # Eğer veritabanındaki kayıt sayısı gün sayısından çok eksikse internetten çekiyoruz
        if len(yerel_veriler) < (gun_farki * 0.7): 
            self.lbl_durum.config(text="İnternetten güncel veriler çekiliyor...")
            self.update() # Arayüz anlık güncellensin diye
            
            try:
                # API url'sini oluşturup istek atıyoruz (Ders 5 sözlük yapıları için uygun)
                url = f"https://api.frankfurter.app/{str_baslangic}..{str_bitis}?from={baz}"
                cevap = requests.get(url, timeout=10)
                
                if cevap.status_code == 200:
                    api_data = cevap.json()
                    rates_dict = api_data.get("rates", {})
                    
                    # Gelen verileri döngüyle veritabanına yazıyoruz
                    for tek_tarih, kurlar in rates_dict.items():
                        verileri_kaydet(tek_tarih, baz, kurlar)
                        
                    # Veritabanından tekrar güncel halini çekiyoruz
                    yerel_veriler = veritabanindan_kur_getir(str_baslangic, str_bitis, baz, hedef)
                else:
                    messagebox.showwarning("Bağlantı Uyarısı", "API servisi hata verdi, yerel veriler gösterilecek.")
            except:
                messagebox.showerror("Hata", "İnternet bağlantısı kurulamadı! Lütfen bağlantınızı kontrol edin.")
        
        # Veri kontrolünden sonra grafik çizdirme kısmına geçiyoruz
        if len(yerel_veriler) == 0:
            messagebox.showinfo("Bilgi", "Bu tarih aralığına ait gösterilecek veri bulunamadı.")
            self.lbl_durum.config(text="Veri bulunamadı.")
            return
            
        self.grafik_ciz(yerel_veriler, baz, hedef, grafik_turu)
        self.lbl_durum.config(text="Grafik başarıyla güncellendi.")

    def grafik_ciz(self, veriler, baz, hedef, tur):
        # Eski grafik varsa temizliyoruz ki üst üste binmesin
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
            
        # Veritabanından gelen tuple listesini parçalayıp normal listelere aktarıyoruz (Ders 4)
        tarihler = []
        kurlar = []
        for satir in veriler:
            tarihler.append(satir[0])
            kurlar.append(satir[1])
            
        # Matplotlib grafik alanını basitçe kuruyoruz
        fig = plt.figure(figsize=(6, 4), facecolor="#0d1117")
        ax = fig.add_subplot(111)
        ax.set_facecolor("#161b22")
        
        # Grafik türüne göre çizim yapıyoruz
        if tur == "Çizgi":
            ax.plot(tarihler, kurlar, color="#58a6ff", marker="o", linewidth=2, label=f"{baz}/{hedef}")
        elif tur == "Çubuk":
            ax.bar(tarihler, kurlar, color="#238636", alpha=0.8, label=f"{baz}/{hedef}")
            
        # Eksen yazılarını ayarlıyoruz (Ders notlarındaki basit düzene uygun olarak)
        ax.set_title(f"{baz} - {hedef} Değişim Grafiği", color="#c9d1d9", fontsize=12, pad=10)
        ax.tick_params(axis='x', colors='#8b949e', rotation=30)
        ax.tick_params(axis='y', colors='#8b949e')
        ax.grid(True, color="#21262d", linestyle="--", linewidth=0.5)
        
        # Ortalama çizgisini ekleyelim (Ders 4 sum ve len fonksiyonları kullanımı)
        ortalama_deger = sum(kurlar) / len(kurlar)
        ax.axhline(ortalama_deger, color="#f0883e", linestyle=":", label=f"Ortalama: {ortalama_deger:.4f}")
        
        ax.legend(facecolor="#161b22", edgecolor="#30363d", labelcolor="#c9d1d9")
        plt.tight_layout()
        
        # Oluşan grafiği Tkinter penceresine gömüyoruz
        self.canvas = FigureCanvasTkAgg(fig, master=self.sag_panel)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

# Programı başlatan ana blok
if __name__ == "__main__":
    app = DovizUygulamasi()
    app.mainloop()
