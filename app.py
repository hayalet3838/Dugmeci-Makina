# --- GEREKLİ KÜTÜPHANELERİN İÇERİ AKTARILMASI (IMPORTS) ---
import os
import time
import datetime
import requests
import xml.etree.ElementTree as ET
import psycopg2
import bcrypt
import uvicorn
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# --- UYGULAMA VE TEMEL AYARLAR (SETUP) ---

# Uygulamanın bulunduğu klasörün tam yolunu alıyoruz. Bu, tüm dosya yolu hatalarını çözer.
BASE_DIR = Path(__file__).resolve().parent

# FastAPI uygulamasını oluşturma
app = FastAPI(title="Fabrika Yönetim Sistemi")

# Veritabanı Bağlantı Ayarları
DB_NAME = os.getenv("DB_NAME", "fabrika_pdks")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "1234")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

# Veritabanı Bağlantı Havuzu (Connection Pool)
try:
    db_pool = psycopg2.pool.SimpleConnectionPool(1, 20, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT)
except Exception as e:
    print(f"Veritabanı bağlantı havuzu oluşturulurken hata oluştu: {e}")
    db_pool = None

# --- VERİTABANI YARDIMCI FONKSİYONLARI ---

def get_db_connection():
    global db_pool
    if db_pool is None:
        raise HTTPException(status_code=503, detail="Veritabanı bağlantısı kurulamadı.")
    return db_pool.getconn()

def run_db_query(query, params=None, fetch="none"):
    global db_pool
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            if fetch == "one": result = cur.fetchone()
            elif fetch == "all": result = cur.fetchall()
            else: result = None
            conn.commit()
            return result
    except psycopg2.errors.ForeignKeyViolation:
        if conn: conn.rollback()
        raise HTTPException(status_code=409, detail="İlgili kayıt başka bir tabloda kullanıldığı için silinemez.")
    except psycopg2.errors.UniqueViolation:
        if conn: conn.rollback()
        raise HTTPException(status_code=409, detail="Bu kayıt zaten mevcut (benzersizlik ihlali).")
    except Exception as e:
        if conn: conn.rollback()
        print(f"Veritabanı hatası: {e}")
        raise HTTPException(status_code=500, detail=f"Bir sunucu hatası oluştu: {e}")
    finally:
        if conn: db_pool.putconn(conn)

# =================================================================
# --- PWA, STATİK DOSYALAR ve HTML SAYFA SUNUMU (DÜZENLENEN BÖLÜM) ---
# =================================================================

# 1. ADIM: Tüm statik dosyaları (CSS, JS, resimler, manifest.json) sunmak için 'static' klasörünü bağlıyoruz.
# Bu tek satır, /static ile başlayan tüm URL'leri 'static' klasörüne yönlendirir.
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")


# 2. ADIM: Service Worker için özel bir yol (route) tanımlıyoruz.
# Tarayıcı site.com/sw.js adresini istediğinde, bu fonksiyon çalışır ve dosyayı DOĞRU YERDEN ('static' klasöründen) bulur.
@app.get("/sw.js", include_in_schema=False)
async def get_service_worker():
    return FileResponse(os.path.join(BASE_DIR, "static", "sw.js"))


# 3. ADIM: HTML sayfalarını sunmak için rotaları (routes) tanımlıyoruz.
# Tüm HTML dosyalarınızın 'templates' klasöründe olduğunu varsayıyoruz.

@app.get("/", include_in_schema=False)
def anasayfa(): return FileResponse(os.path.join(BASE_DIR, "templates", "anasayfa.html"))

@app.get("/stok", include_in_schema=False)
def stok_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "stok.html"))

@app.get("/uretim", include_in_schema=False)
def uretim_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "uretim.html"))

@app.get("/recete", include_in_schema=False)
def recete_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "recete.html"))

@app.get("/satis", include_in_schema=False)
def satis_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "satis.html"))

@app.get("/cari", include_in_schema=False)
def cari_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "cari.html"))

@app.get("/personel", include_in_schema=False)
def personel_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "personel.html"))

@app.get("/maas", include_in_schema=False)
def maas_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "maas.html"))

@app.get("/raporlama", include_in_schema=False)
def raporlama_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "raporlama.html"))

@app.get("/ayarlar", include_in_schema=False)
def ayarlar_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "ayarlar.html"))

@app.get("/pdks", include_in_schema=False)
def pdks_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "pdks.html"))

@app.get("/vardiya", include_in_schema=False)
def vardiya_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "vardiya.html"))

@app.get("/siparis-detaylari", include_in_schema=False)
def siparis_detaylari_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "siparis_detaylari.html"))

@app.get("/enerji", include_in_schema=False)
def enerji_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "enerji.html"))

@app.get("/enerji_rapor", include_in_schema=False)
def enerji_rapor_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "enerji_rapor.html"))

@app.get("/crm", include_in_schema=False)
def crm_yonetim_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "crm_yonetimi.html"))

@app.get("/finans", include_in_schema=False)
def finans_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "cari_finans_yonetimi.html"))

@app.get("/gelir-gider", include_in_schema=False)
def gelir_gider_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "gelir_gider_yonetimi.html"))

@app.get("/izlenebilirlik", include_in_schema=False)
def izlenebilirlik_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "izlenebilirlik.html"))

@app.get("/kaliplar", include_in_schema=False)
def kaliplar_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "kaliplar.html"))

@app.get("/kalite-kontrol", include_in_schema=False)
def kalite_kontrol_sayfasi(): return FileResponse(os.path.join(BASE_DIR, "templates", "kalite_kontrol.html"))

@app.get("/dashboard", include_in_schema=False)
def read_dashboard_shell(): return FileResponse(os.path.join(BASE_DIR, "templates", "dashboard.html"))


# =================================================================
# --- API ENDPOINTS (Bu bölümde hiçbir değişiklik yapılmadı) ---
# =================================================================

# --- API: Dashboard ---
@app.get("/api/dashboard/summary")
def get_dashboard_summary():
    aktif_uretim = run_db_query("SELECT COUNT(id) as sayi FROM uretim_emirleri WHERE durum='Üretimde'", fetch="one")
    kritik_stok = run_db_query("SELECT COUNT(id) as sayi FROM hammaddeler WHERE stok_miktari <= kritik_stok_seviyesi", fetch="one")
    bekleyen_siparis = run_db_query("SELECT COUNT(id) as sayi FROM satis_siparisleri WHERE durum='Alindi'", fetch="one")
    return {"aktif_uretim_emri_sayisi": aktif_uretim['sayi'] if aktif_uretim else 0, "bugunku_uretim_adeti": 0, "kritik_stok_uyarisi_sayisi": kritik_stok['sayi'] if kritik_stok else 0, "bekleyen_satis_siparis_sayisi": bekleyen_siparis['sayi'] if bekleyen_siparis else 0}

# --- API: Ürünler ---
@app.get("/api/urunler")
def get_urunler():
    return run_db_query("SELECT * FROM urunler ORDER BY id;", fetch="all")
@app.post("/api/urunler", status_code=status.HTTP_201_CREATED)
async def create_urun(request: Request):
    data = await request.json()
    run_db_query("INSERT INTO urunler (urun_kodu, urun_adi, stok_miktari) VALUES (%(urun_kodu)s, %(urun_adi)s, %(stok_miktari)s);", params=data)
    return {"message": "Ürün başarıyla eklendi."}
@app.put("/api/urunler/{urun_id}")
async def update_urun(urun_id: int, request: Request):
    data = await request.json()
    data['id'] = urun_id
    result = run_db_query("UPDATE urunler SET urun_kodu=%(urun_kodu)s, urun_adi=%(urun_adi)s, stok_miktari=%(stok_miktari)s WHERE id=%(id)s RETURNING id;", params=data, fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Ürün bulunamadı.")
    return {"message": "Ürün başarıyla güncellendi."}
@app.delete("/api/urunler/{urun_id}")
def delete_urun(urun_id: int):
    result = run_db_query("DELETE FROM urunler WHERE id=%s RETURNING id;", params=(urun_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Ürün bulunamadı.")
    return {"message": "Ürün başarıyla silindi."}

# --- API: Hammaddeler ---
@app.get("/api/hammaddeler")
def get_hammaddeler():
    return run_db_query("SELECT * FROM hammaddeler ORDER BY id;", fetch="all")
@app.post("/api/hammaddeler", status_code=status.HTTP_201_CREATED)
async def create_hammadde(request: Request):
    data = await request.json()
    run_db_query("INSERT INTO hammaddeler (hammadde_kodu, hammadde_adi, stok_miktari, birim, kritik_stok_seviyesi) VALUES (%(hammadde_kodu)s, %(hammadde_adi)s, %(stok_miktari)s, %(birim)s, %(kritik_stok_seviyesi)s);", params=data)
    return {"message": "Hammadde başarıyla eklendi."}
@app.put("/api/hammaddeler/{hammadde_id}")
async def update_hammadde(hammadde_id: int, request: Request):
    data = await request.json()
    data['id'] = hammadde_id
    result = run_db_query("UPDATE hammaddeler SET hammadde_kodu=%(hammadde_kodu)s, hammadde_adi=%(hammadde_adi)s, stok_miktari=%(stok_miktari)s, birim=%(birim)s, kritik_stok_seviyesi=%(kritik_stok_seviyesi)s WHERE id=%(id)s RETURNING id;", params=data, fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Hammadde bulunamadı.")
    return {"message": "Hammadde başarıyla güncellendi."}
@app.delete("/api/hammaddeler/{hammadde_id}")
def delete_hammadde(hammadde_id: int):
    result = run_db_query("DELETE FROM hammaddeler WHERE id = %s RETURNING id;", params=(hammadde_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Hammadde bulunamadı.")
    return {"message": "Hammadde başarıyla silindi."}

# --- API: Reçeteler ---
@app.get("/api/receteler/{urun_id}")
def get_receteler_by_urun_id(urun_id: int):
    sorgu = "SELECT r.id, COALESCE(u.urun_adi, 'SİLİNMİŞ ÜRÜN') as urun_adi, COALESCE(h.hammadde_adi, 'SİLİNMİŞ HAMMADDE') as hammadde_adi, r.miktar, h.birim FROM urun_receteleri r LEFT JOIN urunler u ON r.urun_id = u.id LEFT JOIN hammaddeler h ON r.hammadde_id = h.id WHERE r.urun_id = %s ORDER BY r.id;"
    return run_db_query(sorgu, params=(urun_id,), fetch="all")
@app.get("/api/receteler")
def get_all_receteler():
    sorgu = "SELECT r.id, COALESCE(u.urun_adi, 'SİLİNMİŞ ÜRÜN') as urun_adi, COALESCE(h.hammadde_adi, 'SİLİNMİŞ HAMMADDE') as hammadde_adi, r.miktar, h.birim FROM urun_receteleri r LEFT JOIN urunler u ON r.urun_id = u.id LEFT JOIN hammaddeler h ON r.hammadde_id = h.id ORDER BY r.id;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/receteler", status_code=status.HTTP_201_CREATED)
async def create_recete(request: Request):
    data = await request.json()
    run_db_query("INSERT INTO urun_receteleri (urun_id, hammadde_id, miktar) VALUES (%(urun_id)s, %(hammadde_id)s, %(miktar)s);", params=data)
    return {"message": "Reçete başarıyla eklendi."}
@app.delete("/api/receteler/{recete_id}")
def delete_recete(recete_id: int):
    result = run_db_query("DELETE FROM urun_receteleri WHERE id = %s RETURNING id;", params=(recete_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Reçete bulunamadı.")
    return {"message": "Reçete başarıyla silindi."}

# --- API: Makineler ---
@app.get("/api/makineler")
def get_makineler():
    return run_db_query("SELECT * FROM makineler ORDER BY makine_adi;", fetch="all")

# --- API: Üretim Emirleri ---
@app.get("/api/uretim-emirleri")
def get_uretim_emirleri():
    sorgu = """
    SELECT 
        ue.id, ue.is_emri_kodu, ue.urun_id,
        COALESCE(u.urun_adi, 'Bilinmeyen Ürün') as urun_adi, 
        ue.hedef_miktar, ue.uretilen_miktar, ue.durum,
        COALESCE(m.makine_adi, 'Atanmadı') as makine_adi,
        ue.olusturma_tarihi
    FROM uretim_emirleri ue
    LEFT JOIN urunler u ON ue.urun_id = u.id
    LEFT JOIN makineler m ON ue.atanan_makine_id = m.id
    WHERE ue.arsivlendi IS NOT TRUE
    ORDER BY ue.olusturma_tarihi DESC;
    """
    return run_db_query(sorgu, fetch="all")
@app.post("/api/uretim-emirleri", status_code=status.HTTP_201_CREATED)
async def create_uretim_emri(request: Request):
    data = await request.json()
    if not all(k in data for k in ['is_emri_kodu', 'urun_id', 'hedef_miktar']):
        raise HTTPException(status_code=400, detail="İş emri kodu, ürün ve hedef miktar zorunludur.")
    sorgu = "INSERT INTO uretim_emirleri (is_emri_kodu, urun_id, hedef_miktar, durum, atanan_makine_id) VALUES (%(is_emri_kodu)s, %(urun_id)s, %(hedef_miktar)s, 'Bekliyor', %(atanan_makine_id)s);"
    run_db_query(sorgu, params=data)
    return {"message": "Üretim emri başarıyla oluşturuldu."}
@app.put("/api/uretim-emirleri/{emir_id}/baslat")
def start_uretim_emri(emir_id: int):
    sorgu = "UPDATE uretim_emirleri SET durum = 'Üretimde', baslama_tarihi = %s WHERE id = %s AND durum = 'Bekliyor' RETURNING id;"
    result = run_db_query(sorgu, params=(datetime.datetime.now(), emir_id), fetch="one")
    if result is None:
        raise HTTPException(status_code=404, detail="Üretim emri bulunamadı veya zaten başlatılmış.")
    return {"message": "Üretim emri başarıyla başlatıldı."}
@app.put("/api/uretim-emirleri/{emir_id}/tamamla")
async def tamamla_uretim_emri(emir_id: int, request: Request):
    data = await request.json()
    uretilen_miktar = data.get('uretilen_miktar')
    urun_id = data.get('urun_id')

    if not uretilen_miktar or not urun_id:
        raise HTTPException(status_code=400, detail="Üretilen miktar ve ürün ID'si zorunludur.")

    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("UPDATE uretim_emirleri SET durum = 'Tamamlandı', bitis_tarihi = %s, uretilen_miktar = %s WHERE id = %s RETURNING id;", (datetime.datetime.now(), uretilen_miktar, emir_id))
            if cur.rowcount == 0: raise HTTPException(status_code=404, detail="Üretim emri bulunamadı.")
            cur.execute("UPDATE urunler SET stok_miktari = stok_miktari + %s WHERE id = %s;", (uretilen_miktar, urun_id))
            cur.execute("SELECT hammadde_id, miktar FROM urun_receteleri WHERE urun_id = %s;", (urun_id,))
            recete_listesi = cur.fetchall()
            if not recete_listesi:
                conn.commit()
                return {"message": "Üretim emri tamamlandı. Ürünün reçetesi bulunmadığı için stok düşümü yapılmadı."}

            for recete_item in recete_listesi:
                hammadde_id = recete_item['hammadde_id']
                toplam_gereken_miktar = recete_item['miktar'] * uretilen_miktar
                cur.execute("SELECT id, kalan_miktar FROM hammadde_girisleri WHERE hammadde_id = %s AND kalan_miktar > 0 ORDER BY giris_tarihi ASC;", (hammadde_id,))
                kullanilabilir_lotlar = cur.fetchall()
                dusulecek_miktar = toplam_gereken_miktar
                for lot in kullanilabilir_lotlar:
                    if dusulecek_miktar <= 0: break
                    lot_id, lottaki_miktar = lot['id'], lot['kalan_miktar']
                    kullanilan_bu_lottan = min(dusulecek_miktar, lottaki_miktar)
                    cur.execute("UPDATE hammadde_girisleri SET kalan_miktar = kalan_miktar - %s WHERE id = %s;", (kullanilan_bu_lottan, lot_id))
                    cur.execute("INSERT INTO uretim_lot_kullanimi (uretim_emri_id, hammadde_giris_id, kullanilan_miktar) VALUES (%s, %s, %s);", (emir_id, lot_id, kullanilan_bu_lottan))
                    dusulecek_miktar -= kullanilan_bu_lottan
                if dusulecek_miktar > 0:
                    conn.rollback()
                    raise HTTPException(status_code=409, detail=f"Hammadde ID {hammadde_id} için yeterli lot stoğu bulunmuyor! Gereken: {toplam_gereken_miktar}, Lotlarda bulunan: {toplam_gereken_miktar-dusulecek_miktar}")
                cur.execute("UPDATE hammaddeler SET stok_miktari = stok_miktari - %s WHERE id = %s;", (toplam_gereken_miktar, hammadde_id))

            conn.commit()
            return {"message": "Üretim emri tamamlandı, mamul ve hammadde (lot bazlı) stokları güncellendi."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"İşlem sırasında bir veritabanı hatası oluştu: {e}")
    finally:
        if conn: db_pool.putconn(conn)
@app.delete("/api/uretim-emirleri/{emir_id}")
def delete_uretim_emri(emir_id: int):
    emir = run_db_query("SELECT durum FROM uretim_emirleri WHERE id = %s", params=(emir_id,), fetch="one")
    if not emir: raise HTTPException(status_code=404, detail="Üretim emri bulunamadı.")
    if emir['durum'] in ['Üretimde', 'Tamamlandı']: raise HTTPException(status_code=409, detail=f"'{emir['durum']}' durumundaki üretim emirleri arşivlenemez. Önce iptal etmelisiniz.")
    result = run_db_query("UPDATE uretim_emirleri SET arsivlendi = TRUE WHERE id = %s RETURNING id;", params=(emir_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Üretim emri bulunamadı.")
    return {"message": "Üretim emri başarıyla arşivlendi."}

# --- API: Satış Siparişleri ---
@app.get("/api/satis-siparisleri")
def get_satis_siparisleri():
    sorgu = "SELECT ss.id, ss.siparis_kodu, ss.durum, ss.siparis_tarihi, COALESCE(m.ad, 'Bilinmiyor') as cari_adi FROM satis_siparisleri ss LEFT JOIN musteriler m ON ss.musteri_id = m.id ORDER BY ss.siparis_tarihi DESC;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/satis-siparisleri", status_code=status.HTTP_201_CREATED)
async def create_satis_siparis(request: Request):
    data = await request.json()
    if not data.get('siparis_kodu') or not data.get('musteri_id'): raise HTTPException(status_code=400, detail="Sipariş kodu ve cari zorunludur.")
    siparis_id = run_db_query("INSERT INTO satis_siparisleri (siparis_kodu, musteri_id, durum) VALUES (%(siparis_kodu)s, %(musteri_id)s, 'Alindi') RETURNING id;", params=data, fetch="one")
    siparis_kalemleri = data.get('siparis_kalemleri', [])
    if siparis_kalemleri and siparis_id:
        for kalem in siparis_kalemleri:
            kalem_params = { 'siparis_id': siparis_id['id'], 'urun_id': kalem['urun_id'], 'miktar': kalem['miktar'], 'birim': 'Adet' }
            run_db_query("INSERT INTO siparis_kalemleri (siparis_id, urun_id, miktar, birim) VALUES (%(siparis_id)s, %(urun_id)s, %(miktar)s, %(birim)s);", params=kalem_params)
            is_emri_kodu = f"SIPARIS-{siparis_id['id']}-URUN-{kalem['urun_id']}"
            uretim_params = { 'is_emri_kodu': is_emri_kodu, 'urun_id': kalem['urun_id'], 'hedef_miktar': kalem['miktar'] }
            run_db_query("INSERT INTO uretim_emirleri (is_emri_kodu, urun_id, hedef_miktar, durum) VALUES (%(is_emri_kodu)s, %(urun_id)s, %(hedef_miktar)s, 'Bekliyor');", params=uretim_params)
    return {"message": "Satış siparişi ve ilgili üretim emirleri başarıyla oluşturuldu."}
@app.delete("/api/satis-siparisleri/{siparis_id}")
def delete_satis_siparis(siparis_id: int):
    result = run_db_query("DELETE FROM satis_siparisleri WHERE id = %s RETURNING id;", params=(siparis_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Sipariş bulunamadı.")
    return {"message": "Sipariş başarıyla silindi."}
@app.get("/api/siparis-kalemleri/{siparis_id}")
def get_siparis_kalemleri(siparis_id: int):
    sorgu = "SELECT sk.*, u.urun_adi, ue.durum as uretim_durumu FROM siparis_kalemleri sk LEFT JOIN urunler u ON sk.urun_id = u.id LEFT JOIN uretim_emirleri ue ON ue.urun_id = sk.urun_id AND ue.is_emri_kodu = CONCAT('SIPARIS-', sk.siparis_id, '-URUN-', sk.urun_id) WHERE sk.siparis_id = %s;"
    return run_db_query(sorgu, params=(siparis_id,), fetch="all")

# --- API: Cariler (Müşteriler & Tedarikçiler) ---
@app.get("/api/cariler") # Bu endpoint hem müşteri hem tedarikçi getirebilir, şimdilik sadece müşterileri alıyor
def get_all_cariler():
    return run_db_query("SELECT id, ad FROM musteriler ORDER BY ad;", fetch="all")
@app.post("/api/cariler", status_code=status.HTTP_201_CREATED) # Bu endpoint sadece müşteri ekliyor
async def create_cari(request: Request):
    data = await request.json()
    if not data.get('ad'): raise HTTPException(status_code=400, detail="Cari adı zorunludur.")
    run_db_query("INSERT INTO musteriler (ad) VALUES (%(ad)s);", params=data)
    return {"message": "Cari başarıyla eklendi."}
@app.delete("/api/cariler/{cari_id}") # Bu endpoint sadece müşteri siliyor
def delete_cari(cari_id: int):
    result = run_db_query("DELETE FROM musteriler WHERE id = %s RETURNING id;", params=(cari_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Cari bulunamadı.")
    return {"message": "Cari başarıyla silindi."}
@app.get("/api/musteriler")
def get_all_musteriler():
    return run_db_query("SELECT id, ad FROM musteriler ORDER BY ad;", fetch="all")
@app.post("/api/musteriler", status_code=status.HTTP_201_CREATED)
async def create_musteri(request: Request):
    data = await request.json()
    if not data.get('ad'): raise HTTPException(status_code=400, detail="Müşteri adı zorunludur.")
    run_db_query("INSERT INTO musteriler (ad, adres, telefon, email, vergi_no, sorumlu_kisi) VALUES (%(ad)s, %(adres)s, %(telefon)s, %(email)s, %(vergi_no)s, %(sorumlu_kisi)s);", params=data)
    return {"message": "Müşteri başarıyla eklendi."}
@app.put("/api/musteriler/{musteri_id}")
async def update_musteri(musteri_id: int, request: Request):
    data = await request.json()
    data['id'] = musteri_id
    result = run_db_query("UPDATE musteriler SET ad=%(ad)s, adres=%(adres)s, telefon=%(telefon)s, email=%(email)s, vergi_no=%(vergi_no)s, sorumlu_kisi=%(sorumlu_kisi)s WHERE id=%(id)s RETURNING id;", params=data, fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Müşteri bulunamadı.")
    return {"message": "Müşteri başarıyla güncellendi."}
@app.delete("/api/musteriler/{musteri_id}")
def delete_musteri(musteri_id: int):
    result = run_db_query("DELETE FROM musteriler WHERE id = %s RETURNING id;", params=(musteri_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Müşteri bulunamadı.")
    return {"message": "Müşteri başarıyla silindi."}
@app.get("/api/tedarikciler")
def get_all_tedarikciler():
    return run_db_query("SELECT id, firma_adi, yetkili_kisi, email, telefon FROM tedarikciler ORDER BY firma_adi;", fetch="all")
@app.post("/api/tedarikciler", status_code=status.HTTP_201_CREATED)
async def create_tedarikci(request: Request):
    data = await request.json()
    if not data.get('firma_adi'): raise HTTPException(status_code=400, detail="Firma adı zorunludur.")
    run_db_query("INSERT INTO tedarikciler (firma_adi, yetkili_kisi, email, telefon) VALUES (%(firma_adi)s, %(yetkili_kisi)s, %(email)s, %(telefon)s);", params=data)
    return {"message": "Tedarikçi başarıyla eklendi."}
@app.put("/api/tedarikciler/{tedarikci_id}")
async def update_tedarikci(tedarikci_id: int, request: Request):
    data = await request.json()
    data['id'] = tedarikci_id
    result = run_db_query("UPDATE tedarikciler SET firma_adi=%(firma_adi)s, yetkili_kisi=%(yetkili_kisi)s, email=%(email)s, telefon=%(telefon)s WHERE id=%(id)s RETURNING id;", params=data, fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Tedarikçi bulunamadı.")
    return {"message": "Tedarikçi başarıyla güncellendi."}
@app.delete("/api/tedarikciler/{tedarikci_id}")
def delete_tedarikci(tedarikci_id: int):
    result = run_db_query("DELETE FROM tedarikciler WHERE id = %s RETURNING id;", params=(tedarikci_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Tedarikçi bulunamadı.")
    return {"message": "Tedarikçi başarıyla silindi."}

# --- API: Personel ---
@app.get("/api/personel")
def get_personel():
    return run_db_query("SELECT id, ad_soyad, pozisyon, ise_giris_tarihi, net_maas FROM personel ORDER BY id DESC;", fetch="all")
@app.post("/api/personel", status_code=status.HTTP_201_CREATED)
async def create_personel(request: Request):
    data = await request.json()
    if not data.get('ad_soyad'): raise HTTPException(status_code=400, detail="Ad Soyad alanı zorunludur.")
    run_db_query("INSERT INTO personel (ad_soyad, pozisyon, ise_giris_tarihi) VALUES (%(ad_soyad)s, %(pozisyon)s, %(ise_giris_tarihi)s);", params=data)
    return {"message": "Personel başarıyla eklendi."}
@app.put("/api/personel/{personel_id}/maas")
async def update_personel_maas(personel_id: int, request: Request):
    data = await request.json()
    if 'net_maas' not in data: raise HTTPException(status_code=400, detail="net_maas alanı zorunludur.")
    result = run_db_query("UPDATE personel SET net_maas = %s WHERE id = %s RETURNING id;", params=(data['net_maas'], personel_id), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Personel bulunamadı.")
    return {"message": "Personel net maaşı başarıyla güncellendi."}
@app.delete("/api/personel/{personel_id}")
def delete_personel(personel_id: int):
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("DELETE FROM maas_bordrolari WHERE personel_id = %s;", (personel_id,))
            cur.execute("DELETE FROM personel_giris_cikis WHERE personel_id = %s;", (personel_id,))
            cur.execute("DELETE FROM personel_vardiyalari WHERE personel_id = %s;", (personel_id,))
            cur.execute("DELETE FROM personel WHERE id = %s RETURNING id;", (personel_id,))
            if cur.rowcount == 0:
                conn.rollback()
                raise HTTPException(status_code=404, detail="Personel bulunamadı.")
            conn.commit()
            return {"message": "Personel ve ilgili tüm kayıtları başarıyla silindi."}
    except Exception as e:
        if conn: conn.rollback()
        raise HTTPException(status_code=500, detail=f"Silme işlemi sırasında bir hata oluştu: {e}")
    finally:
        if conn: db_pool.putconn(conn)

# --- API: Maaş Bordroları ---
@app.get("/api/maas-bordrolari")
def get_maas_bordrolari():
    sorgu = "SELECT mb.id, p.ad_soyad, mb.odeme_tarihi, mb.net_maas FROM maas_bordrolari mb JOIN personel p ON mb.personel_id = p.id ORDER BY mb.odeme_tarihi DESC, p.ad_soyad;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/maas-bordrolari", status_code=status.HTTP_201_CREATED)
async def create_maas_bordro(request: Request):
    data = await request.json()
    personel_id, odeme_tarihi = data.get('personel_id'), data.get('donem')
    if not personel_id or not odeme_tarihi: raise HTTPException(status_code=400, detail="Personel ve dönem bilgileri zorunludur.")
    personel = run_db_query("SELECT net_maas FROM personel WHERE id = %s;", params=(personel_id,), fetch="one")
    if not personel or personel.get('net_maas') is None: raise HTTPException(status_code=404, detail="Personel bulunamadı veya net maaşı tanımlanmamış.")
    mevcut_bordro = run_db_query("SELECT id FROM maas_bordrolari WHERE personel_id = %s AND odeme_tarihi = %s;", params=(personel_id, odeme_tarihi), fetch="one")
    if mevcut_bordro: raise HTTPException(status_code=409, detail="Bu personel için bu dönemde zaten bir bordro oluşturulmuş.")
    bordro_data = {"personel_id": personel_id, "odeme_tarihi": odeme_tarihi, "net_maas": personel['net_maas']}
    run_db_query("INSERT INTO maas_bordrolari (personel_id, odeme_tarihi, net_maas) VALUES (%(personel_id)s, %(odeme_tarihi)s, %(net_maas)s);", params=bordro_data)
    return {"message": f"{odeme_tarihi} dönemi için maaş bordrosu başarıyla oluşturuldu."}
@app.delete("/api/maas-bordrolari/{bordro_id}")
def delete_maas_bordro(bordro_id: int):
    result = run_db_query("DELETE FROM maas_bordrolari WHERE id = %s RETURNING id;", params=(bordro_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Bordro bulunamadı.")
    return {"message": "Maaş bordrosu başarıyla silindi."}

# --- API: PDKS (Personel Devam Kontrol Sistemi) ---
@app.get("/api/pdks/iceridekiler")
def get_icerideki_personel():
    sorgu = "SELECT pgc.id, p.ad_soyad, pgc.giris_zamani FROM personel_giris_cikis pgc JOIN personel p ON p.id = pgc.personel_id WHERE pgc.cikis_zamani IS NULL AND p.aktif_mi = TRUE ORDER BY pgc.giris_zamani DESC;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/pdks/giris", status_code=status.HTTP_201_CREATED)
async def create_giris(request: Request):
    data = await request.json()
    personel_id = data.get('personel_id')
    if not personel_id: raise HTTPException(status_code=400, detail="Personel ID zorunludur.")
    iceride_mi = run_db_query("SELECT id FROM personel_giris_cikis WHERE personel_id = %s AND cikis_zamani IS NULL;", params=(personel_id,), fetch="one")
    if iceride_mi: raise HTTPException(status_code=409, detail="Bu personel zaten giriş yapmış görünüyor.")
    run_db_query("INSERT INTO personel_giris_cikis (personel_id) VALUES (%s);", params=(personel_id,))
    return {"message": "Giriş kaydı başarılı."}
@app.put("/api/pdks/cikis")
async def create_cikis(request: Request):
    data = await request.json()
    personel_id = data.get('personel_id')
    if not personel_id: raise HTTPException(status_code=400, detail="Personel ID zorunludur.")
    son_giris = run_db_query("SELECT id FROM personel_giris_cikis WHERE personel_id = %s AND cikis_zamani IS NULL ORDER BY giris_zamani DESC LIMIT 1;", params=(personel_id,), fetch="one")
    if not son_giris: raise HTTPException(status_code=404, detail="Bu personel için bekleyen bir giriş kaydı bulunamadı.")
    run_db_query("UPDATE personel_giris_cikis SET cikis_zamani = CURRENT_TIMESTAMP WHERE id = %s;", params=(son_giris['id'],))
    return {"message": "Çıkış kaydı başarılı."}

# --- API: Vardiyalar ---
@app.get("/api/vardiyalar")
def get_vardiyalar(): return run_db_query("SELECT id, vardiya_adi, TO_CHAR(baslangic_saati, 'HH24:MI') as baslangic_saati, TO_CHAR(bitis_saati, 'HH24:MI') as bitis_saati FROM vardiyalar ORDER BY baslangic_saati;", fetch="all")
@app.post("/api/vardiyalar", status_code=status.HTTP_201_CREATED)
async def create_vardiya(request: Request):
    data = await request.json()
    if not data.get('vardiya_adi') or not data.get('baslangic_saati') or not data.get('bitis_saati'): raise HTTPException(status_code=400, detail="Tüm alanlar zorunludur.")
    run_db_query("INSERT INTO vardiyalar (vardiya_adi, baslangic_saati, bitis_saati) VALUES (%(vardiya_adi)s, %(baslangic_saati)s, %(bitis_saati)s);", params=data)
    return {"message": "Vardiya başarıyla oluşturuldu."}
@app.delete("/api/vardiyalar/{vardiya_id}")
def delete_vardiya(vardiya_id: int):
    result = run_db_query("DELETE FROM vardiyalar WHERE id = %s RETURNING id;", params=(vardiya_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Vardiya bulunamadı.")
    return {"message": "Vardiya başarıyla silindi."}
@app.get("/api/personel-vardiyalari")
def get_personel_vardiyalari(yil: int, ay: int):
    sorgu = "SELECT personel_id, vardiya_id, EXTRACT(DAY FROM tarih) as gun FROM personel_vardiyalari WHERE EXTRACT(YEAR FROM tarih) = %s AND EXTRACT(MONTH FROM tarih) = %s;"
    atamalar_liste = run_db_query(sorgu, params=(yil, ay), fetch="all")
    sonuc = {}
    for atama in atamalar_liste:
        personel_id, gun, vardiya_id = atama['personel_id'], int(atama['gun']), atama['vardiya_id']
        if personel_id not in sonuc: sonuc[personel_id] = {}
        sonuc[personel_id][gun] = vardiya_id
    return sonuc
@app.post("/api/personel-vardiyalari")
async def save_personel_vardiyalari(request: Request):
    data = await request.json()
    atamalar = data.get('atamalar', [])
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            for atama in atamalar:
                if atama['vardiya_id'] == 0: cur.execute("DELETE FROM personel_vardiyalari WHERE personel_id = %s AND tarih = %s;", (atama['personel_id'], atama['tarih']))
                else: cur.execute("INSERT INTO personel_vardiyalari (personel_id, tarih, vardiya_id) VALUES (%s, %s, %s) ON CONFLICT (personel_id, tarih) DO UPDATE SET vardiya_id = EXCLUDED.vardiya_id;", (atama['personel_id'], atama['tarih'], atama['vardiya_id']))
            conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Veritabanı hatası: {e}")
    finally:
        db_pool.putconn(conn)
    return {"message": "Vardiya planı başarıyla kaydedildi."}

# --- API: Finans ---
@app.get("/api/finansal-islemler")
def get_finansal_islemler():
    sorgu = "SELECT fi.id, fi.islem_tarihi, fi.islem_tipi, fi.aciklama, fi.miktar, COALESCE(m.ad, t.firma_adi, 'Bilinmiyor') AS ilgili_cari_adi FROM finansal_islemler fi LEFT JOIN musteriler m ON fi.ilgili_cari_id = m.id AND fi.cari_tipi = 'musteri' LEFT JOIN tedarikciler t ON fi.ilgili_cari_id = t.id AND fi.cari_tipi = 'tedarikci' ORDER BY fi.islem_tarihi DESC;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/finansal-islemler", status_code=status.HTTP_201_CREATED)
async def create_finansal_islem(request: Request):
    data = await request.json()
    if not data.get('islem_tarihi') or not data.get('islem_tipi') or not data.get('miktar'): raise HTTPException(status_code=400, detail="İşlem tarihi, tipi ve miktarı zorunludur.")
    ilgili_cari_id = data.get('ilgili_cari_id')
    cari_tipi = None
    if ilgili_cari_id and '-' in str(ilgili_cari_id):
        cari_tipi, ilgili_cari_id = str(ilgili_cari_id).split('-')
    params = {"islem_tarihi": data['islem_tarihi'], "islem_tipi": data['islem_tipi'], "aciklama": data.get('aciklama'), "miktar": data['miktar'], "ilgili_cari_id": int(ilgili_cari_id) if ilgili_cari_id else None, "cari_tipi": cari_tipi}
    run_db_query("INSERT INTO finansal_islemler (islem_tarihi, islem_tipi, aciklama, miktar, ilgili_cari_id, cari_tipi) VALUES (%(islem_tarihi)s, %(islem_tipi)s, %(aciklama)s, %(miktar)s, %(ilgili_cari_id)s, %(cari_tipi)s);", params=params)
    return {"message": "Finansal işlem başarıyla eklendi."}
@app.delete("/api/finansal-islemler/{islem_id}")
def delete_finansal_islem(islem_id: int):
    result = run_db_query("DELETE FROM finansal_islemler WHERE id = %s RETURNING id;", params=(islem_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Finansal işlem bulunamadı.")
    return {"message": "Finansal işlem başarıyla silindi."}
@app.get("/api/musteri-bakiyeleri")
async def get_musteri_bakiyeleri():
    query = "SELECT m.id, m.ad, COALESCE(SUM(CASE WHEN fi.islem_tipi = 'gelir' THEN fi.miktar ELSE -fi.miktar END), 0) AS bakiye FROM musteriler m LEFT JOIN finansal_islemler fi ON m.id = fi.ilgili_cari_id AND fi.cari_tipi = 'musteri' GROUP BY m.id, m.ad ORDER BY m.ad;"
    return run_db_query(query, fetch="all")
@app.get("/api/tedarikci-bakiyeleri")
async def get_tedarikci_bakiyeleri():
    query = "SELECT t.id, t.firma_adi, COALESCE(SUM(CASE WHEN fi.islem_tipi = 'gider' THEN fi.miktar ELSE -fi.miktar END), 0) AS bakiye FROM tedarikciler t LEFT JOIN finansal_islemler fi ON t.id = fi.ilgili_cari_id AND fi.cari_tipi = 'tedarikci' GROUP BY t.id, t.firma_adi ORDER BY t.firma_adi;"
    return run_db_query(query, fetch="all")

# --- API: Sistem Ayarları ---
@app.get("/api/sistem-ayarlari")
def get_ayarlar(): return run_db_query("SELECT * FROM sistem_ayarlari ORDER BY ayar_anahtari;", fetch="all")
@app.post("/api/sistem-ayarlari", status_code=status.HTTP_201_CREATED)
async def create_ayar(request: Request):
    data = await request.json()
    if not data.get('ayar_anahtari') or not data.get('ayar_degeri'): raise HTTPException(status_code=400, detail="Ayar anahtarı ve değeri zorunludur.")
    run_db_query("INSERT INTO sistem_ayarlari (ayar_anahtari, ayar_degeri, aciklama) VALUES (%(ayar_anahtari)s, %(ayar_degeri)s, %(aciklama)s);", params=data)
    return {"message": "Ayar başarıyla eklendi."}
@app.put("/api/sistem-ayarlari/{ayar_id}")
async def update_ayar(ayar_id: int, request: Request):
    data = await request.json()
    result = run_db_query("UPDATE sistem_ayarlari SET ayar_degeri = %(ayar_degeri)s WHERE id = %(id)s RETURNING id;", params={'ayar_degeri': data.get('ayar_degeri'), 'id': ayar_id}, fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Ayar bulunamadı.")
    return {"message": "Ayar başarıyla güncellendi."}
@app.delete("/api/sistem-ayarlari/{ayar_id}")
def delete_ayar(ayar_id: int):
    result = run_db_query("DELETE FROM sistem_ayarlari WHERE id = %s RETURNING id;", params=(ayar_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Ayar bulunamadı.")
    return {"message": "Ayar başarıyla silindi."}

# --- API: Raporlama ---
@app.get("/api/raporlar/uretim-ozeti")
def get_uretim_ozeti_raporu():
    sorgu = "SELECT ue.is_emri_kodu, u.urun_adi, ue.hedef_miktar, ue.uretilen_miktar, ue.durum, TO_CHAR(ue.baslama_tarihi, 'DD-MM-YYYY HH24:MI') as baslama_tarihi, TO_CHAR(ue.bitis_tarihi, 'DD-MM-YYYY HH24:MI') as bitis_tarihi FROM uretim_emirleri ue LEFT JOIN urunler u ON ue.urun_id = u.id ORDER BY ue.id DESC;"
    return run_db_query(sorgu, fetch="all")

# --- API: Kalite Kontrol ---
@app.get("/api/kalite-kontrol")
def get_kalite_kontrol_kayitlari():
    sorgu = "SELECT kk.id, u.urun_adi, p.ad_soyad AS kontrol_eden_personel, kk.kontrol_tarihi, kk.sonuc, kk.aciklama FROM kalite_kontrol kk JOIN urunler u ON kk.urun_id = u.id LEFT JOIN personel p ON kk.kontrol_eden_personel_id = p.id ORDER BY kk.kontrol_tarihi DESC;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/kalite-kontrol", status_code=status.HTTP_201_CREATED)
async def create_kalite_kontrol_kaydi(request: Request):
    data = await request.json()
    if not data.get('urun_id') or not data.get('sonuc') or not data.get('kontrol_tarihi'): raise HTTPException(status_code=400, detail="Ürün ID, sonuç ve kontrol tarihi zorunludur.")
    run_db_query("INSERT INTO kalite_kontrol (urun_id, kontrol_tarihi, kontrol_eden_personel_id, sonuc, aciklama) VALUES (%(urun_id)s, %(kontrol_tarihi)s, %(kontrol_eden_personel_id)s, %(sonuc)s, %(aciklama)s);", params=data)
    return {"message": "Kalite kontrol kaydı başarıyla eklendi."}
@app.delete("/api/kalite-kontrol/{kayit_id}")
def delete_kalite_kontrol_kaydi(kayit_id: int):
    result = run_db_query("DELETE FROM kalite_kontrol WHERE id = %s RETURNING id;", params=(kayit_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Kalite kontrol kaydı bulunamadı.")
    return {"message": "Kalite kontrol kaydı başarıyla silindi."}

# --- API: Enerji Yönetimi ---
@app.get("/api/enerji-tuketimi")
def get_enerji_tuketimi():
    sorgu = "SELECT *, TO_CHAR(donem, 'YYYY-MM') as donem_str FROM enerji_tuketimi ORDER BY donem DESC;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/enerji-tuketimi", status_code=status.HTTP_201_CREATED)
async def create_enerji_tuketimi(request: Request):
    data = await request.json()
    if not all(k in data for k in ['donem', 'enerji_tipi', 'tuketim_miktari', 'birim']): raise HTTPException(status_code=400, detail="Tüm alanlar zorunludur.")
    run_db_query("INSERT INTO enerji_tuketimi (donem, enerji_tipi, tuketim_miktari, birim) VALUES (%(donem)s, %(enerji_tipi)s, %(tuketim_miktari)s, %(birim)s);", params=data)
    return {"message": "Enerji tüketim kaydı başarıyla eklendi."}
@app.delete("/api/enerji-tuketimi/{kayit_id}")
def delete_enerji_tuketimi(kayit_id: int):
    result = run_db_query("DELETE FROM enerji_tuketimi WHERE id = %s RETURNING id;", params=(kayit_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Kayıt bulunamadı.")
    return {"message": "Enerji tüketim kaydı başarıyla silindi."}
@app.get("/api/enerji-raporu")
def get_enerji_raporu():
    sorgu = "SELECT donem, enerji_tipi, SUM(tuketim_miktari) as toplam_tuketim FROM enerji_tuketimi GROUP BY donem, enerji_tipi ORDER BY donem;"
    return run_db_query(sorgu, fetch="all")

# --- API: İzlenebilirlik (Hammadde Lot) ---
@app.get("/api/hammadde-girisleri")
def get_hammadde_girisleri():
    sorgu = "SELECT * FROM hammadde_girisleri ORDER BY giris_tarihi DESC LIMIT 50;"
    return run_db_query(sorgu, fetch="all")
@app.post("/api/hammadde-girisleri", status_code=status.HTTP_201_CREATED)
async def create_hammadde_girisi(request: Request):
    data = await request.json()
    data['kalan_miktar'] = data.get('giris_miktari')
    run_db_query("INSERT INTO hammadde_girisleri (hammadde_id, lot_numarasi, giris_miktari, kalan_miktar, tedarikci) VALUES (%(hammadde_id)s, %(lot_numarasi)s, %(giris_miktari)s, %(kalan_miktar)s, %(tedarikci)s);", params=data)
    return {"message": "Hammadde lot girişi başarıyla kaydedildi."}
@app.delete("/api/hammadde-girisleri/{giris_id}")
def delete_hammadde_girisi(giris_id: int):
    kullanim = run_db_query("SELECT id FROM uretim_lot_kullanimi WHERE hammadde_giris_id = %s LIMIT 1;", params=(giris_id,), fetch="one")
    if kullanim: raise HTTPException(status_code=409, detail="Bu lot bir üretimde kullanıldığı için silinemez.")
    result = run_db_query("DELETE FROM hammadde_girisleri WHERE id = %s RETURNING id;", params=(giris_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Lot girişi bulunamadı.")
    return {"message": "Lot girişi başarıyla silindi."}
@app.get("/api/izlenebilirlik/uretim/{uretim_emri_id}")
def get_uretim_izlenebilirlik_raporu(uretim_emri_id: int):
    sorgu = "SELECT ulk.kullanilan_miktar, hg.lot_numarasi, h.hammadde_adi, h.birim FROM uretim_lot_kullanimi ulk JOIN hammadde_girisleri hg ON ulk.hammadde_giris_id = hg.id JOIN hammaddeler h ON hg.hammadde_id = h.id WHERE ulk.uretim_emri_id = %s;"
    return run_db_query(sorgu, params=(uretim_emri_id,), fetch="all")

# --- API: Kalıp Yönetimi ---
@app.get("/api/kaliplar")
def get_all_kaliplar():
    return run_db_query("SELECT * FROM kaliplar ORDER BY kalip_kodu;", fetch="all")
@app.post("/api/kaliplar", status_code=status.HTTP_201_CREATED)
async def create_kalip(request: Request):
    data = await request.json()
    sorgu = "INSERT INTO kaliplar (kalip_kodu, kalip_adi, goz_sayisi, cevrim_suresi_sn, garanti_baski_sayisi, lokasyon, durum) VALUES (%(kalip_kodu)s, %(kalip_adi)s, %(goz_sayisi)s, %(cevrim_suresi_sn)s, %(garanti_baski_sayisi)s, %(lokasyon)s, %(durum)s);"
    run_db_query(sorgu, params=data)
    return {"message": "Kalıp başarıyla eklendi."}
@app.put("/api/kaliplar/{kalip_id}")
async def update_kalip(kalip_id: int, request: Request):
    data = await request.json()
    data['id'] = kalip_id
    sorgu = "UPDATE kaliplar SET kalip_kodu=%(kalip_kodu)s, kalip_adi=%(kalip_adi)s, goz_sayisi=%(goz_sayisi)s, cevrim_suresi_sn=%(cevrim_suresi_sn)s, garanti_baski_sayisi=%(garanti_baski_sayisi)s, lokasyon=%(lokasyon)s, durum=%(durum)s WHERE id=%(id)s RETURNING id;"
    result = run_db_query(sorgu, params=data, fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Kalıp bulunamadı.")
    return {"message": "Kalıp başarıyla güncellendi."}
@app.delete("/api/kaliplar/{kalip_id}")
def delete_kalip(kalip_id: int):
    result = run_db_query("DELETE FROM kaliplar WHERE id = %s RETURNING id;", params=(kalip_id,), fetch="one")
    if result is None: raise HTTPException(status_code=404, detail="Kalıp bulunamadı.")
    return {"message": "Kalıp başarıyla silindi."}

# --- API: Saha Elemanı (Login) ---
@app.post("/api/login")
async def login(request: Request):
    data = await request.json()
    kullanici_adi, sifre = data.get("kullanici_adi"), data.get("sifre")
    if not kullanici_adi or not sifre: raise HTTPException(status_code=400, detail="Kullanıcı adı ve şifre zorunludur.")
    eleman = run_db_query("SELECT * FROM saha_elemanlari WHERE kullanici_adi = %s AND aktif = TRUE;", params=(kullanici_adi,), fetch="one")
    if not eleman: raise HTTPException(status_code=401, detail="Geçersiz kullanıcı adı veya şifre.")
    if not bcrypt.checkpw(sifre.encode('utf-8'), eleman['sifre_hash'].encode('utf-8')): raise HTTPException(status_code=401, detail="Geçersiz kullanıcı adı veya şifre.")
    return {"message": "Giriş başarılı", "kullanici_adi": eleman['kullanici_adi'], "id": eleman['id']}
@app.post("/api/saha_elemanlari")
async def create_saha_elemani(request: Request):
    data = await request.json()
    kullanici_adi, sifre, ad_soyad = data.get("kullanici_adi"), data.get("sifre"), data.get("ad_soyad")
    if not kullanici_adi or not sifre or not ad_soyad: raise HTTPException(status_code=400, detail="Tüm alanlar zorunludur.")
    hashed_sifre = bcrypt.hashpw(sifre.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    try:
        run_db_query("INSERT INTO saha_elemanlari (kullanici_adi, sifre_hash, ad_soyad) VALUES (%s, %s, %s);", params=(kullanici_adi, hashed_sifre, ad_soyad))
        return {"message": "Saha elemanı başarıyla eklendi."}
    except:
        raise HTTPException(status_code=409, detail="Kullanıcı adı zaten mevcut.")

# --- API: TCMB Döviz Kurları ---
currency_cache = {"data": None, "timestamp": 0}
@app.get("/api/doviz-kurlari")
def get_doviz_kurlari():
    if time.time() - currency_cache["timestamp"] < 3600 and currency_cache["data"]:
        return JSONResponse(content=currency_cache["data"])
    try:
        response = requests.get("https://www.tcmb.gov.tr/kurlar/today.xml", timeout=10)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        usd_rate = root.find("./Currency[@Kod='USD']/ForexBuying").text
        eur_rate = root.find("./Currency[@Kod='EUR']/ForexBuying").text
        data = {"USD": f"{float(usd_rate):.4f}", "EUR": f"{float(eur_rate):.4f}"}
        currency_cache["data"], currency_cache["timestamp"] = data, time.time()
        return JSONResponse(content=data)
    except Exception as e:
        print(f"Döviz kuru alınırken hata: {e}")
        if currency_cache["data"]: return JSONResponse(content=currency_cache["data"])
        raise HTTPException(status_code=503, detail="Döviz kuru verileri anlık olarak alınamadı.")


# --- UYGULAMAYI ÇALIŞTIRMA ---
if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

# --- API: Makineler (YENİ EKLENEN KODLARLA GÜNCELLENDİ) ---
@app.get("/api/makineler")
def get_makineler():
    return run_db_query("SELECT * FROM makineler ORDER BY makine_adi;", fetch="all")

@app.post("/api/makineler", status_code=status.HTTP_201_CREATED)
async def create_makine(request: Request):
    data = await request.json()
    makine_adi = data.get('makine_adi')
    if not makine_adi:
        raise HTTPException(status_code=400, detail="Makine adı zorunludur.")
    run_db_query("INSERT INTO makineler (makine_adi) VALUES (%s);", params=(makine_adi,))
    return {"message": "Makine başarıyla eklendi."}

@app.put("/api/makineler/{makine_id}")
async def update_makine(makine_id: int, request: Request):
    data = await request.json()
    makine_adi = data.get('makine_adi')
    if not makine_adi:
        raise HTTPException(status_code=400, detail="Makine adı zorunludur.")
    result = run_db_query("UPDATE makineler SET makine_adi = %s WHERE id = %s RETURNING id;", params=(makine_adi, makine_id), fetch="one")
    if result is None:
        raise HTTPException(status_code=404, detail="Makine bulunamadı.")
    return {"message": "Makine başarıyla güncellendi."}

@app.delete("/api/makineler/{makine_id}")
def delete_makine(makine_id: int):
    # Önce bu makinenin bir üretim emrinde kullanılıp kullanılmadığını kontrol et
    kullanim = run_db_query("SELECT id FROM uretim_emirleri WHERE atanan_makine_id = %s LIMIT 1;", params=(makine_id,), fetch="one")
    if kullanim:
        raise HTTPException(status_code=409, detail="Bu makine bir üretim emrine atandığı için silinemez.")
    
    result = run_db_query("DELETE FROM makineler WHERE id = %s RETURNING id;", params=(makine_id,), fetch="one")
    if result is None:
        raise HTTPException(status_code=404, detail="Makine bulunamadı.")
    return {"message": "Makine başarıyla silindi."}