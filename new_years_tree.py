"""
New Year's Tree for Desktops
Masaüstü için dönen 3D yılbaşı ağacı, kar ve ikonların üstünde biriken kar.

Kurulum :  pip install -r requirements.txt
Çalıştır:  python new_years_tree.py            (terminali kapatabilirsin)
Dene    :  python new_years_tree.py --demo     (sahte ikonlarla, normal pencerede)
Prova   :  python new_years_tree.py --party    (yeni yıla 15 saniye kalmış gibi)
Kapat   :  ağacın üstüne gel > çarpı, ya da tepsi simgesine sağ tık
Zaten açıkken bir daha çalıştırırsan kapanır.
"""
import ctypes
import gc
import json
import math
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")   # daha az bellek
import numpy as np  # noqa: E402
from PySide6.QtCore import QElapsedTimer, QLocale, QPointF, QRectF, QSharedMemory, QStandardPaths, Qt, QThread, QTimer
from PySide6.QtGui import (QAction, QActionGroup, QColor, QFont, QFontDatabase, QFontMetricsF, QIcon, QImage, QLinearGradient,
                           QPainter, QPainterPath, QPen,
                           QPixmap, QPixmapCache, QPolygonF, QRadialGradient)
from PySide6.QtWidgets import (QApplication, QMenu, QMessageBox,
                               QSystemTrayIcon, QWidget)

# ------------------------------------------------------------------ AYARLAR
KAR_SAYISI = 170          # ekrandaki tane sayısı
KAR_HIZI = 60             # ortalama düşme hızı (piksel/saniye)
BIRIKME = 1.6             # büyüdükçe kar daha çabuk birikir
IKON_KAR_MAX = 9          # ikon üstündeki en yüksek kar (piksel)
ZEMIN_KAR_MAX = 26        # görev çubuğunun üstündeki en yüksek kar
IKON_KAYDIR = 0           # kar ikonun üstünde havada duruyorsa artır (piksel)
GUNES_ESIGI = 0.7         # zemindeki kar bu kadar dolunca güneş açar (0-1)
GUNES_SURESI = 9          # kendi açan güneş kaç saniye kalsın (0: açmasın)
ERIME_SURESI = 5          # güneş açınca kar kaç saniyede erisin
AGAC_BOY = 300            # ilk boyu (sonra fare tekerleğiyle ayarlanır)
EN_KUCUK, EN_BUYUK = 140, 480
DONME_SURESI = 45         # bir tam tur kaç saniye (0: dönmesin)
AGAC_KARI = 0.07          # dallardaki kar (0: yok, 0.3: bembeyaz)
AGAC_SAGDA = True         # False: solda
ISIKLAR = ["#ff4d4d", "#ffd24d", "#4dc3ff", "#ff7ad9", "#7dff8a"]
PALET = ["#e63946", "#ffb703", "#fff3d6", "#2ec466", "#3aa7ff", "#8b5cf6",
         "#ff6fb5", "#ff7b2e"]    # düzenlerken seçilen renkler
ORTU_RENGI = "#c1121f"    # ağacın altındaki örtü
FPS = 24                  # prizdeyken akıcılık
PIL_FPS = 12              # pildeyken (düşük: daha az şarj yer)
AGAC_FPS = 10             # ağaç saniyede kaç kez yeniden çizilsin
CPU_SINIRI = 60           # işlemci bu yüzdeyi geçince süs durup bekler
KUTLAMA_SURESI = 10       # gece yarısı havai fişekler kaç saniye sürsün
BOSTA_DUR = 180           # bu kadar saniye dokunulmazsa dur
# --------------------------------------------------------------------------

# Ağaç modelleri: iğnenin koyu ve parlak rengi, içi, dallardaki kar
MODELLER = {
    "klasik": ((10, 62, 26), (92, 232, 84), (7, 38, 18), AGAC_KARI),
    "karli": ((12, 58, 34), (84, 190, 104), (8, 40, 24), .85),
    "beyaz": ((128, 146, 176), (250, 252, 255), (96, 112, 142), 0),
    "gece": ((10, 26, 74), (86, 146, 255), (8, 18, 48), .10),
    "isik": None,                              # iğnesiz: yalnızca ışık sarmalları
}
# Renk temaları: süsler, kurdeleler, örtü, hediye kutuları, kutu şeritleri
TEMALAR = {
    "renkli": (ISIKLAR, "#e11d2e", ORTU_RENGI,
               ["#d62839", "#2f6fde", "#f29f05", "#7b3fe4", "#12a594", "#e64593"],
               ["#ffe08a", "#f4f6ff", "#c1121f", "#ffd6f5", "#fff1b8", "#ffffff"]),
    "kirmizi": (["#d90429", "#ffc53d", "#ef233c", "#ffe3a3"], "#c1121f", "#a30f1c",
                ["#c1121f", "#e0a526", "#8f0d18", "#f1d08a", "#c1121f", "#e0a526"],
               ["#ffe08a", "#a30f1c"] * 3),
    "buz": (["#9bdcff", "#ffffff", "#4aa8ff", "#cfe9ff"], "#5bb5f5", "#24589c",
            ["#2f7fd6", "#dcefff", "#5bb5f5", "#24589c", "#a9d8fa", "#3d6fb8"],
               ["#ffffff", "#5bb5f5"] * 3),
    "altin": (["#ffcf5c", "#fff6e0", "#f0b429", "#ffe7a8"], "#e0a526", "#f3e7cf",
              ["#e0a526", "#fff3d6", "#c98f1b", "#f7dfa5", "#e0a526", "#fff3d6"],
               ["#fffaf0", "#e0a526"] * 3),
    "seker": (["#ff8fc4", "#ffffff", "#ff5fa2", "#c9a7ff"], "#ff6fb5", "#e0508f",
              ["#ff6fb5", "#b48cff", "#ffc2de", "#ff8fa3", "#9ad8ff", "#ff6fb5"],
               ["#ffffff"] * 6),
}

IKON_PAY = 4              # öğenin üstüyle ikon resmi arası (100% ölçekte piksel)
SUTUN = 3                 # birikme haritasının sütun genişliği (piksel)
ESKI_KAYIT = Path.home() / ".yilbasi.json"
KLASOR = Path(os.environ.get("APPDATA") or Path.home() / ".config") / "NewYearsTree"
KAYIT = KLASOR / "ayarlar.json"         # seçtiğin renkler, ağacın yeri
SIMGE = KLASOR / "simge.ico"            # kısayolun simgesi
KISAYOL = KLASOR / "kisayol.txt"        # kısayolun gösterdiği dosya
GUNLUK = KLASOR / "hata.log"            # arka planda çıkan hatalar
AD = "New Year's Tree"

METIN = {
    "tr": {
        "isik": "Işıkları aç/kapat", "don": "Ağacı durdur/döndür",
        "kose": "Ağacı köşeye al (sol/sağ)", "hava": "Güneş / kar",
        "temizle": "Karı temizle", "kisayol": "Masaüstüne kısayol koy",
        "cik": "Çıkış",
        "kisayol_sor": "Masaüstüne aç/kapa kısayolu koyayım mı?\n\n"
                       "Çift tıklayınca ağaç açılır, bir daha çift tıklayınca kapanır.",
        "sayac": "Geri sayımı göster/gizle", "prova": "Havai fişeği dene",
        "kalan_gun": "{yil}'e {g} gün {s} saat", "kalan": "{yil}'e {sure}",
        "mutlu": "Mutlu Yıllar",
        "ipucu_boyut": "Tekerlek: boyut  ·  Sürükle: taşı",
        "buyut": "Ağacı büyüt", "kucult": "Ağacı küçült",
        "ipucu": "Süse tıkla ya da sağdan tür seç",
        "ipucu_hepsi": "Soldan renk seç: hepsi değişir",
        "model": "Ağaç modeli", "tema": "Renk teması", "rehber": "Nasıl kullanılır?",
        "m_klasik": "Klasik", "m_karli": "Karlı", "m_beyaz": "Beyaz",
        "m_gece": "Gece mavisi", "m_isik": "Işıktan ağaç",
        "t_renkli": "Rengârenk", "t_kirmizi": "Kırmızı ve altın", "t_buz": "Buz mavisi",
        "t_altin": "Altın ve beyaz", "t_seker": "Şeker pembesi",
        "t_benim": "Kendi renklerim",
        "r_baslik": "Hoş geldin",
        "r_alt": "Ağacın masaüstünde, açık pencerelerin arkasında.",
        "r_satir": [
            ("fare", "Ağacın üstüne gel", "Düğmeler yalnızca o zaman görünür."),
            ("gunes", "Kar ve güneş", "Güneşe bas, biriken kar erisin."),
            ("kalem", "Kendin süsle", "Kaleme bas, bir renk seç, süse tıkla."),
            ("hediye", "Hediyeleri aç", "Kutulara tıkla, içlerinde sürpriz var."),
            ("tasi", "Taşı ve boyutlandır", "Sürükleyerek taşı, tekerlekle büyüt."),
            ("menu", "Daha fazlası sağ tıkta", "Ağaç modelleri, renk temaları ve bu rehber."),
        ],
        "r_son": "Yılbaşı gecesi bilgisayarın açıksa havai fişekler seni bekliyor.",
        "r_tamam": "Başlayalım",
        "dilek": ["Yeni yıl sana iyi gelsin", "Güzel haberler yolda",
                  "Bu yıl gönlünce olsun", "Kahven sıcak, keyfin yerinde olsun",
                  "Bir dilek tut, bizden sana", "Emeklerinin karşılığını al",
                  "Sevdiklerin hep yanında olsun", "Bol kahkahalı bir yıl olsun",
                  "Cesaretin hiç eksilmesin", "Küçük mutluluklar seni bulsun"],
    },
    "en": {
        "isik": "Lights on/off", "don": "Stop/spin the tree",
        "kose": "Move to corner (left/right)", "hava": "Sun / snow",
        "temizle": "Clear snow", "kisayol": "Add desktop shortcut",
        "cik": "Quit",
        "kisayol_sor": "Add an on/off shortcut to your desktop?\n\n"
                       "Double-click it to open the tree, double-click again to close it.",
        "sayac": "Show/hide countdown", "prova": "Preview the fireworks",
        "kalan_gun": "{g}d {s}h to {yil}", "kalan": "{sure} to {yil}",
        "mutlu": "Happy New Year",
        "ipucu_boyut": "Scroll to resize, drag to move",
        "buyut": "Bigger tree", "kucult": "Smaller tree",
        "ipucu": "Click an ornament, or pick a type on the right",
        "ipucu_hepsi": "Pick a color on the left to change them all",
        "model": "Tree style", "tema": "Color theme", "rehber": "How to use",
        "m_klasik": "Classic", "m_karli": "Snowy", "m_beyaz": "White",
        "m_gece": "Midnight blue", "m_isik": "Tree of lights",
        "t_renkli": "Colorful", "t_kirmizi": "Red and gold", "t_buz": "Icy blue",
        "t_altin": "Gold and white", "t_seker": "Candy pink",
        "t_benim": "My own colors",
        "r_baslik": "Welcome",
        "r_alt": "Your tree is on the desktop, behind your open windows.",
        "r_satir": [
            ("fare", "Hover over the tree", "Its buttons appear only then."),
            ("gunes", "Snow and sun", "Press the sun to melt the snow."),
            ("kalem", "Make it yours", "Press the pencil, pick a color, click an ornament."),
            ("hediye", "Open the gifts", "Click a box to find a little surprise."),
            ("tasi", "Move and resize", "Drag to move, scroll to resize."),
            ("menu", "Right-click for more", "Tree styles, color themes and this guide."),
        ],
        "r_son": "Leave your PC on at midnight on New Year's Eve for the fireworks.",
        "r_tamam": "Let's start",
        "dilek": ["May the new year be kind to you", "Good news is on its way",
                  "May this year be all yours", "Warm coffee, happy heart",
                  "Make a wish, this one is yours", "May your hard work pay off",
                  "May your loved ones stay close", "Here's to a year of laughter",
                  "May you always be brave", "May small joys find you"],
    },
}


def yazi(anahtar):
    """Bilgisayarın dili Türkçeyse Türkçe, değilse İngilizce."""
    dil = "tr" if QLocale.system().language() == QLocale.Language.Turkish else "en"
    return METIN[dil][anahtar]


# ----------------------------------------------------------------- Yeni yıl
SAAT_FARKI = timedelta(0)               # --party provası için


def simdi():
    """Bilgisayarın kendi saati. İnternete sorulmaz."""
    return datetime.now() + SAAT_FARKI


def yila_kalan():
    """(gelecek yıl, saniye)"""
    an = simdi()
    return an.year + 1, (datetime(an.year + 1, 1, 1) - an).total_seconds()


def sayac_metni():
    """Ağacın altındaki yazı; mevsimi değilse boş."""
    an = simdi()
    if an.month == 1 and an.day <= 3:
        return f"{yazi('mutlu')} {an.year}"
    if an.month != 12:
        return ""
    yil, sn = yila_kalan()
    sn = math.ceil(sn)
    if sn >= 86400:
        return ek(yazi("kalan_gun").format(yil=yil, g=sn // 86400, s=sn % 86400 // 3600), yil)
    return ek(yazi("kalan").format(
        yil=yil, sure=f"{sn // 3600:02}:{sn % 3600 // 60:02}:{sn % 60:02}"), yil)


def ek(metin, yil):
    """2027'ye, 2028'e, 2029'a: Türkçe ek son sözcüğe uyar."""
    if yil % 10:
        e = {1: "e", 2: "ye", 3: "e", 4: "e", 5: "e", 6: "ya", 7: "ye",
             8: "e", 9: "a"}[yil % 10]
    else:
        e = {0: "e", 1: "a", 2: "ye", 3: "a", 4: "a", 5: "ye", 6: "a", 7: "e",
             8: "e", 9: "a"}[yil // 10 % 10]
    return metin.replace("'e ", f"'{e} ")


# ------------------------------------------- Windows'tan ikon konumlarını al
def com_metot(sira, *tipler):
    """Bir COM nesnesinin sira numaralı metodu."""
    return ctypes.WINFUNCTYPE(ctypes.c_long, *tipler)(sira, "m")


def guid(yazi_):
    a, b, c, d, e = yazi_.split("-")
    ham = (int(a, 16).to_bytes(4, "little") + int(b, 16).to_bytes(2, "little")
           + int(c, 16).to_bytes(2, "little") + bytes.fromhex(d + e))
    return (ctypes.c_ubyte * 16)(*ham)


def ikonlari_bul():
    """Masaüstü ikonları: (ad, x, y, kenar). x, y fiziksel piksel (ikon
    resminin sol üstü), kenar 96 dpi'daki boyu.

    Windows'un bu iş için sunduğu arayüzü (IFolderView) kullanır: masaüstü
    penceresini bulur, içindeki öğelerin yerini sorar. Başka bir programın
    belleğine dokunmaz.
    """
    from ctypes import wintypes as w
    P, vp = ctypes.POINTER, ctypes.c_void_p
    ole, sh = ctypes.WinDLL("ole32"), ctypes.WinDLL("shell32")
    shl, u = ctypes.WinDLL("shlwapi"), ctypes.WinDLL("user32")
    ole.CoCreateInstance.argtypes = [vp, vp, w.DWORD, vp, P(vp)]
    ole.CoTaskMemFree.argtypes, ole.CoTaskMemFree.restype = [vp], None
    shl.StrRetToBufW.argtypes = [vp, vp, w.LPWSTR, w.UINT]
    u.ClientToScreen.argtypes = [w.HWND, P(w.POINT)]
    u.FindWindowExW.argtypes = [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]
    u.FindWindowExW.restype = w.HWND
    u.IsWindowVisible.argtypes = [w.HWND]

    sorgula, birak = com_metot(0, vp, P(vp)), com_metot(2)
    acik = []                                  # iş bitince bırakılacaklar

    def al(cagri, *a):
        cikti = vp()
        if cagri(*a, ctypes.byref(cikti)) != 0 or not cikti:
            raise OSError("masaüstü görünümüne ulaşılamadı")
        acik.append(cikti)
        return cikti

    try:
        pencereler = al(ole.CoCreateInstance,
                        guid("9BA05972-F6A8-11CF-A442-00A0C90A8F39"), None, 0x17,
                        guid("85CB6900-4D95-11CF-960C-0080C7F4EE85"))
        # VARIANT'lar: masaüstü klasörü (VT_I4, 0) ve boş
        bos1, bos2 = (ctypes.c_uint64 * 3)(3), (ctypes.c_uint64 * 3)()
        hwnd = ctypes.c_long()
        bul = com_metot(15, vp, vp, ctypes.c_int, P(ctypes.c_long), ctypes.c_int, P(vp))
        masa = al(bul, pencereler, bos1, bos2, 8, ctypes.byref(hwnd), 1)
        hizmet = al(sorgula, masa, guid("6D5140C1-7436-11CE-8034-00AA006009FA"))
        tarayici = al(com_metot(3, vp, vp, P(vp)), hizmet,
                      guid("4C96BE40-915C-11CF-99D3-00AA004AE837"),
                      guid("000214E2-0000-0000-C000-000000000046"))
        gorunum = al(com_metot(15, P(vp)), tarayici)
        klasor = al(sorgula, gorunum, guid("1AF3A467-214F-4298-908E-06B03E0B39F9"))
        kabuk = al(lambda c: sh.SHGetDesktopFolder(c))

        # Konumlar ikon listesinin sol üstüne göre: onu ekran konumuna çevir
        ust = w.HWND()
        com_metot(3, P(w.HWND))(gorunum, ctypes.byref(ust))
        liste = u.FindWindowExW(ust, None, "SysListView32", None) or ust
        if not u.IsWindowVisible(liste):       # "Masaüstü simgelerini göster" kapalı
            return []
        kose = w.POINT(0, 0)
        u.ClientToScreen(liste, ctypes.byref(kose))

        kip, kenar, adet = ctypes.c_int(), ctypes.c_int(48), ctypes.c_int()
        com_metot(36, P(ctypes.c_int), P(ctypes.c_int))(
            klasor, ctypes.byref(kip), ctypes.byref(kenar))
        com_metot(7, w.UINT, P(ctypes.c_int))(klasor, 2, ctypes.byref(adet))
        ogeyi_al = com_metot(6, ctypes.c_int, P(vp))
        yeri = com_metot(11, vp, P(w.POINT))
        adi = com_metot(11, vp, w.DWORD, vp)
        sonuc = []
        for i in range(adet.value):
            oge = vp()
            if ogeyi_al(klasor, i, ctypes.byref(oge)) != 0 or not oge:
                continue
            try:
                yer, ham = w.POINT(), (ctypes.c_uint64 * 40)()
                ad = ctypes.create_unicode_buffer(261)
                if yeri(klasor, oge, ctypes.byref(yer)) != 0:
                    continue
                if adi(kabuk, oge, 1, ham) == 0:
                    shl.StrRetToBufW(ham, oge, ad, 260)
                sonuc.append((ad.value, yer.x + kose.x, yer.y + kose.y, kenar.value))
            finally:
                ole.CoTaskMemFree(oge)
        return sonuc
    finally:
        for nesne in reversed(acik):
            birak(nesne)


def ikon_sekilleri():
    """Masaüstündeki her öğenin adı -> ikon resminin saydamlık haritası.

    Windows kabuğuna (shell) masaüstünde ne olduğunu ve her birinin ikonunu
    soruyoruz. Saydam olmayan pikseller ikonun gerçek şeklini veriyor.
    """
    from ctypes import wintypes as w
    P, vp = ctypes.POINTER, ctypes.c_void_p
    sh, shl = ctypes.WinDLL("shell32"), ctypes.WinDLL("shlwapi")
    ole, u, g = (ctypes.WinDLL(d) for d in ("ole32", "user32", "gdi32"))

    metot = com_metot
    birak = metot(2)
    say = metot(4, w.HWND, w.DWORD, P(vp))
    sonraki = metot(3, w.ULONG, P(vp), P(w.ULONG))
    ad_al = metot(11, vp, w.DWORD, vp)
    ikon_al = metot(10, ctypes.c_int, w.UINT, P(vp))

    class SHFILEINFO(ctypes.Structure):
        _fields_ = [("hIcon", vp), ("iIcon", ctypes.c_int), ("attr", w.DWORD),
                    ("ad", w.WCHAR * 260), ("tip", w.WCHAR * 80)]

    class ICONINFO(ctypes.Structure):
        _fields_ = [("fIcon", w.BOOL), ("x", w.DWORD), ("y", w.DWORD),
                    ("maske", vp), ("renk", vp)]

    class BASLIK(ctypes.Structure):
        _fields_ = [("boyut", w.DWORD), ("en", w.LONG), ("boy", w.LONG),
                    ("duzlem", w.WORD), ("bit", w.WORD), ("kalan", w.DWORD * 6),
                    ("renkler", w.DWORD * 4)]

    sh.SHGetFileInfoW.argtypes = [vp, w.DWORD, vp, w.UINT, w.UINT]
    sh.SHGetFileInfoW.restype = ctypes.c_size_t
    sh.SHGetImageList.argtypes = [ctypes.c_int, vp, P(vp)]
    shl.StrRetToBufW.argtypes = [vp, vp, w.LPWSTR, w.UINT]
    ole.CoTaskMemFree.argtypes = [vp]
    ole.CoTaskMemFree.restype = None
    u.GetIconInfo.argtypes = [vp, vp]
    u.DestroyIcon.argtypes = [vp]
    u.GetDC.argtypes, u.GetDC.restype = [w.HWND], vp
    u.ReleaseDC.argtypes = [w.HWND, vp]
    g.GetDIBits.argtypes = [vp, vp, w.UINT, w.UINT, vp, vp, w.UINT]
    g.DeleteObject.argtypes = [vp]

    def saydamlik(hicon):
        bilgi = ICONINFO()
        if not u.GetIconInfo(hicon, ctypes.byref(bilgi)):
            return None
        dc = u.GetDC(None)
        try:
            if not bilgi.renk:
                return None
            b = BASLIK(boyut=40)
            if not g.GetDIBits(dc, bilgi.renk, 0, 0, None, ctypes.byref(b), 0):
                return None
            en, boy = b.en, abs(b.boy)

            def oku(bitmap):
                h = BASLIK(boyut=40, en=en, boy=-boy, duzlem=1, bit=32)
                veri = np.zeros((boy, en, 4), np.uint8)
                g.GetDIBits(dc, bitmap, 0, boy, veri.ctypes.data,
                            ctypes.byref(h), 0)
                return veri

            alfa = oku(bilgi.renk)[..., 3]
            if not alfa.any():                 # eski tip ikon: maskeye bak
                alfa = 255 - oku(bilgi.maske)[..., 0]
            return alfa
        finally:
            u.ReleaseDC(None, dc)
            for bitmap in (bilgi.renk, bilgi.maske):
                if bitmap:
                    g.DeleteObject(bitmap)

    # 48 piksellik sistem ikon listesi
    iid = (ctypes.c_ubyte * 16)(0x26, 0x59, 0xEB, 0x46, 0x2E, 0x58, 0x17, 0x40,
                                0x9F, 0xDF, 0xE8, 0x99, 0x8D, 0xAA, 0x09, 0x50)
    masaustu, liste, sayac = vp(), vp(), vp()
    if sh.SHGetImageList(2, iid, ctypes.byref(liste)) < 0:
        return {}
    if sh.SHGetDesktopFolder(ctypes.byref(masaustu)) < 0:
        return {}
    sekiller = {}
    if say(masaustu, None, 0x20 | 0x40 | 0x80, ctypes.byref(sayac)) == 0:
        while True:
            oge, adet = vp(), w.ULONG()
            if sonraki(sayac, 1, ctypes.byref(oge), ctypes.byref(adet)) != 0:
                break
            try:
                ham = (ctypes.c_uint64 * 40)()
                ad = ctypes.create_unicode_buffer(261)
                if ad_al(masaustu, oge, 1, ham) < 0:
                    continue
                shl.StrRetToBufW(ham, oge, ad, 260)
                bilgi, hicon = SHFILEINFO(), vp()
                if not sh.SHGetFileInfoW(oge, 0, ctypes.byref(bilgi),
                                         ctypes.sizeof(bilgi), 0x8 | 0x4000):
                    continue
                if ikon_al(liste, bilgi.iIcon, 1, ctypes.byref(hicon)) < 0 or not hicon:
                    continue
                alfa = saydamlik(hicon)
                u.DestroyIcon(hicon)
                if alfa is not None:
                    sekiller[ad.value] = alfa
            finally:
                ole.CoTaskMemFree(oge)
        birak(sayac)
    birak(masaustu)
    return sekiller


# ------------------------------------------------------------- Kar birikmesi
class Yuzey:
    """Karın konabileceği bir yüzey: ikonun üst hattı ya da zemin.

    taban: her sütunda yüzeyin y değeri. İkonlarda ikonun şeklini izler.
    """

    def __init__(self, sol, taban, sutun, sinir, ikon):
        self.sol, self.adim, self.ikon = sol, sutun, ikon
        self.taban, self.sinir = taban, sinir
        self.sag = sol + sutun * len(taban)
        self.h = [0.0] * len(taban)
        # Karın ikonun üstüne sarkan alt kenarı düz olmasın
        self.sarkma = [.55 + .35 * math.sin(i * .9 + sol) for i in range(len(taban))]

    def sutun(self, x):
        return min(len(self.h) - 1, max(0, int((x - self.sol) / self.adim)))

    def kondu_mu(self, x, y):
        if not self.sol <= x <= self.sag:
            return False
        i = self.sutun(x)
        return self.taban[i] - self.h[i] <= y <= self.taban[i] + 9

    def dolu_mu(self, x):
        i = self.sutun(x)
        return self.ikon and self.h[i] >= self.sinir[i] * .93

    def kayma_yonu(self, x):
        """Tane yamaç aşağı kayar; düz yerde yakın kenara gider."""
        i = self.sutun(x)
        sol = self.taban[max(0, i - 3)] - self.h[max(0, i - 3)]
        sag = self.taban[min(len(self.h) - 1, i + 3)] - self.h[min(len(self.h) - 1, i + 3)]
        if abs(sag - sol) > 1:
            return 1 if sag > sol else -1
        return 1 if x > (self.sol + self.sag) / 2 else -1

    def eri(self, miktar):
        """miktar: bu karede erimesi gereken oran."""
        self.h = [max(0.0, h - s * miktar * (.8 + .6 * k))
                  for h, s, k in zip(self.h, self.sinir, self.sarkma)]

    def ekle(self, x, r):
        orta = self.sutun(x)
        for uzak, oran in ((0, 1), (-1, .7), (1, .7), (-2, .35), (2, .35)):
            i = orta + uzak
            if 0 <= i < len(self.h):
                self.h[i] = min(self.sinir[i],
                                self.h[i] + r * 0.4 * oran * BIRIKME)
        # Sivri tepeler yanlara kaysın
        for i in range(max(1, orta - 4), min(len(self.h) - 1, orta + 5)):
            ort = (self.h[i - 1] + self.h[i + 1]) / 2
            self.h[i] = min(self.sinir[i], self.h[i] + (ort - self.h[i]) * 0.25)

    def ciz(self, p):
        if max(self.h) < 0.4:
            return
        n = len(self.h)
        ust = [QPointF(self.sol + (i + .5) * self.adim, self.taban[i] - self.h[i])
               for i in range(n)]
        if self.ikon:                          # kar şapka gibi ikona sarılsın
            alt = [QPointF(q.x(), self.taban[i] + min(1.2, self.h[i])
                           + self.h[i] * self.sarkma[i])
                   for i, q in enumerate(ust)]
        else:
            alt = [QPointF(0, self.taban[0] + 1), QPointF(self.sag, self.taban[-1] + 1)]
            ust = [QPointF(0, ust[0].y()), *ust, QPointF(self.sag, ust[-1].y())]
        yol = QPainterPath(ust[0])
        for liste in (ust, alt[::-1]):
            yol.lineTo(liste[0])
            for q1, q2 in zip(liste, liste[1:]):
                yol.quadTo(q1, (q1 + q2) / 2)
            yol.lineTo(liste[-1])
        yol.closeSubpath()
        p.setPen(Qt.NoPen)                     # altta ince mavi gölge, üstte kar
        p.setBrush(QColor(120, 150, 190, 150))
        p.drawPath(yol.translated(0, .9))
        p.setBrush(QColor(250, 252, 255, 252))
        p.drawPath(yol)


def zemin_yuzeyi(en, y):
    n = max(4, en // SUTUN + 1)
    return Yuzey(0, [y] * n, SUTUN,
                 [ZEMIN_KAR_MAX * (.75 + .25 * math.sin(i * .07)) for i in range(n)],
                 False)


def ikon_yuzeyleri(sol, ust, kenar, alfa):
    """İkonun şeklinden, karın tutunacağı üst hatları çıkarır."""
    adim = 2
    n = max(6, int(kenar / adim))
    if isinstance(alfa, tuple):                # (sıkıştırılmış, boy, en)
        alfa = np.unpackbits(alfa[0], axis=1, count=alfa[2]) * np.uint8(255)
    if alfa is None:                           # şekli bulunamadı: yuvarlak köşe
        alfa = np.zeros((32, 32), np.uint8)
        alfa[5:30, 5:27] = 255
        alfa[5, 5] = alfa[5, 26] = 0
    boy, en = alfa.shape
    tepe = []
    for i in range(n):
        dolu = np.flatnonzero(alfa[:, min(en - 1, int((i + .5) / n * en))] > 90)
        t = dolu[0] / boy if len(dolu) else 1
        tepe.append(t * kenar if t < .7 else None)

    # Yükseklik birden değişiyorsa ayrı bir çıkıntı say
    parcalar, simdiki = [], []
    for i, t in enumerate(tepe):
        if simdiki and (t is None or abs(t - tepe[i - 1]) > kenar * .13):
            parcalar.append(simdiki)
            simdiki = []
        if t is not None:
            simdiki.append(i)
    if simdiki:
        parcalar.append(simdiki)

    sonuc = []
    for parca in parcalar:
        m = len(parca)
        if m < 3:
            continue
        t = [tepe[i] for i in parca]
        t = [sum(t[max(0, i - 1):i + 2]) / len(t[max(0, i - 1):i + 2])
             for i in range(m)]
        en_cok = min(IKON_KAR_MAX, m * adim * .32)
        sinir = []
        for i in range(m):
            egim = abs(t[min(m - 1, i + 1)] - t[max(0, i - 1)]) / (2 * adim)
            sinir.append(en_cok * math.sin(math.pi * (i + .5) / m) ** .45
                         * max(0, min(1, 1.3 - egim * .75)))   # dik yerde az
            # Çentik/girinti: iki yanı da daha yüksekse kar orada tutunur
            girinti = t[i] - max(min(t[:i + 1]), min(t[i:]))
            sinir[-1] += min(girinti, kenar * .2)
        sonuc.append(Yuzey(sol + parca[0] * adim,
                           [ust + q + IKON_KAYDIR for q in t], adim, sinir, True))
    return sonuc


class Tane:
    def __init__(self, gen, yuk):
        self.yenile(gen)
        self.y = random.uniform(-yuk * 0.3, yuk)

    def yenile(self, gen):
        self.x = random.uniform(-20, gen + 20)
        self.y = random.uniform(-40, -5)
        self.r = random.uniform(1.0, 3.2)
        self.hiz = KAR_HIZI * (0.5 + self.r / 3)
        self.faz = random.uniform(0, math.tau)
        self.bekle = False
        self.kay = None                        # üstünde kaydığı yüzey ve yön


# ------------------------------------------------------------------ 3D ağaç
# Eksenler: x sağa, y yukarı, z bize doğru. Ağacın boyu 1 birim.
EGIM = math.radians(11)   # ağaca hafif yukarıdan bakıyoruz


def dal_boyu(t):
    """t: 0 dip, 1 tepe. Katlı bir koni; her katın altı dışarı taşar."""
    return (0.37 * (1 - t) ** 0.9 + 0.012) * (1.10 - 0.24 * ((t * 6.5) % 1))


class Zar:
    """numpy.random yerine küçük bir rastgele sayı üretici (SplitMix64).

    numpy.random şifreleme kitaplıklarını da yüklüyor; bize birkaç MB'a patlar.
    """
    def __init__(self, tohum):
        self.yer = tohum * 1_000_003

    def random(self, boyut):
        n = int(np.prod(boyut))
        z = np.arange(self.yer + 1, self.yer + n + 1, dtype=np.uint64)
        self.yer += n
        z *= np.uint64(0x9E3779B97F4A7C15)     # taşma bilerek: 2^64'e göre kalan
        for kay, carp in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)):
            z ^= z >> np.uint64(kay)
            z *= np.uint64(carp)
        z ^= z >> np.uint64(31)
        return ((z >> np.uint64(40)).astype(np.float32) / 2 ** 24).reshape(boyut)

    def uniform(self, az, cok, boyut):
        return az + (cok - az) * self.random(boyut)

    def normal(self, sapma, boyut):
        return (sapma * np.sqrt(-2 * np.log(1 - self.random(boyut)))
                * np.cos(math.tau * self.random(boyut)))


def dallari_uret(zar, model="klasik"):
    """Bütün iğneleri nokta bulutu olarak üretir: konumlar ve renkler.

    Bellekte iz bırakmamak için dalları azar azar işler.
    """
    if MODELLER[model] is None:
        return isik_sarmali(zar)
    koyu, acik, icrenk, kar = MODELLER[model]
    koyu, acik = np.array(koyu, np.float32), np.array(acik, np.float32)
    n, igne, nokta, m = 1500, 13, 4, 16000     # dal, dal başına iğne, iğne başına nokta
    P = np.empty((m + n * igne * nokta, 3), np.float32)
    C = np.empty(P.shape, np.uint8)

    # Dalların arasından arkası görünmesin diye içine koyu bir koni
    t, a = 1 - np.sqrt(zar.random(m)), zar.uniform(0, math.tau, m)
    r = dal_boyu(t) * .62
    P[:m, 0], P[:m, 1], P[:m, 2] = np.cos(a) * r, .11 + .80 * t, np.sin(a) * r
    C[:m] = icrenk

    u, yer = np.linspace(0, 1, nokta, dtype=np.float32), m
    for bas in range(0, n, 100):
        q = min(100, n - bas)
        t = 1 - np.sqrt(zar.random(q))         # aşağıda daha çok dal
        A = (np.arange(bas, bas + q) * 2.39996)[:, None, None]   # altın açı: eşit dağılım
        boy = dal_boyu(t) * zar.uniform(.85, 1.08, q)
        k = zar.uniform(.35, 1, (q, igne))     # iğne dalın neresinde
        yon = zar.normal(.017, (q, igne, 3))
        r = (boy[:, None] * k)[..., None] + u * .014
        y = (.13 + .80 * t)[:, None] - .16 * boy[:, None] * k ** 2
        son = yer + q * igne * nokta
        P[yer:son, 0] = (np.cos(A) * r + yon[..., 0:1] * u).ravel()
        P[yer:son, 1] = (y[..., None] + yon[..., 1:2] * u).ravel()
        P[yer:son, 2] = (np.sin(A) * r + yon[..., 2:3] * u).ravel()

        # İçerisi koyu, dal uçları parlak
        parlak = np.clip(((k - .35) / .65) ** 1.5 * zar.uniform(.6, 1.15, k.shape), 0, 1)
        parlak = np.repeat(parlak.ravel(), nokta)[:, None]
        C[yer:son] = koyu * (1 - parlak) + acik * parlak
        # Kar az ise serpiştir, çoksa dalın ucuna doğru yığ
        pay = kar * k * 1.5 if kar < .3 else kar * k ** 2.2
        C[yer:son][np.repeat((zar.random(k.shape) < pay).ravel(), nokta)] = (226, 238, 250)
        yer = son
    return P, C


def isik_sarmali(zar):
    """İğne yerine ağacın biçimini çizen, iç içe dolanan ışık telleri."""
    P, C = [], []
    for tel, renk, n in ((0, (255, 214, 120), 11000), (.5, (255, 240, 205), 11000),
                         (None, (255, 226, 160), 2600)):      # son: uçuşan tozlar
        t = 1 - np.sqrt(zar.random(n))
        r = .36 * (1 - t) ** .95 + .008
        if tel is None:
            a = zar.uniform(0, math.tau, n)
            r = r * zar.uniform(.3, 1.04, n)
        else:
            a = (t * 7.5 + tel) * math.tau
        P.append(np.stack([np.cos(a) * r, .10 + .83 * t, np.sin(a) * r], -1)
                 + zar.normal(.0028, (n, 3)))
        C.append(np.array(renk) * zar.uniform(.72, 1, (n, 1)))
    return np.vstack(P).astype(np.float32), np.vstack(C).astype(np.uint8)


class Agac:
    def __init__(self, boy):
        self.isik_acik = True
        self.parti = False                     # yeni yılda ışıklar coşar
        self.kat = 2                           # 2 kat çözünürlükte hesapla
        self.tuval = None
        self.boyutla(boy)
        self.model_sec("klasik")
        self.ortu_rengi = ORTU_RENGI
        self.acilan = None                     # açık hediye: [hediye, kapak 0-1]

        zar = random.Random(4)
        # Toplar ve ışıklar dalların ucunda, sarmal dizili
        self.susler = []
        for i in range(120):
            t = 1 - .95 * math.sqrt(1 - (i + .5) / 120 * .985)
            r = dal_boyu(t) * 1.0
            a = i * 2.39996 + zar.uniform(-.2, .2)
            y = .13 + .80 * t - .16 * r + zar.uniform(-.01, .01)
            tur = "top" if i % 3 == 0 else "isik"
            if i < 106:                        # tepeye büyük süs sığmaz
                tur = {4: "kurabiye", 8: "kurdele"}.get(i % 10, tur)
            renk = {"kurabiye": "#e63946", "kurdele": "#e11d2e"}.get(
                tur) or zar.choice(ISIKLAR)
            self.susler.append([math.cos(a) * r, y, math.sin(a) * r, tur, renk, i])
        self.ekranda = []                      # fareyle seçmek için: (x, y, r, süs)
        # Hediyeler: açı, uzaklık, en, boy, kutu rengi, kurdele rengi
        self.hediyeler = [
            [0.3, .27, .105, .10, "#d62839", "#ffe08a"],
            [1.15, .30, .085, .075, "#2f6fde", "#f4f6ff"],
            [2.75, .27, .10, .12, "#f29f05", "#c1121f"],
            [3.6, .28, .11, .085, "#7b3fe4", "#ffd6f5"],
            [4.4, .27, .09, .11, "#12a594", "#fff1b8"],
            [5.3, .28, .105, .085, "#e64593", "#ffffff"],
        ]
        self.ayi_aci = 1.95
        self.parilti = [(zar.uniform(.03, .97), zar.uniform(.03, .85),
                         zar.uniform(0, 6), zar.uniform(.010, .022))
                        for _ in range(16)]

    def model_sec(self, model):
        self.model = model
        self.P, self.C = dallari_uret(Zar(7), model)

    def tema_giydir(self, tema):
        suslar, kurdele, self.ortu_rengi, kutular, seritler = TEMALAR[tema]
        zar = random.Random(4)
        for sus in self.susler:
            sus[4] = {"kurdele": kurdele, "kurabiye": suslar[0]}.get(
                sus[3]) or zar.choice(suslar)
        for h, renk, serit in zip(self.hediyeler, kutular, seritler):
            h[4], h[5] = renk, serit

    def boyutla(self, boy):
        self.boy = boy
        self.gen, self.yuk = int(boy * 1.08), int(boy * 1.18)
        self.W, self.H = self.gen * self.kat, self.yuk * self.kat

    # --- 3 boyuttan ekrana
    def izdusum(self, x, y, z, a):
        """Noktayı a kadar döndürür; ekran x, ekran y ve derinlik döndürür."""
        c, s = math.cos(a), math.sin(a)
        x, z = x * c + z * s, z * c - x * s
        ce, se = math.cos(EGIM), math.sin(EGIM)
        y, z = y * ce - z * se, y * se + z * ce
        buyut = 1 + z * .22                    # yakındaki biraz daha büyük
        return (self.gen / 2 + x * buyut * self.boy,
                self.yuk - self.boy * (.105 + y * buyut * .98), z)

    def dallar(self, a):
        x, y, z = self.izdusum(self.P[:, 0], self.P[:, 1], self.P[:, 2], a)
        # Işık sol üstten ve önden geliyor
        yan = (x / self.gen - .5)
        golge = np.clip(.80 + z * 1.0 - yan * .55, .32, 1.3)
        if self.model == "isik":               # ışık gölgede kalmaz
            golge = np.clip(.85 + z * .6, .45, 1.05)
        deger = np.full(len(z), 0xFF000000, np.uint32)
        for kanal, kay in ((0, 16), (1, 8), (2, 0)):     # tek tek: daha az bellek
            deger |= np.minimum(self.C[:, kanal] * golge, 255).astype(np.uint32) << kay
        sira = np.argsort(z)                   # uzaktan yakına: yakındaki örter
        xi = np.clip((x[sira] * self.kat).astype(np.int32), 0, self.W - 2)
        yi = np.clip((y[sira] * self.kat).astype(np.int32), 0, self.H - 2)
        yer, deger = yi * self.W + xi, deger[sira]
        tuval = self.tuval                      # her karede yeniden ayırma
        if tuval is None or len(tuval) != self.W * self.H:
            tuval = self.tuval = np.empty(self.W * self.H, np.uint32)
        tuval.fill(0)
        for kay in (self.W + 1, self.W, 1, 0):  # her nokta 2x2 piksel
            tuval[yer + kay] = deger
        return QImage(tuval.data, self.W, self.H, self.W * 4,
                      QImage.Format_ARGB32_Premultiplied)

    # --- parçalar
    @staticmethod
    def kure(p, x, y, r, renk, saydam=1.0):
        g = QRadialGradient(x - r * .35, y - r * .4, r * 1.5)
        renk = QColor(renk)
        g.setColorAt(0, renk.lighter(185))
        g.setColorAt(.35, renk)
        g.setColorAt(1, renk.darker(260))
        p.setOpacity(saydam)
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(x, y), r, r)
        p.setOpacity(1)

    def kutu(self, p, a, aci, uzak, en, boy, renk, kurdele, kapak=0.0):
        mx, mz, e = math.cos(aci) * uzak, math.sin(aci) * uzak, en / 2
        don = aci * 1.7                        # kutular farklı yönlere baksın

        def nokta(u, y, v):
            x = mx + (u * math.cos(don) - v * math.sin(don)) * e
            z = mz + (u * math.sin(don) + v * math.cos(don)) * e
            q = self.izdusum(x, y * boy, z, a)
            return QPointF(q[0], q[1])

        def yuz(f, isik):
            # f(u, v): yüzün üstündeki nokta. Kurdele ortadan geçen şerit.
            for (u0, u1), r in (((-1, 1), renk), ((-.17, .17), kurdele)):
                p.setBrush(QColor(r).darker(int(100 / isik)))
                p.drawPolygon(QPolygonF([f(u0, 0), f(u1, 0), f(u1, 1), f(u0, 1)]))

        p.setPen(Qt.NoPen)
        yanlar = [((0, 1), lambda u, v: nokta(u, v, 1)),
                  ((0, -1), lambda u, v: nokta(-u, v, -1)),
                  ((1, 0), lambda u, v: nokta(1, v, -u)),
                  ((-1, 0), lambda u, v: nokta(-1, v, u))]
        for (nu, nv), f in yanlar:
            nx = nu * math.cos(don) - nv * math.sin(don)
            nz = nu * math.sin(don) + nv * math.cos(don)
            ex = nx * math.cos(a) + nz * math.sin(a)
            ez = nz * math.cos(a) - nx * math.sin(a)
            if ez > 0:                         # yalnızca bize bakan yüzler
                yuz(f, min(1, .55 + .35 * ez - .25 * ex))
        p.save()
        if kapak > 0:                          # açık: içi görünür, kapak havada
            p.setBrush(QColor(renk).darker(290))
            p.drawPolygon(QPolygonF([nokta(-1, 1, -1), nokta(1, 1, -1),
                                     nokta(1, 1, 1), nokta(-1, 1, 1)]))
            m = nokta(0, 1, 0)
            p.translate(m + QPointF(kapak * self.boy * .062, -kapak * self.boy * .035))
            p.rotate(34 * kapak)
            p.translate(-m)
        yuz(lambda u, v: nokta(u, 1, v * 2 - 1), 1)
        p.setBrush(QColor(kurdele))
        p.drawPolygon(QPolygonF([nokta(-1, 1, -.17), nokta(1, 1, -.17),
                                 nokta(1, 1, .17), nokta(-1, 1, .17)]))
        # Fiyonk
        m, b = nokta(0, 1, 0), self.boy * en * .23
        p.setPen(QColor(kurdele).darker(135))
        for yon in (-1, 1):
            yol = QPainterPath(m)
            yol.cubicTo(m + QPointF(yon * b * .6, -b * 1.5),
                        m + QPointF(yon * b * 2, -b * .9), m)
            p.drawPath(yol)
        p.drawEllipse(m, b * .28, b * .28)
        p.restore()

    def ortu(self, p, a):
        """Ağacın altına serilen, kenarı beyaz tüylü yuvarlak örtü."""
        def halka(r, dalga):
            q = [self.izdusum(math.cos(f) * (r + dalga * math.cos(f * 14)), 0,
                              math.sin(f) * (r + dalga * math.cos(f * 14)), a)
                 for f in (math.tau * i / 140 for i in range(140))]
            return [QPointF(x, y) for x, y, _ in q]

        dis, orta = halka(.425, .014), self.izdusum(0, .02, 0, a)
        orta = QPointF(orta[0], orta[1])
        renk = QColor(self.ortu_rengi)
        p.setPen(QPen(QColor("#dfe6ee"), self.boy * .034, Qt.SolidLine,
                      Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(renk)
        p.drawPolygon(QPolygonF([q + QPointF(0, self.boy * .006) for q in dis]))
        p.setPen(QPen(QColor("#ffffff"), self.boy * .026, Qt.SolidLine,
                      Qt.RoundCap, Qt.RoundJoin))
        p.drawPolygon(QPolygonF(dis))
        p.setPen(Qt.NoPen)                     # kumaşın kıvrımları
        for i in range(14):
            p.setBrush(renk.darker(128))
            p.drawPolygon(QPolygonF([orta, *(dis[(i * 10 + d) % 140]
                                             for d in (3, 5, 7))]))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#ffd166"), max(1, self.boy * .005)))
        p.drawPolygon(QPolygonF(halka(.375, .012)))

    def kurdele(self, p, renk):
        """Merkezi (0, 0) olan fiyonk."""
        b, renk = self.boy * .036, QColor(renk)
        p.setPen(QPen(renk.darker(170), max(.6, b * .06)))
        for y in (-1, 1):
            p.setBrush(renk.darker(125))       # sarkan uçlar
            p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(y * b * .55, b * 1.25),
                                     QPointF(y * b * .75, b * .98),
                                     QPointF(y * b * 1.05, b * 1.05)]))
            yol = QPainterPath(QPointF(0, 0))  # halkalar
            yol.cubicTo(y * b * .5, -b * .95, y * b * 1.35, -b * .85, y * b * 1.2, 0)
            yol.cubicTo(y * b * 1.3, b * .6, y * b * .5, b * .45, 0, 0)
            p.setBrush(renk)
            p.drawPath(yol)
            p.setBrush(renk.darker(165))
            p.drawEllipse(QPointF(y * b * .78, -b * .1), b * .2, b * .24)
        p.setBrush(renk.lighter(125))
        p.drawEllipse(QPointF(0, 0), b * .27, b * .3)

    def kurabiye(self, p, renk):
        """Merkezi (0, 0) olan zencefilli kurabiye adam."""
        b = self.boy * .046
        for ton, kalin in (("#6f3d17", .50), ("#c27a3a", .38)):
            p.setPen(QPen(QColor(ton), b * kalin, Qt.SolidLine, Qt.RoundCap))
            for x1, y1, x2, y2 in ((-.55, -.02, .55, -.02), (0, 0, -.32, .78),
                                   (0, 0, .32, .78), (0, 0, 0, .3)):
                p.drawLine(QPointF(x1 * b, y1 * b), QPointF(x2 * b, y2 * b))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ton))
            q = b * (.36 + kalin * .2)
            p.drawEllipse(QPointF(0, -b * .55), q, q)
        p.setPen(QPen(QColor("#fffaf0"), max(.8, b * .085), Qt.SolidLine, Qt.RoundCap))
        for x in (-1, 1):                      # krema şeritleri
            p.drawLine(QPointF(x * b * .55, -b * .17), QPointF(x * b * .55, b * .13))
            p.drawLine(QPointF(x * b * .16, b * .76), QPointF(x * b * .44, b * .64))
        p.drawArc(QRectF(-b * .2, -b * .7, b * .4, b * .34), 200 * 16, 140 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#fffaf0"))
        for x in (-1, 1):
            p.drawEllipse(QPointF(x * b * .15, -b * .64), b * .065, b * .065)
        p.setBrush(QColor(renk))               # düğmeler
        for y in (-.02, .26):
            p.drawEllipse(QPointF(0, y * b), b * .1, b * .1)

    def ayicik(self, p, a):
        c, s, uz = math.cos(self.ayi_aci), math.sin(self.ayi_aci), .31
        # (yana, yukarı, öne, yarıçap, renk) - ağacın dışına bakan küreler
        B, K, S = "#b5763a", "#e8c08c", "#1d1310"
        kureler = [(0, .055, 0, .050, B), (0, .055, .022, .034, K),
                   (0, .132, .005, .041, B),
                   (-.032, .168, 0, .016, B), (.032, .168, 0, .016, B),
                   (-.032, .168, .008, .010, K), (.032, .168, .008, .010, K),
                   (0, .121, .036, .018, K), (0, .127, .053, .006, S),
                   (-.015, .142, .040, .0052, S), (.015, .142, .040, .0052, S),
                   (-.050, .078, .012, .018, B), (.050, .078, .012, .018, B),
                   (-.032, .018, .035, .021, B), (.032, .018, .035, .021, B),
                   (-.032, .019, .052, .011, K), (.032, .019, .052, .011, K),
                   (-.013, .094, .040, .009, "#d62839"),
                   (.013, .094, .040, .009, "#d62839")]
        cizim = []
        for yan, y, on, r, renk in kureler:
            d = uz + on
            x, y, z = self.izdusum(c * d - s * yan, y, s * d + c * yan, a)
            cizim.append((z, x, y, r * self.boy, renk))
        for _, x, y, r, renk in sorted(cizim):
            self.kure(p, x, y, r, renk)

    def yildiz(self, p, a, t):
        cx, cy, _ = self.izdusum(0, .945, 0, a)
        R = self.boy * .066
        if self.isik_acik:
            isik(p, cx, cy, QColor("#ffd84d"), .75 + .25 * math.sin(t * 1.5),
                 R * 1.75, False)
        c, s = math.cos(a), math.sin(a)
        for yuz in (1, -1):                    # ön ve arka kabartma
            gz = yuz * R * .32
            for i in range(10):
                kose = []
                for j in (i, i + 1):
                    r = R if j % 2 == 0 else R * .43
                    f = j * math.pi / 5
                    kose.append((math.sin(f) * r, -math.cos(f) * r, 0))
                A, B, G = kose[0], kose[1], (0, 0, gz)
                ekran = [(x * c + z * s, y, z * c - x * s) for x, y, z in (A, B, G)]
                (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = ekran
                v1 = (x2 - x1, y2 - y1, z2 - z1)
                v2 = (x3 - x1, y3 - y1, z3 - z1)
                n = [v1[1] * v2[2] - v1[2] * v2[1],
                     v1[2] * v2[0] - v1[0] * v2[2],
                     v1[0] * v2[1] - v1[1] * v2[0]]
                boy = math.hypot(*n) or 1
                n = [q * yuz / boy for q in n]
                if n[2] <= 0:
                    continue
                g = max(0, -.45 * n[0] - .55 * n[1] + .7 * n[2])
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, int(150 + 85 * g), int(25 + 120 * g * g)))
                p.drawPolygon(QPolygonF([QPointF(cx + x, cy + y)
                                         for x, y, _ in ekran]))

    def hediye(self, p, a, h):
        acik = self.acilan and self.acilan[0] is h
        self.kutu(p, a, *h, kapak=self.acilan[1] if acik else 0)
        x, y, z = self.izdusum(math.cos(h[0]) * h[1], h[3] / 2,
                               math.sin(h[0]) * h[1], a)
        if z > 0:
            self.ekranda.append((x, y, self.boy * h[2] * .5, h))

    # --- hepsi bir arada
    def ciz(self, p, t, a):
        self.ekranda = []
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)

        # Yerdeki gölge ve gövde
        gx, gy, _ = self.izdusum(0, 0, 0, a)
        p.save()
        p.translate(gx, gy)
        p.scale(1, .24)
        g = QRadialGradient(0, 0, self.boy * .42)
        g.setColorAt(0, QColor(0, 0, 0, 120))
        g.setColorAt(1, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(0, 0), self.boy * .42, self.boy * .42)
        p.restore()
        self.ortu(p, a)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(90, 55, 32, 0 if self.model == "isik" else 255))
        p.drawRect(QRectF(gx - self.boy * .032, gy - self.boy * .2,
                          self.boy * .064, self.boy * .21))

        # Yerdekiler: arkadakiler ağaçtan önce, öndekiler sonra çizilir
        yer = [(self.izdusum(math.cos(h[0]) * h[1], 0, math.sin(h[0]) * h[1], a)[2],
                lambda h=h: self.hediye(p, a, h)) for h in self.hediyeler]
        yer.append((self.izdusum(math.cos(self.ayi_aci) * .31, 0,
                                 math.sin(self.ayi_aci) * .31, a)[2],
                    lambda: self.ayicik(p, a)))
        yer.sort(key=lambda q: q[0])
        for z, f in yer:
            if z < 0:
                f()
        p.drawImage(QRectF(0, 0, self.gen, self.yuk), self.dallar(a))

        gorunen = []
        for sus in self.susler:
            x, y, z = self.izdusum(*sus[:3], a)
            if z > -.05:
                uzak = math.hypot(sus[0], sus[2])
                gorunen.append((z, x, y, sus, uzak))
        gorunen.sort(key=lambda q: (q[3][3] in ("kurabiye", "kurdele"), q[0]))
        for z, x, y, sus, uzak in gorunen:
            tur, renk, i = sus[3:]
            # Kenardan dönerken birden belirmesin, yavaşça açılsın
            on = z - (self.yuk - y) / self.boy * .19 + .04
            belir = min(1, max(0, on / .07))
            if belir <= 0:
                continue
            r = self.boy * .0165
            if tur == "top":
                self.kure(p, x, y, r, renk, belir)
            elif tur == "isik":
                p.setOpacity(belir)
                if self.isik_acik:
                    guc = (.35 + .65 * (math.sin(t * (9 if self.parti else 2.4) + i * 1.9) * .5 + .5)) * belir
                    isik(p, x, y, QColor(renk), guc, self.boy * .026)
                else:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(renk).darker(190))
                    p.drawEllipse(QPointF(x, y), r * .45, r * .45)
                p.setOpacity(1)
                r *= .8
            else:
                p.save()
                p.setOpacity(belir)
                p.translate(x, y)
                p.rotate(8 * math.sin(i))
                # Yana dönünce incelsin
                p.scale(max(.4, min(1, on / max(.05, uzak) + .35)), 1)
                getattr(self, tur)(p, renk)
                p.restore()
                r = self.boy * .036
            if belir > .6:
                self.ekranda.append((x, y, r, sus))
        for z, f in yer:
            if z >= 0:
                f()
        self.yildiz(p, a, t)

        # Çevresindeki pırıltılar
        p.setPen(Qt.NoPen)
        for x, y, faz, r in self.parilti:
            guc = max(0, math.sin(t * 1.4 + faz)) ** 3
            if guc < .05:
                continue
            r *= self.boy * guc
            p.setBrush(QColor(225, 240, 255, int(235 * guc)))
            p.drawPolygon(QPolygonF([
                QPointF(x * self.gen + math.sin(i * math.pi / 4) * (r if i % 2 == 0 else r * .2),
                        y * self.yuk - math.cos(i * math.pi / 4) * (r if i % 2 == 0 else r * .2))
                for i in range(8)]))

    def simge(self):
        pm = QPixmap(self.gen, self.yuk)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        self.ciz(p, 0, 0)
        p.end()
        return QIcon(pm.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))


# ------------------------------------------------- Hediyeden çıkan sürprizler
# Hepsi (0, 0) çevresinde, yaklaşık -1..1 arasında çizilir.
def sekil(p, renk, noktalar):
    p.setBrush(QColor(renk))
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in noktalar]))


def yuvarlak(p, renk, x, y, r, r2=None):
    p.setBrush(QColor(renk))
    p.drawEllipse(QPointF(x, y), r, r2 or r)


def surpriz_kalp(p):
    yol = QPainterPath(QPointF(0, .85))
    yol.cubicTo(-1.5, -.15, -.75, -1.15, 0, -.4)
    yol.cubicTo(.75, -1.15, 1.5, -.15, 0, .85)
    p.setBrush(QColor("#ff4d6d"))
    p.drawPath(yol)
    p.save()
    p.translate(-.42, -.38)
    p.rotate(-35)
    yuvarlak(p, "#ffc2cf", 0, 0, .2, .12)
    p.restore()


def surpriz_kardanadam(p):
    yuvarlak(p, "#d5e3f1", 0, .52, .52, .48)
    yuvarlak(p, "#ffffff", -.03, .48, .49, .45)
    yuvarlak(p, "#d5e3f1", 0, -.16, .36)
    yuvarlak(p, "#ffffff", -.02, -.18, .34)
    p.setBrush(QColor("#c1121f"))              # atkı
    p.drawRoundedRect(QRectF(-.34, .08, .68, .15), .07, .07)
    p.drawRoundedRect(QRectF(.1, .12, .15, .4), .05, .05)
    p.setBrush(QColor("#22283a"))              # şapka
    p.drawRoundedRect(QRectF(-.4, -.52, .8, .1), .04, .04)
    p.drawRect(QRectF(-.25, -.95, .5, .46))
    p.setBrush(QColor("#c1121f"))
    p.drawRect(QRectF(-.25, -.62, .5, .1))
    for x, y, r in ((-.12, -.24, .04), (.12, -.24, .04), (0, .42, .045), (0, .64, .045)):
        yuvarlak(p, "#22283a", x, y, r)
    sekil(p, "#ff8f3f", [(-.02, -.19), (.3, -.1), (-.02, -.09)])


def surpriz_baston(p):
    yol = QPainterPath(QPointF(.3, .9))
    yol.lineTo(.3, -.35)
    yol.cubicTo(.3, -1.05, -.6, -1.05, -.6, -.35)
    for renk, kalin in (("#c3ccd8", .36), ("#ffffff", .3)):
        p.strokePath(yol, QPen(QColor(renk), kalin, Qt.SolidLine, Qt.RoundCap))
    kalem = QPen(QColor("#d62839"), .3, Qt.CustomDashLine, Qt.FlatCap)
    kalem.setDashPattern([.75, .75])
    p.strokePath(yol, kalem)


def surpriz_kedi(p):
    kurk, ic = "#f2a65a", "#ffe1bd"
    for y in (-1, 1):
        sekil(p, kurk, [(y * .62, -.1), (y * .6, -.85), (y * .1, -.5)])
        sekil(p, "#ff9fb2", [(y * .52, -.3), (y * .51, -.66), (y * .26, -.48)])
    yuvarlak(p, kurk, 0, .08, .72, .62)
    yuvarlak(p, ic, 0, .32, .36, .27)
    for x in (-.3, .3):
        yuvarlak(p, "#22283a", x, 0, .09, .12)
        yuvarlak(p, "#ffffff", x + .03, -.05, .035)
    sekil(p, "#e76f7f", [(-.07, .18), (.07, .18), (0, .27)])
    p.setPen(QPen(QColor("#7a4a22"), .035, Qt.SolidLine, Qt.RoundCap))
    for y in (-1, 1):
        p.drawLine(QPointF(0, .27), QPointF(y * .1, .37))
        for q in (.2, .32):
            p.drawLine(QPointF(y * .42, q), QPointF(y * .86, q * 1.7 - .22))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#c1121f"))              # yılbaşı şapkası
    p.drawPolygon(QPolygonF([QPointF(-.34, -.46), QPointF(.34, -.46), QPointF(.16, -1.1)]))
    yuvarlak(p, "#ffffff", .17, -1.08, .11)
    p.drawRoundedRect(QRectF(-.4, -.54, .8, .15), .07, .07)


def surpriz_yildiz(p):
    for olcek, renk in ((1, "#ffb703"), (.62, "#ffe08a")):
        sekil(p, renk, [(math.sin(i * math.pi / 5) * olcek * (1 if i % 2 == 0 else .46),
                         -math.cos(i * math.pi / 5) * olcek * (1 if i % 2 == 0 else .46))
                        for i in range(10)])


def surpriz_kakao(p):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#b30f1c"), .16))
    p.drawEllipse(QPointF(.6, .2), .26, .28)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#d62839"))
    p.drawRoundedRect(QRectF(-.62, -.3, 1.2, 1.1), .22, .22)
    yuvarlak(p, "#f4f6ff", -.02, -.28, .6, .2)
    yuvarlak(p, "#6f3d17", -.02, -.27, .52, .15)
    for x in (-.25, .02, .24):
        yuvarlak(p, "#fffaf0", x, -.3 + abs(x) * .1, .13, .09)
    p.setPen(QPen(QColor(255, 255, 255, 150), .07, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    for x in (-.25, .15):
        yol = QPainterPath(QPointF(x, -.55))
        yol.cubicTo(x - .2, -.7, x + .2, -.85, x, -1.0)
        p.drawPath(yol)


SURPRIZLER = [surpriz_kedi, surpriz_kalp, surpriz_kardanadam, surpriz_yildiz,
              surpriz_kakao, surpriz_baston]       # her kutunun kendi sürprizi


DEMO = ("cop", "klasor", "tarayici", "belge")   # --demo için sahte ikonlar


def demo_resmi(ad):
    im = QImage(96, 96, QImage.Format_ARGB32)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    if ad == "cop":
        p.setBrush(QColor("#f1f4f7"))
        p.drawPolygon(QPolygonF([QPointF(30, 20), QPointF(44, 8), QPointF(58, 20)]))
        p.setBrush(QColor("#c3d3e0"))
        p.drawPolygon(QPolygonF([QPointF(14, 18), QPointF(82, 18),
                                 QPointF(72, 90), QPointF(24, 90)]))
    elif ad == "klasor":
        p.setBrush(QColor("#e0a32e"))
        p.drawRoundedRect(QRectF(6, 16, 38, 30), 6, 6)
        p.setBrush(QColor("#ffcf5c"))
        p.drawRoundedRect(QRectF(6, 28, 84, 54), 6, 6)
    elif ad == "tarayici":
        p.setBrush(QColor("#34a0f5"))
        p.drawEllipse(QRectF(8, 8, 80, 80))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(32, 32, 32, 32))
    else:
        p.setBrush(QColor("#f4f6fa"))
        p.drawPolygon(QPolygonF([QPointF(18, 6), QPointF(58, 6), QPointF(78, 26),
                                 QPointF(78, 90), QPointF(18, 90)]))
    p.end()
    return im


def demo_sekilleri():
    sonuc = {}
    for ad in DEMO:
        im = demo_resmi(ad)
        v = np.frombuffer(im.constBits(), np.uint8).reshape(96, 96, 4)
        sonuc[ad] = v[..., 3].copy()
    return sonuc


def gunes_diski(p, x, y, r, guc, t=0.0):
    """Yumuşak kenarlı, ışığı çevresine yayılan güneş."""
    def hale(yaricap, *duraklar):
        g = QRadialGradient(x, y, yaricap)
        for yer, renk, alfa in duraklar:
            c = QColor(renk)
            c.setAlphaF(alfa * guc)
            g.setColorAt(yer, c)
        p.setBrush(g)
        p.drawEllipse(QPointF(x, y), yaricap, yaricap)

    p.save()
    p.setPen(Qt.NoPen)
    hale(r * 11, (0, "#ffcf7a", .34), (.18, "#ffb95e", .17), (.45, "#ff9d4a", .055),
         (1, "#ff8a3c", 0))
    p.save()                                   # ince, uzun, zor seçilen huzmeler
    p.translate(x, y)
    p.rotate(t * 1.6)
    for i in range(18):
        boy = r * (4.6 + 2.2 * math.sin(i * 2.4 + t * .35))
        iz = QLinearGradient(0, -r * .8, 0, -boy)
        ic, dis = QColor("#ffe3ac"), QColor("#ffd48a")
        ic.setAlphaF((.055 + .03 * math.sin(i * 1.7 + t * .6)) * guc)
        dis.setAlphaF(0)
        iz.setColorAt(0, ic)
        iz.setColorAt(1, dis)
        p.setBrush(iz)
        en = r * (.05 + .05 * (i % 3))
        p.drawPolygon(QPolygonF([QPointF(-en, -r * .8), QPointF(en, -r * .8),
                                 QPointF(en * 2.4, -boy), QPointF(-en * 2.4, -boy)]))
        p.rotate(20)
    p.restore()
    hale(r * 2.5, (0, "#fff0c9", .9), (.36, "#ffdd94", .6), (.62, "#ffbf62", .2),
         (1, "#ffae4e", 0))
    hale(r * 1.12, (0, "#fffdf5", 1), (.62, "#fff4d3", 1), (.86, "#ffe6a6", .95),
         (1, "#ffd27a", 0))
    p.restore()


def isik(p, x, y, renk, guc, r, ampul=True):
    hale = QRadialGradient(x, y, r)
    ic, dis = QColor(renk), QColor(renk)
    ic.setAlphaF(min(1, .8 * guc))
    dis.setAlphaF(0)
    hale.setColorAt(0, ic)
    orta = QColor(renk)
    orta.setAlphaF(min(1, .2 * guc))
    hale.setColorAt(.45, orta)
    hale.setColorAt(1, dis)
    p.setPen(Qt.NoPen)
    p.setBrush(hale)
    p.drawEllipse(QPointF(x, y), r, r)
    if ampul:
        p.setBrush(renk.lighter(int(100 + 55 * guc)))
        p.drawEllipse(QPointF(x, y), r * .3, r * .3)


def baslik_fontu():
    """Programla gelen yazı tipini bir kere yükler."""
    if not hasattr(baslik_fontu, "ad"):
        kok = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        no = QFontDatabase.addApplicationFont(str(kok / "assets" / "Marcellus.ttf"))
        adlar = QFontDatabase.applicationFontFamilies(no) if no >= 0 else []
        baslik_fontu.ad = adlar[0] if adlar else "Georgia"
    return baslik_fontu.ad


# --------------------------------------------------------------- Havai fişek
class HavaiFisek(QWidget):
    """Gece yarısı gösterisi: 10'dan geri sayar, sonra havai fişek.

    Tıklamaları alttaki programlara geçirir. Tam ekran bir film, oyun ya da
    sunum varsa onun önüne çıkmaz.
    """
    RENKLER = [("#ffd166", "#fff3d6"), ("#ff4d5e", "#ffd166"), ("#4dc3ff", "#e8f7ff"),
               ("#7dff8a", "#fff3d6"), ("#c77dff", "#ffd6f5"), ("#ff8f3f", "#ffe08a")]

    def __init__(self, kar, yil, kalan):
        super().__init__(kar if kar.demo else None)
        self.kar, self.yil = kar, yil
        self.t = -float(kalan)                 # 0: gece yarısı
        self.fuzeler, self.parlama = [], []
        self.yazilar = {}                      # çizilmiş yazılar
        self.kivilcim = np.zeros((0, 7), np.float32)   # x y vx vy ömür toplam renk
        self.siradaki = 0.0
        if kar.demo:
            self.setGeometry(kar.rect())
        else:
            on = Qt.WindowStaysOnBottomHint if self.tam_ekran_var() \
                else Qt.WindowStaysOnTopHint
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | on
                                | Qt.WindowTransparentForInput
                                | Qt.WindowDoesNotAcceptFocus)
            self.setAttribute(Qt.WA_ShowWithoutActivating)
            self.setGeometry(QApplication.primaryScreen().availableGeometry())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.show()
        self.kronometre = QElapsedTimer()
        self.kronometre.start()
        self.zaman = QTimer(self, interval=33, timeout=self.kare)
        self.zaman.start()

    @staticmethod
    def tam_ekran_var():
        if sys.platform != "win32":
            return False
        durum = ctypes.c_int()
        ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(durum))
        return durum.value in (2, 3, 4)        # tam ekran, oyun, sunum

    def patlat(self, x, y):
        renk = random.randrange(len(self.RENKLER))
        tur = random.choice(("top", "top", "halka", "sogut"))
        n = {"top": 120, "halka": 72, "sogut": 100}[tur]
        guc = self.height() * random.uniform(.24, .36)
        zar = Zar(random.getrandbits(30))
        aci = zar.uniform(0, math.tau, n)
        hiz = guc * (np.sqrt(zar.uniform(.08, 1, n)) if tur != "halka"
                     else zar.uniform(.93, 1, n))
        if tur == "sogut":
            hiz *= .72
            renk = 0
        omur = zar.uniform(1.4, 2.1, n) * (1.5 if tur == "sogut" else 1)
        yeni = np.stack([np.full(n, x), np.full(n, y), np.cos(aci) * hiz,
                         np.sin(aci) * hiz, omur, omur, np.full(n, renk)], 1)
        self.kivilcim = np.vstack([self.kivilcim, yeni.astype(np.float32)])[-1300:]
        self.parlama.append([x, y, 1.0, self.RENKLER[renk][0]])

    def kare(self):
        # Gerçek geçen süre: kareler gecikse de gece yarısı şaşmasın
        gecen = self.kronometre.restart() / 1000
        self.ilerle(min(.05, gecen))
        self.t += max(0, gecen - .05)

    def ilerle(self, dt=.033):
        self.t += dt
        en, boy = self.width(), self.height()
        if 0 <= self.t < KUTLAMA_SURESI - 2.6 and self.t >= self.siradaki:
            for _ in range(3 if self.t < 1 else random.choice((1, 1, 2))):
                y = boy * random.uniform(.14, .42)
                sure = random.uniform(.8, 1.1)
                self.fuzeler.append([en * random.uniform(.1, .9), boy, y, 0.0, sure])
            self.siradaki = self.t + random.uniform(.15, .42)
        for f in self.fuzeler:
            f[3] += dt
            if f[3] >= f[4]:
                self.patlat(f[0], f[2])
        self.fuzeler = [f for f in self.fuzeler if f[3] < f[4]]
        k = self.kivilcim
        if len(k):
            k[:, 2:4] *= .955                  # hava direnci
            k[:, 3] += boy * .13 * dt          # yer çekimi
            k[:, 0:2] += k[:, 2:4] * dt
            k[:, 4] -= dt
            self.kivilcim = k[k[:, 4] > 0]
        for q in self.parlama:
            q[2] -= dt * 3
        self.parlama = [q for q in self.parlama if q[2] > 0]
        self.update()
        if self.t > KUTLAMA_SURESI:
            self.zaman.stop()
            self.kar.kutlama_bitti()
            self.close()
            self.deleteLater()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for x, y, guc, renk in self.parlama:
            r = self.height() * .3
            g = QRadialGradient(x, y, r)
            c = QColor(renk)
            c.setAlphaF(.42 * guc)
            g.setColorAt(0, c)
            c.setAlphaF(0)
            g.setColorAt(1, c)
            p.setBrush(g)
            p.drawEllipse(QPointF(x, y), r, r)
        for x, alt, y, gecen, sure in self.fuzeler:
            u = 1 - (1 - gecen / sure) ** 2
            yy = alt + (y - alt) * u
            iz = QLinearGradient(x, yy, x, yy + 46)
            iz.setColorAt(0, QColor(255, 232, 170, 230))
            iz.setColorAt(1, QColor(255, 170, 60, 0))
            p.setBrush(iz)
            p.drawRoundedRect(QRectF(x - 1.4, yy, 2.8, 46), 1.4, 1.4)
        for x, y, vx, vy, omur, toplam, renk in self.kivilcim.tolist():
            o = omur / toplam
            c = QColor(self.RENKLER[int(renk)][1 if o > .72 else 0])
            c.setAlphaF(min(1, o * 1.7) * (.55 + .45 * random.random() if o < .4 else 1))
            p.setPen(QPen(c, 1.2 + 2.1 * o, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x, y), QPointF(x - vx * .1, y - vy * .1))
        if self.t < 0:
            sn = math.ceil(-self.t)
            if sn <= 10:
                ic = sn + self.t               # 0 -> 1: rakamın içindeki an
                self.yazi_ciz(p, str(sn), .30, self.height() * .40 * (1.12 - .12 * min(1, ic * 5)),
                              min(1, (1 - ic) * 4))
        else:
            belir = min(1, self.t / .5) * min(1, max(0, (KUTLAMA_SURESI - self.t) / 1.2))
            self.yazi_ciz(p, str(self.yil), .27, self.height() * .30, belir)
            self.yazi_ciz(p, yazi("mutlu"), .455, self.height() * .085, belir)

    def yazi_ciz(self, p, metin, yer, boy, saydam):
        """Altın yazı. Gölgesi pahalı olduğu için bir kere çizilip saklanır."""
        anahtar = (metin, int(boy))
        if anahtar not in self.yazilar:
            self.yazilar[anahtar] = self.yazi_resmi(metin, max(12, int(boy)))
        resim, taban = self.yazilar[anahtar]
        en = resim.width() / resim.devicePixelRatio()
        p.setOpacity(max(0, saydam))
        p.drawPixmap(QPointF((self.width() - en) / 2,
                             self.height() * yer - taban), resim)
        p.setOpacity(1)

    def yazi_resmi(self, metin, boy):
        f = QFont()
        f.setFamilies([baslik_fontu(), "Georgia", "Times New Roman"])
        f.setPixelSize(boy)
        o = QFontMetricsF(f)
        pay = boy * .12
        x, y = pay, pay + o.ascent()
        oran = self.devicePixelRatioF()
        resim = QPixmap(int((o.horizontalAdvance(metin) + 2 * pay) * oran),
                        int((o.height() + 2 * pay) * oran))
        resim.setDevicePixelRatio(oran)
        resim.fill(Qt.transparent)
        p = QPainter(resim)
        p.setRenderHint(QPainter.Antialiasing)
        yol = QPainterPath()
        yol.addText(QPointF(x, y), f, metin)
        p.setBrush(Qt.NoBrush)
        for kalin, alfa in ((.17, 22), (.115, 34), (.07, 55), (.03, 110)):
            p.setPen(QPen(QColor(14, 8, 6, alfa), boy * kalin, Qt.SolidLine,
                          Qt.RoundCap, Qt.RoundJoin))   # yumuşak gölge
            p.drawPath(yol)
        g = QLinearGradient(0, y - o.capHeight(), 0, y)
        for q, c in ((0, "#fffaf0"), (.5, "#ffe7b0"), (1, "#e9b862")):
            g.setColorAt(q, QColor(c))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawPath(yol)
        p.end()
        return resim, y - o.capHeight() / 2


# ----------------------------------------------------- Fareyle oynanan ağaç
def dugme_simgesi(p, simge):
    """Merkezi (0, 0) olan düğme resmi."""
    if simge == "tamam":
        p.setPen(QPen(QColor("#7dff8a"), 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(-5, 0), QPointF(-1.5, 4))
        p.drawLine(QPointF(-1.5, 4), QPointF(5.5, -4))
    elif simge == "kalem":
        p.rotate(45)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffcf3f"))
        p.drawRect(QRectF(-2.4, -5.5, 4.8, 9))
        p.setBrush(QColor("#ff8fa3"))
        p.drawRect(QRectF(-2.4, -8, 4.8, 2.5))
        p.setBrush(QColor("#fff3d6"))
        p.drawPolygon(QPolygonF([QPointF(-2.4, 3.5), QPointF(2.4, 3.5),
                                 QPointF(0, 8)]))
    elif simge == "carpi":
        p.setPen(QPen(QColor("white"), 2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(-4, -4), QPointF(4, 4))
        p.drawLine(QPointF(-4, 4), QPointF(4, -4))
    elif simge == "gunes":
        gunes_diski(p, 0, 0, 4.2, .55)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffe9b8"))
        p.drawEllipse(QPointF(0, 0), 3.9, 3.9)
        for i in range(8):             # çevresinde ince noktalar
            p.drawEllipse(QPointF(7.4 * math.cos(i * math.pi / 4),
                                  7.4 * math.sin(i * math.pi / 4)), .95, .95)
    else:
        p.setPen(QPen(QColor("#e6f3ff"), 1.2, Qt.SolidLine, Qt.RoundCap))
        for _i in range(6):
            p.drawLine(QPointF(0, 0), QPointF(0, -8))
            p.drawLine(QPointF(0, -5), QPointF(-2.2, -7))
            p.drawLine(QPointF(0, -5), QPointF(2.2, -7))
            p.rotate(60)


TURLER = ("top", "isik", "kurabiye", "kurdele")
GRUPLAR = (*TURLER, "hediye")           # sağdaki sütun: hepsini birden boya


class AgacPenceresi(QWidget):
    """Ağacın kendi penceresi. Kar penceresinden farkı: fareyi görür."""

    def __init__(self, kar):
        super().__init__(kar if kar.demo else None)
        self.kar = kar
        self.agac = Agac(AGAC_BOY)
        self.resize(self.agac.gen, self.agac.yuk)
        if not kar.demo:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool
                                | Qt.WindowStaysOnBottomHint
                                | Qt.WindowDoesNotAcceptFocus)
            self.setAttribute(Qt.WA_ShowWithoutActivating)
            self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.t = self.aci = 0.0
        self.resim, self.resim_t = None, -9.0  # ağacın son çizilmiş hali
        self.hiz = 1.0
        self.donuyor, self.sagda = True, AGAC_SAGDA
        self.uzerinde = False
        self.duzenle = False                   # kalem düğmesi: süsleme kipi
        self.firca = PALET[0]                  # seçili renk
        self.eski_boy = None                   # düzenlerken büyütüldüyse eski boyu
        self.ipucu_goster = True               # tekerlek hiç kullanılmadıysa
        self.grup = None                       # sağdan seçilen tür (hepsi)
        self.cevir = None                      # düzenlerken ağacı elle çevirme
        self.tutulan = None                    # sürüklerken farenin tuttuğu yer
        self.konum = None                      # bırakıldığı yer (0-1 oranı)
        self.setCursor(Qt.OpenHandCursor)
        self.fare = QPointF(-99, -99)
        self.menu = None                       # sağ tık menüsü (tepsidekiyle aynı)
        self.tema = "renkli"                   # "benim": elle boyanmış
        self.benim = None                      # temadan önceki kendi renklerin
        self.rehber_goruldu = False
        self.basilan = None                    # farenin bastığı hediye
        self.surpriz = None                    # açık hediyenin gösterisi
        self.yukle()
        self.yerles()

    # Hediyenin rengi 4. sırada, ağaçtaki süslerin de öyle
    def boyanabilir(self):
        return self.agac.susler + self.agac.hediyeler

    def yukle(self):
        try:
            k = json.loads((KAYIT if KAYIT.exists() else ESKI_KAYIT)
                           .read_text("utf-8"))
            self.agac.isik_acik = bool(k["isik"])
            self.donuyor, self.sagda = bool(k["don"]), bool(k["sag"])
            self.rehber_goruldu = bool(k.get("rehber", False))
            if k.get("model") in MODELLER and k["model"] != "klasik":
                self.agac.model_sec(k["model"])
            if QColor(k.get("ortu", "")).isValid():
                self.agac.ortu_rengi = k["ortu"]
            for h, renk in zip(self.agac.hediyeler, k.get("serit", [])):
                if QColor(renk).isValid():
                    h[5] = renk
            # Eski sürümün kaydı: renkleri elle seçilmiş say, kaybolmasın
            self.tema = k["tema"] if k.get("tema") in TEMALAR else "benim"
            if isinstance(k.get("benim"), dict):
                self.benim = k["benim"]
            self.ipucu_goster = bool(k.get("ipucu", True))
            self.kar.sayac_acik = bool(k.get("sayac", True))
            self.kar.kutlanan = int(k.get("kutlanan", 0))
            self.agac.boyutla(max(EN_KUCUK, min(EN_BUYUK, int(k.get("boy", AGAC_BOY)))))
            self.resize(self.agac.gen, self.agac.yuk)
            if k.get("konum"):
                self.konum = [min(1.0, max(0.0, float(v))) for v in k["konum"][:2]]
            for no, renk in k["renk"].items():
                if QColor(renk).isValid():
                    self.boyanabilir()[int(no)][4] = renk
            for sus, tur in zip(self.agac.susler, k.get("tur", [])):
                if tur in TURLER:
                    sus[3] = tur
        except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError):
            pass                               # kayıt yok ya da bozuk

    def renkler(self):
        return {"ortu": self.agac.ortu_rengi,
                "serit": [h[5] for h in self.agac.hediyeler],
                "renk": {str(i): s[4] for i, s in enumerate(self.boyanabilir())}}

    def tema_sec(self, tema):
        if self.tema == "benim":               # elle seçtiklerin geri gelebilsin
            self.benim = self.renkler()
        if tema == "benim":
            if not self.benim:
                return
            try:
                self.agac.ortu_rengi = QColor(self.benim["ortu"]).name()
                for h, renk in zip(self.agac.hediyeler, self.benim["serit"]):
                    h[5] = QColor(renk).name()
                for no, renk in self.benim["renk"].items():
                    self.boyanabilir()[int(no)][4] = QColor(renk).name()
            except (KeyError, IndexError, ValueError, TypeError, AttributeError):
                self.benim = None              # kayıt bozuk
                return
        else:
            self.agac.tema_giydir(tema)
        self.tema = tema
        self.yeniden_ciz()
        self.kaydet()

    def model_sec(self, model):
        self.agac.model_sec(model)
        self.yeniden_ciz()
        self.kaydet()

    def kaydet(self):
        veri = {"isik": self.agac.isik_acik, "don": self.donuyor, "sag": self.sagda,
                "konum": self.konum, "ipucu": self.ipucu_goster,
                "boy": self.eski_boy or self.agac.boy,
                "sayac": self.kar.sayac_acik, "kutlanan": self.kar.kutlanan,
                "tur": [sus[3] for sus in self.agac.susler],
                "model": self.agac.model, "tema": self.tema, "benim": self.benim,
                "rehber": self.rehber_goruldu, **self.renkler()}
        try:
            KAYIT.parent.mkdir(parents=True, exist_ok=True)
            KAYIT.write_text(json.dumps(veri), "utf-8")
        except OSError:
            pass

    def yerles(self):
        g = self.alan()
        if self.konum:
            self.move(g.x() + round(self.konum[0] * (g.width() - self.width())),
                      g.y() + round(self.konum[1] * (g.height() - self.height())))
        else:
            self.move(g.x() + (g.width() - self.width() - 8 if self.sagda else 8),
                      g.y() + g.height() - self.height())

    def alan(self):
        return self.kar.rect() if self.kar.demo else self.kar.geometry()

    # --- fare
    def dugmeler(self):
        """(merkez, simge, iş): yalnızca fare ağaçtayken görünür."""
        orta = self.width() / 2
        return [(QPointF(orta - 58, 24), "kar" if self.kar.gunesli() else "gunes",
                 self.kar.hava_degis),
                (QPointF(orta - 92, 24) if orta > 106 else QPointF(orta - 58, 54),
                 "tamam" if self.duzenle else "kalem",
                 self.duzenle_degis),
                (QPointF(orta + 58, 24), "carpi", QApplication.quit)]

    def duzenle_degis(self):
        self.duzenle = not self.duzenle
        self.surpriz = self.agac.acilan = None
        self.grup = None
        if self.duzenle and self.agac.boy < 270:      # küçük ağaçta renkler sığmaz
            self.eski_boy = self.agac.boy
            self.boyut_ver(270)
        elif not self.duzenle and self.eski_boy:
            boy, self.eski_boy = self.eski_boy, None
            self.boyut_ver(boy)
        self.update()

    def boyut_ver(self, boy):
        """Ağacı büyütür/küçültür; dibi yerinde kalır."""
        boy = int(max(EN_KUCUK, min(EN_BUYUK, boy)))
        if boy == self.agac.boy:
            return
        x, y = self.x() + self.width() / 2, self.y() + self.height()
        self.agac.boyutla(boy)
        self.resize(self.agac.gen, self.agac.yuk)
        g = self.alan()
        self.move(int(max(g.x(), min(g.x() + g.width() - self.width(),
                                     x - self.width() / 2))),
                  int(max(g.y(), min(g.y() + g.height() - self.height(),
                                     y - self.height()))))
        self.konumu_al()
        self.agac.ekranda = []
        self.surpriz = self.agac.acilan = None
        self.yeniden_ciz()

    def boyut_degis(self, adim):
        self.ipucu_goster = False
        self.eski_boy = None
        self.boyut_ver(max(self.agac.boy + adim, 270 if self.duzenle else EN_KUCUK))
        self.kaydet()

    def wheelEvent(self, olay):
        self.boyut_degis(olay.angleDelta().y() / 120 * 20)
        olay.accept()

    def konumu_al(self):
        g = self.alan()
        self.konum = [(self.x() - g.x()) / max(1, g.width() - self.width()),
                      (self.y() - g.y()) / max(1, g.height() - self.height())]

    def fircalar(self):
        """Düzenleme kipinde solda renkler, sağda gruplar."""
        return ([(QPointF(18, 64 + 22 * i), c) for i, c in enumerate(PALET)]
                + [(QPointF(self.width() - 20, 68 + 32 * i), t)
                   for i, t in enumerate(GRUPLAR)])

    def sus_bul(self, f):
        """Farenin altındaki süs: (x, y, r, süs) ya da None."""
        adaylar = [(math.hypot(f.x() - x, f.y() - y) / max(r, 9), i)
                   for i, (x, y, r, _) in enumerate(self.agac.ekranda)]
        if adaylar and min(adaylar)[0] <= 1.15:
            return self.agac.ekranda[min(adaylar)[1]]
        return None

    @staticmethod
    def grubu(sus):
        return sus[3] if isinstance(sus[3], str) else "hediye"

    def boya(self, suslar):
        for sus in suslar:
            sus[4] = self.firca
        self.tema = "benim"
        self.yeniden_ciz()
        self.kaydet()

    def yeniden_ciz(self):
        self.resim = None
        self.update()

    def dugme_bul(self, f):
        for merkez, _, is_ in self.dugmeler():
            if math.hypot(f.x() - merkez.x(), f.y() - merkez.y()) <= 14:
                return is_
        return None

    def enterEvent(self, _):
        self.uzerinde = True

    def leaveEvent(self, _):
        if self.tutulan is None and self.cevir is None:
            self.uzerinde = False
            self.fare = QPointF(-99, -99)
            self.update()

    def mouseMoveEvent(self, olay):
        self.uzerinde = True
        self.fare = olay.position()
        if self.tutulan is None:
            self.update()                      # süs duruyorken de düğmeler çıksın
        if self.tutulan is not None:           # sürükleniyor
            g = self.alan()
            # Ekran konumunu kullan: pencereye göre konum, pencere kaydıkça şaşar
            yer = (olay.globalPosition() - self.tutulan).toPoint()
            self.move(max(g.x(), min(g.x() + g.width() - self.width(), yer.x())),
                      max(g.y(), min(g.y() + g.height() - self.height(), yer.y())))
            return
        if self.cevir is not None:             # düzenlerken boşluktan çevir
            self.aci = (self.aci + (self.fare.x() - self.cevir) * .012) % math.tau
            self.cevir = self.fare.x()
            self.yeniden_ciz()
            return
        self.setCursor(Qt.PointingHandCursor if self.dugme_bul(self.fare)
                       or self.duzenle or self.hediye_bul(self.fare) else Qt.OpenHandCursor)

    def mousePressEvent(self, olay):
        if olay.button() != Qt.LeftButton:
            return
        is_ = self.dugme_bul(olay.position())
        if is_:
            is_()
        elif self.duzenle:
            f = olay.position()
            for yer, firca in self.fircalar():
                if math.hypot(f.x() - yer.x(), f.y() - yer.y()) <= 13:
                    if firca in GRUPLAR:       # seç; yine tıklarsan bırak
                        self.grup = None if self.grup == firca else firca
                    else:
                        self.firca = firca
                        if self.grup:          # o türün hepsi birden
                            self.boya([q for q in self.boyanabilir()
                                       if self.grubu(q) == self.grup])
                    self.update()
                    return
            bulunan = self.sus_bul(f)
            if bulunan:
                self.grup = None               # tek süs: sadece o
                self.boya([bulunan[3]])
            else:
                self.cevir = f.x()
        else:
            self.basilan = self.hediye_bul(olay.position())
            self.basilan_yer = olay.globalPosition()
            self.tutulan = olay.globalPosition() - QPointF(self.pos())
            self.setCursor(Qt.ClosedHandCursor)
            self.kar.hizli_mod(True)

    def mouseReleaseEvent(self, olay):
        self.cevir = None
        if olay.button() != Qt.LeftButton or self.tutulan is None:
            return
        self.tutulan = None
        self.setCursor(Qt.OpenHandCursor)
        self.kar.hizli_mod(False)
        basilan, self.basilan = self.basilan, None
        kayma = olay.globalPosition() - self.basilan_yer
        if basilan and math.hypot(kayma.x(), kayma.y()) < 5:
            self.hediye_ac(basilan)            # sürüklemedi, tıkladı
            return
        self.konumu_al()
        self.kaydet()

    def contextMenuEvent(self, olay):
        if self.menu:
            self.menu.popup(olay.globalPos())
            self.menu.activateWindow()         # dışına tıklayınca kapansın

    # --- hediyeler
    def hediye_bul(self, f):
        for x, y, r, h in self.agac.ekranda:
            if len(h) == 6 and not isinstance(h[3], str) and (
                    abs(f.x() - x) <= r * 1.15 and abs(f.y() - y) <= r * 1.25):
                return h
        return None

    def hediye_ac(self, h):
        x, y, r = next(q[:3] for q in self.agac.ekranda if q[3] is h)
        renkler = [h[4], h[5], "#ffd166", "#ffffff"]
        self.surpriz = {
            "t": 0.0, "x": x, "y": y - r, "no": self.agac.hediyeler.index(h),
            "dilek": random.choice(yazi("dilek")),
            "konfeti": [(random.uniform(-1, 1), random.uniform(.7, 1.5),
                         random.choice(renkler), random.uniform(0, 360))
                        for _ in range(26)]}
        self.agac.acilan = [h, 0.0]

    SURPRIZ_SURESI = 4.6

    def surpriz_ilerlet(self, dt):
        s = self.surpriz
        s["t"] += dt
        t, son = s["t"], self.SURPRIZ_SURESI
        if t >= son:
            self.surpriz = self.agac.acilan = None
            self.resim = None
            return
        kapak = max(0, min(1, t / .3, (son - t) / .3))
        if kapak != self.agac.acilan[1]:       # yalnızca kapak oynarken yeniden çiz
            self.agac.acilan[1] = kapak
            self.resim = None

    def surpriz_ciz(self, p):
        s, b = self.surpriz, self.agac.boy
        t, son = s["t"], self.SURPRIZ_SURESI
        p.setPen(Qt.NoPen)
        if t < 1.6:                            # konfeti
            for yan, hiz, renk, aci in s["konfeti"]:
                p.save()
                p.setOpacity(min(1, (1.6 - t) * 2))
                p.translate(s["x"] + yan * b * .30 * t ** .6,
                            s["y"] - hiz * b * .42 * t + b * .36 * t * t)
                p.rotate(aci + t * 320)
                p.scale(1, abs(math.cos(t * 7 + aci)) * .8 + .2)
                p.setBrush(QColor(renk))
                p.drawRect(QRectF(-b * .009, -b * .006, b * .018, b * .012))
                p.restore()
        cik = min(1, max(0, (t - .12) / .5))
        cik = 1 + 2.2 * (cik - 1) ** 3 + 1.2 * (cik - 1) ** 2   # hafif zıplayarak
        solma = min(1, (son - t) / .4)
        r = b * .082 * max(.05, cik)
        x = max(r * 1.3, min(self.width() - r * 1.3, s["x"]))
        y = s["y"] - b * .16 * cik + math.sin(t * 2.4) * b * .006
        p.setOpacity(solma)
        hale = QRadialGradient(x, y, r * 2.1)
        hale.setColorAt(0, QColor(255, 236, 180, 170))
        hale.setColorAt(1, QColor(255, 220, 140, 0))
        p.setBrush(hale)
        p.drawEllipse(QPointF(x, y), r * 2.1, r * 2.1)
        p.save()
        p.translate(x, y)
        p.rotate(math.sin(t * 2) * 5)
        p.scale(r, r)
        SURPRIZLER[s["no"]](p)
        p.restore()
        if t > .45:                            # dilek
            p.setOpacity(solma * min(1, (t - .45) / .3))
            f = p.font()
            f.setPixelSize(int(max(11, min(15, b * .042))))
            f.setBold(False)
            p.setFont(f)
            en_cok = self.width() - 40
            o = p.fontMetrics().boundingRect(0, 0, int(min(en_cok, b * .62)), 200,
                                             Qt.AlignCenter | Qt.TextWordWrap, s["dilek"])
            en, boy = o.width() + 24, o.height() + 12
            kutu = QRectF(max(4, min(self.width() - en - 4, x - en / 2)),
                          y - r * 1.35 - boy, en, boy)
            p.setPen(QPen(QColor("#ffd166"), 1.2))
            p.setBrush(QColor(20, 26, 38, 238))
            p.drawRoundedRect(kutu, 13, 13)
            p.setPen(QColor("#fff3d6"))
            p.drawText(kutu.adjusted(10, 0, -10, 0), Qt.AlignCenter | Qt.TextWordWrap,
                       s["dilek"])
        p.setOpacity(1)

    def isik_degis(self):
        self.agac.isik_acik = not self.agac.isik_acik
        self.kaydet()

    def don_degis(self):
        self.donuyor = not self.donuyor
        self.kaydet()

    def taraf_degis(self):
        self.sagda = not self.sagda
        self.konum = None
        self.yerles()
        self.kaydet()

    # --- çizim
    def ilerle(self, dt):
        if self.tutulan is not None:
            return                             # sürüklerken yeniden çizme, sadece taşı
        self.t += dt
        hedef = 1.0 if (self.donuyor and not self.uzerinde and not self.duzenle
                       and not self.surpriz
                       and DONME_SURESI) else 0.0
        self.hiz += (hedef - self.hiz) * min(1, dt * 7)    # yumuşak dur/kalk
        if DONME_SURESI:
            self.aci = (self.aci + math.tau * dt / DONME_SURESI * self.hiz) % math.tau
        if self.surpriz:
            self.surpriz_ilerlet(dt)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.uzerinde:
            # Tamamen saydam pikseller fareyi alta geçirir. Fare ağaçtayken
            # boşluklarda kopmasın diye gözle görülmeyecek kadar boyuyoruz.
            p.fillRect(self.rect(), QColor(0, 0, 0, 1))
        # Ağacı her karede baştan çizmek pahalı: saniyede AGAC_FPS kez yeter
        oran = self.devicePixelRatioF()
        hiz = AGAC_FPS if self.kar.fps == FPS else AGAC_FPS / 2      # pilde yarısı
        if self.resim is None or self.t - self.resim_t >= 1 / hiz - .001:
            self.resim = QPixmap(self.size() * oran)
            self.resim.setDevicePixelRatio(oran)
            self.resim.fill(Qt.transparent)
            q = QPainter(self.resim)
            self.agac.ciz(q, self.t, self.aci)
            q.end()
            self.resim_t = self.t
        p.drawPixmap(0, 0, self.resim)
        p.setPen(Qt.NoPen)                     # ağacın önünden geçen taneler
        ox = self.x() - (0 if self.kar.demo else self.kar.x())
        oy = self.y() - (0 if self.kar.demo else self.kar.y())
        p.setOpacity(1 - self.kar.gunes)
        for k in self.kar.taneler:
            if ox < k.x < ox + self.width() and oy < k.y < oy + self.height():
                p.setBrush(QColor(255, 255, 255, int(110 + k.r * 42)))
                p.drawEllipse(QPointF(k.x - ox, k.y - oy), k.r, k.r)
        p.setOpacity(1)
        if self.kar.sayac_acik and not self.duzenle and not (
                self.uzerinde and self.ipucu_goster):
            self.sayac_ciz(p)
        if self.surpriz:
            self.surpriz_ciz(p)
        if self.duzenle:
            self.duzenleme_ciz(p)
        elif not self.uzerinde:
            return
        for m, simge, _ in self.dugmeler():
            uzerinde = math.hypot(self.fare.x() - m.x(), self.fare.y() - m.y()) <= 14
            p.setOpacity(1 if uzerinde else .82)
            p.setPen(QPen(QColor(255, 255, 255, 110), 1))
            p.setBrush(QColor("#c1121f") if uzerinde and simge == "carpi"
                       else QColor(24, 32, 48))
            p.drawEllipse(m, 13, 13)
            p.save()
            p.translate(m)
            dugme_simgesi(p, simge)
            p.restore()
            p.setOpacity(1)
        if self.ipucu_goster and not self.duzenle:
            self.ipucu_ciz(p, yazi("ipucu_boyut"))

    def duzenleme_ciz(self, p):
        fircalar = self.fircalar()
        p.setPen(QColor(255, 255, 255, 80))
        p.setBrush(QColor(20, 26, 38, 225))
        p.drawRoundedRect(QRectF(4, 49, 28, 22 * len(PALET) + 8), 14, 14)
        p.drawRoundedRect(QRectF(self.width() - 37, 50, 34, 32 * len(GRUPLAR) + 4), 15, 15)
        for yer, firca in fircalar:
            secili = firca in (self.firca, self.grup)
            if firca not in GRUPLAR:
                p.setPen(QPen(QColor("white"), 2) if secili else Qt.NoPen)
                p.setBrush(QColor(firca))
                p.drawEllipse(yer, 8.5 if secili else 7, 8.5 if secili else 7)
                continue
            if secili:
                p.setPen(QPen(QColor("white"), 1.6))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(yer, 14, 14)
            if firca == "top":
                self.agac.kure(p, yer.x(), yer.y(), 7, "#3aa7ff")
            elif firca == "hediye":
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#2ec466"))
                p.drawRoundedRect(QRectF(yer.x() - 7, yer.y() - 4, 14, 11), 1.5, 1.5)
                p.setBrush(QColor("#fff3d6"))
                p.drawRect(QRectF(yer.x() - 1.3, yer.y() - 4, 2.6, 11))
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor("#fff3d6"), 1.5))
                p.drawEllipse(QPointF(yer.x() - 2.8, yer.y() - 6.4), 2.6, 1.8)
                p.drawEllipse(QPointF(yer.x() + 2.8, yer.y() - 6.4), 2.6, 1.8)
            elif firca == "isik":
                isik(p, yer.x(), yer.y(), QColor("#ffb703"), 1, 11)
            else:
                p.save()
                p.translate(yer)
                olcek = (9 if firca == "kurabiye" else 8) / (
                    self.agac.boy * (.046 if firca == "kurabiye" else .036))
                p.scale(olcek, olcek)
                getattr(self.agac, firca)(p, "#e63946")
                p.restore()
        # Neyin değişeceğini göster: üstüne gelinen süs ya da türün hepsi
        halka = [q for q in self.agac.ekranda if self.grubu(q[3]) == self.grup]
        bulunan = self.sus_bul(self.fare)
        if bulunan and self.cevir is None:
            halka = [bulunan]
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("white"), 1.6))
        for x, y, r, _ in halka:
            p.drawEllipse(QPointF(x, y), r + 3.5, r + 3.5)
        ipucu = yazi("ipucu_hepsi" if self.grup else "ipucu")
        self.ipucu_ciz(p, ipucu)

    def sayac_ciz(self, p):
        metin = sayac_metni()
        if not metin:
            return
        f = p.font()
        f.setPixelSize(int(max(10, min(17, self.agac.boy * .043))))
        f.setBold(True)
        p.setFont(f)
        o = p.fontMetrics()
        # Rakamlar değişirken kutu titremesin: genişliği 0'larla ölç
        en = o.horizontalAdvance("".join("0" if c.isdigit() else c for c in metin))
        boy = o.height() + 5
        kutu = QRectF((self.width() - en) / 2 - 12, self.height() - boy - 3, en + 24, boy)
        p.setPen(QPen(QColor("#ffd166"), 1.2))
        p.setBrush(QColor(20, 26, 38, 235))
        p.drawRoundedRect(kutu, boy / 2, boy / 2)
        p.setPen(QColor("#ffe7a8"))
        p.drawText(kutu, Qt.AlignCenter, metin)

    def ipucu_ciz(self, p, metin):
        f = p.font()
        f.setPixelSize(11)
        p.setFont(f)
        en = p.fontMetrics().horizontalAdvance(metin) + 22
        kutu = QRectF((self.width() - en) / 2, self.height() - 23, en, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(20, 26, 38, 225))
        p.drawRoundedRect(kutu, 10, 10)
        p.setPen(QColor("white"))
        p.drawText(kutu, Qt.AlignCenter, metin)


# --------------------------------------------------------------------- Rehber
class Rehber(QWidget):
    """İlk açılışta bir kere çıkan tanıtım kartı. Kapanınca bellekten silinir."""
    EN, SATIR = 460, 58

    def __init__(self, bitince=None):
        super().__init__()
        self.bitince = bitince
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(f"{AD} - {yazi('rehber')}")
        self.setMouseTracking(True)
        self.satirlar = yazi("r_satir")
        self.resize(self.EN, 122 + self.SATIR * len(self.satirlar) + 104)
        self.tut, self.ustunde = None, False
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.center() - self.rect().center())

    def dugme(self):
        return QRectF(self.EN / 2 - 85, self.height() - 62, 170, 38)

    def closeEvent(self, olay):
        if self.bitince:
            self.bitince()
        super().closeEvent(olay)

    def keyPressEvent(self, olay):
        if olay.key() in (Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.close()

    def mousePressEvent(self, olay):
        if olay.button() == Qt.LeftButton and not self.dugme().contains(olay.position()):
            self.tut = olay.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, olay):
        if self.tut is not None:
            self.move(olay.globalPosition().toPoint() - self.tut)
        self.ustunde = self.dugme().contains(olay.position())
        self.setCursor(Qt.PointingHandCursor if self.ustunde else Qt.ArrowCursor)
        self.update()

    def mouseReleaseEvent(self, olay):
        if self.tut is None and self.dugme().contains(olay.position()):
            self.close()
        self.tut = None

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        zemin = QLinearGradient(0, 0, 0, self.height())
        zemin.setColorAt(0, QColor("#1a2540"))
        zemin.setColorAt(1, QColor("#0e1526"))
        p.setBrush(zemin)
        p.setPen(QPen(QColor(255, 209, 102, 120), 1.2))
        p.drawRoundedRect(QRectF(1, 1, self.EN - 2, self.height() - 2), 20, 20)

        def metin(kutu, yazi_, boy, renk, aile=None, kalin=False, hiza=Qt.AlignLeft):
            f = QFont(self.font())
            if aile:
                f.setFamilies([aile, "Georgia"])
            f.setPixelSize(boy)
            f.setBold(kalin)
            p.setFont(f)
            p.setPen(QColor(renk))
            p.drawText(kutu, hiza | Qt.AlignVCenter, yazi_)

        metin(QRectF(0, 24, self.EN, 44), yazi("r_baslik"), 34, "#ffe7b0",
              baslik_fontu(), hiza=Qt.AlignHCenter)
        metin(QRectF(0, 70, self.EN, 24), yazi("r_alt"), 14, "#b9c6de",
              hiza=Qt.AlignHCenter)
        for i, (simge, baslik, aciklama) in enumerate(self.satirlar):
            y = 112 + i * self.SATIR
            p.setPen(QPen(QColor(255, 255, 255, 50), 1))
            p.setBrush(QColor(255, 255, 255, 18))
            p.drawEllipse(QPointF(56, y + 26), 20, 20)
            p.save()
            p.translate(56, y + 26)
            p.scale(1.35, 1.35)
            self.simge(p, simge)
            p.restore()
            metin(QRectF(92, y + 6, self.EN - 110, 20), baslik, 15, "#ffffff", kalin=True)
            metin(QRectF(92, y + 27, self.EN - 110, 20), aciklama, 13, "#b9c6de")
        metin(QRectF(20, self.height() - 100, self.EN - 40, 22), yazi("r_son"), 12,
              "#ffd98a", hiza=Qt.AlignHCenter)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffd98a" if self.ustunde else "#f2c063"))
        p.drawRoundedRect(self.dugme(), 19, 19)
        metin(self.dugme(), yazi("r_tamam"), 15, "#1b2233", kalin=True,
              hiza=Qt.AlignHCenter)

    @staticmethod
    def simge(p, ad):
        beyaz = QColor("#f4f6ff")
        if ad in ("gunes", "kalem"):
            dugme_simgesi(p, ad)
        elif ad == "fare":
            p.setPen(QPen(QColor("#22283a"), .8))
            p.setBrush(beyaz)
            p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in (
                (-4, -7), (-4, 5.5), (-1.1, 2.9), (1, 7.4), (3, 6.5), (1.1, 2.2), (4.9, 1.9))]))
        elif ad == "hediye":
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#d62839"))
            p.drawRoundedRect(QRectF(-7, -3, 14, 10.5), 1.4, 1.4)
            p.setBrush(QColor("#ffe08a"))
            p.drawRect(QRectF(-1.3, -3, 2.6, 10.5))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#ffe08a"), 1.5))
            p.drawEllipse(QPointF(-2.8, -5.2), 2.6, 1.9)
            p.drawEllipse(QPointF(2.8, -5.2), 2.6, 1.9)
        elif ad == "tasi":
            p.setPen(QPen(beyaz, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for _i in range(4):
                p.drawLine(QPointF(0, 0), QPointF(0, -7.5))
                p.drawLine(QPointF(0, -7.5), QPointF(-2.2, -5.2))
                p.drawLine(QPointF(0, -7.5), QPointF(2.2, -5.2))
                p.rotate(90)
        else:                                  # farenin sağ tuşu
            p.setPen(QPen(beyaz, 1.3))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(-5, -7.5, 10, 15), 5, 5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#f2c063"))
            yol = QPainterPath(QPointF(.8, -6.6))
            yol.cubicTo(3.2, -6.4, 4.2, -4.6, 4.2, -1)
            yol.lineTo(.8, -1)
            yol.closeSubpath()
            p.drawPath(yol)


# --------------------------------------------------------------- Kar penceresi
class Sus(QWidget):
    def __init__(self, demo=False):
        super().__init__()
        self.demo = demo
        if demo:
            self.resize(1100, 680)
            self.setWindowTitle("Yılbaşı demo")
        else:
            # Şeffaf, tıklamaları alttaki ikonlara geçiren, en altta duran pencere
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool
                                | Qt.WindowStaysOnBottomHint
                                | Qt.WindowTransparentForInput
                                | Qt.WindowDoesNotAcceptFocus)
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setAttribute(Qt.WA_ShowWithoutActivating)
            # availableGeometry görev çubuğunu saymaz: kar onun üstünde birikir
            self.setGeometry(QApplication.primaryScreen().availableGeometry())

        self.t = 0.0
        self.taneler = [Tane(self.width(), self.height())
                        for _ in range(KAR_SAYISI)]
        self.ikon_yuzey = {}
        self.sekiller = {}
        self.aranan = set()
        self.gunes = 0.0                       # 0: yok, 1: tam açık
        self.gunes_kalan = 0.0
        self.sayac_acik = True
        self.kutlanan = 0                      # en son kutlanan yıl
        self.parti = None                      # havai fişek penceresi
        self.gunes_sabit = False               # düğmeyle açıldı: kara basana dek
        self.damlalar = []
        self.zemin_kur()
        self.agac = AgacPenceresi(self)
        self.ikonlari_yenile()

        self.fps = FPS
        self.kare = QTimer(self, interval=1000 // FPS, timeout=self.ilerle)
        self.kare.start()
        self.tara = QTimer(self, interval=8000, timeout=self.ikonlari_yenile)
        self.tara.start()
        # Açılıştan, duruştan ve gösteriden sonra fazla belleği bırak
        self.birak = QTimer(self, interval=5000, singleShot=True, timeout=bellegi_birak)
        self.birak.start()
        self.saat = QTimer(self, interval=500, timeout=self.saate_bak)
        self.saat.start()
        if not demo and sys.platform == "win32":
            self.guc = QTimer(self, interval=1000, timeout=self.guc_ayarla)
            self.guc.start()

    def guc_ayarla(self):
        """Saniyede bir: çalışmalı mı, ne hızda? Masrafı yok denecek kadar az."""
        from ctypes import wintypes as w
        k, u = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")

        # Pil: fişte değilse yavaşla, pil tasarrufu açıksa dur
        guc = (ctypes.c_ubyte * 12)()
        k.GetSystemPowerStatus(guc)
        fps = PIL_FPS if guc[0] == 0 else FPS
        if fps != self.fps and self.agac.tutulan is None:
            self.fps = fps
            self.kare.setInterval(1000 // fps)
        tasarruf = guc[3] == 1

        # İşlemci: Unity, derleme vb. çalışırken aradan çekil
        zaman = (ctypes.c_uint64 * 3)()
        k.GetSystemTimes(ctypes.byref(zaman, 0), ctypes.byref(zaman, 8),
                         ctypes.byref(zaman, 16))
        bos, toplam = zaman[0], zaman[1] + zaman[2]
        eski, self.cpu_eski = getattr(self, "cpu_eski", None), (bos, toplam)
        if eski and toplam > eski[1]:
            yuzde = 100 * (1 - (bos - eski[0]) / (toplam - eski[1]))
            self.cpu = getattr(self, "cpu", yuzde) * .7 + yuzde * .3
        cpu = getattr(self, "cpu", 0)
        # Sürekli durup kalkmasın diye geri dönmek için 15 puan pay
        self.yogun = cpu > (CPU_SINIRI - 15 if getattr(self, "yogun", False)
                            else CPU_SINIRI)

        # Başında kimse yok mu?
        son = (w.DWORD * 2)(8, 0)
        u.GetLastInputInfo(son)
        k.GetTickCount.restype = w.DWORD
        bosta = ((k.GetTickCount() - son[1]) & 0xFFFFFFFF) / 1000 > BOSTA_DUR

        self.bosta = bosta
        dur = (tasarruf or self.yogun or bosta or not self.gorunuyor_mu(u)) \
            and not self.parti and self.agac.tutulan is None and not self.agac.surpriz
        if dur and self.kare.isActive():
            self.kare.stop()
            self.tara.stop()
            self.birak.start()                 # duruyorken RAM de tutma
        elif not dur and not self.kare.isActive():
            self.birak.stop()
            self.kare.start()
            self.tara.start()

    def gorunuyor_mu(self, u):
        """Masaüstüne serpilmiş noktalara bakar: üstlerinde pencere var mı?"""
        from ctypes import wintypes as w
        u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [w.POINT], w.HWND
        u.GetAncestor.argtypes, u.GetAncestor.restype = [w.HWND, w.UINT], w.HWND
        u.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
        bizim = {int(self.winId()), int(self.agac.winId())}
        oran = QApplication.primaryScreen().devicePixelRatio()
        g, a = self.geometry(), self.agac.geometry()

        def acik(x, y):
            ust = u.WindowFromPoint(w.POINT(int(x * oran), int(y * oran)))
            ust = u.GetAncestor(ust, 2) if ust else None
            if not ust or ust in bizim:
                return True
            sinif = ctypes.create_unicode_buffer(64)
            u.GetClassNameW(ust, sinif, 64)
            return sinif.value in ("Progman", "WorkerW")

        if any(acik(a.x() + a.width() * i, a.y() + a.height() * j)
               for i, j in ((.5, .4), (.35, .75), (.65, .75))):
            return True
        nokta = [acik(g.x() + g.width() * (i + .5) / 6, g.y() + g.height() * (j + .5) / 4)
                 for i in range(6) for j in range(4)]
        return sum(nokta) >= 4                 # ekranın en az altıda biri açık

    # --- yeni yıl
    def saate_bak(self):
        an = simdi()
        yil, kalan = yila_kalan()
        if kalan <= 11 and self.kutlanan != yil:
            self.kutla(yil, kalan)             # son 10 saniye ekranda sayılır
        elif (an.month == 1 and an.day == 1 and self.kutlanan != an.year
              and not getattr(self, "bosta", False)):
            self.kutla(an.year, 0)             # gece yarısı uyuyordu: açılınca

    def kutla(self, yil, kalan=0, prova=False):
        if self.parti:
            return
        if not prova:
            self.kutlanan = yil
            self.agac.kaydet()
        self.parti = HavaiFisek(self, yil, kalan)
        self.agac.agac.parti = True

    def kutlama_bitti(self):
        self.parti = None
        self.agac.agac.parti = False
        self.birak.start()

    def zemin_kur(self):
        self.zemin = zemin_yuzeyi(self.width(), self.height())

    def resizeEvent(self, _):
        if hasattr(self, "agac"):
            self.zemin_kur()
            self.agac.yerles()

    def ikon_kutulari(self):
        """(ad, sol, üst, kenar): ikon resminin ekrandaki karesi."""
        if self.demo:
            return [(DEMO[(s + i) % 4], 40 + s * 95, 34 + i * 105, 52)
                    for s in range(3) for i in range(5)]
        if sys.platform != "win32":
            return []
        oran = QApplication.primaryScreen().devicePixelRatio()
        g = self.geometry()
        try:
            ikonlar = ikonlari_bul()
        except (OSError, AttributeError, ctypes.ArgumentError) as hata:
            if not getattr(self, "hata_yazildi", False):
                print("İkonların yeri okunamadı:", hata)
                self.hata_yazildi = True
            return []
        # Windows öğenin yerini verir, resim onun IKON_PAY kadar altında başlar
        return [(ad, x / oran - g.x(), y / oran - g.y() + IKON_PAY, kenar)
                for ad, x, y, kenar in ikonlar]

    def ikonlari_yenile(self):
        kutular = self.ikon_kutulari()
        adlar = {k[0] for k in kutular}
        if adlar - self.aranan:                # yeni ikon var: şekilleri öğren
            self.aranan |= adlar
            try:
                # Piksel başına 1 bit yeter: 256'lık ikon 64 yerine 8 KB
                self.sekiller = {
                    ad: a if a is None else (np.packbits(a > 90, axis=1), *a.shape)
                    for ad, a in (demo_sekilleri() if self.demo
                                  else ikon_sekilleri()).items()}
            except (OSError, AttributeError, ctypes.ArgumentError) as hata:
                print("İkon şekilleri okunamadı, genel şekil kullanılacak:", hata)
        yeni = {}
        for ad, sol, ust, kenar in kutular:
            if kenar < 12 or not (0 <= sol < self.width()
                                  and 0 <= ust < self.height()):
                continue
            anahtar = (ad, round(sol), round(ust), round(kenar))
            # Yeri değişmeyen ikon karını korur, taşınanınki dökülür
            yeni[anahtar] = self.ikon_yuzey.get(anahtar) or ikon_yuzeyleri(
                sol, ust, kenar, self.sekiller.get(ad))
        self.ikon_yuzey = yeni
        if not self.demo:
            self.lower()                       # kar hep ağacın arkasında kalsın

    def yuzeyler(self):
        return [y for liste in self.ikon_yuzey.values() for y in liste] + [self.zemin]

    def kari_temizle(self):
        self.ikon_yuzey = {}
        self.zemin_kur()
        self.ikonlari_yenile()

    def hizli_mod(self, acik):
        """Ağaç sürüklenirken karı seyrelt, işlemciyi sürüklemeye bırak."""
        self.kare.setInterval(100 if acik else 1000 // self.fps)
        if sys.platform == "win32":
            geri_plana_al(not acik)

    def basa_al(self, k):
        k.yenile(self.width())
        k.bekle = self.gunesli()               # güneş varken yeni kar yağmasın

    def gunesli(self):
        return self.gunes_sabit or self.gunes_kalan > 0

    def hava_degis(self):
        """Kar yağıyorsa güneşe, güneş varsa kara geçer."""
        self.gunes_sabit = not self.gunesli()
        self.gunes_kalan = 0.0
        if not self.gunes_sabit:
            self.kari_baslat()

    def kari_baslat(self):
        for k in self.taneler:
            k.yenile(self.width())
            k.y = -random.uniform(5, self.height())

    def gunesi_ilerlet(self, dt, yuzeyler):
        z = self.zemin
        if (GUNES_SURESI and not self.gunesli()
                and sum(z.h) >= GUNES_ESIGI * sum(z.sinir)):
            self.gunes_kalan = GUNES_SURESI
        if self.gunes_kalan > 0:
            self.gunes_kalan = max(0.0, self.gunes_kalan - dt)
            if not self.gunes_kalan:
                self.kari_baslat()
        self.gunes += (self.gunesli() - self.gunes) * min(1, dt * 1.6)
        if self.gunesli():
            for yz in yuzeyler:
                # Güneşin doğması da zaman alıyor, o yüzden süreyi biraz kısalt
                yz.eri(self.gunes * dt / (ERIME_SURESI * .8))
                if yz.ikon and max(yz.h) > 1 and random.random() < dt * 1.2:
                    self.damlalar.append([random.uniform(yz.sol, yz.sag),
                                          max(yz.taban) + 3, 20.0])
        for d in self.damlalar:                # eriyen su damlaları
            d[2] += 420 * dt
            d[1] += d[2] * dt
        self.damlalar = [d for d in self.damlalar if d[1] < self.height()]

    def gunes_ciz(self, p):
        g = self.gunes
        if g > .01:
            x = self.width() - 170 if self.agac.sagda else 170
            y = -70 + 190 * g                  # yukarıdan iner, geri çıkar
            gunes_diski(p, x, y, 30, g, self.t)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(150, 205, 255, 220))
        for x, y, _ in self.damlalar:
            p.drawEllipse(QPointF(x, y), 1.5, 2.8)

    def ilerle(self):
        dt = 1 / self.fps
        self.t += dt
        ruzgar = math.sin(self.t * .25) * 14
        yuzeyler = self.yuzeyler()
        self.gunesi_ilerlet(dt, yuzeyler)
        for k in self.taneler:
            if k.bekle:
                continue
            if self.gunes > .95:               # havadaki taneler de eridi
                self.basa_al(k)
                continue
            if k.kay:                          # dolu ikonun üstünden kayıyor
                yz, yon = k.kay
                k.x += yon * 45 * dt
                if yz.sol <= k.x <= yz.sag:
                    i = yz.sutun(k.x)
                    k.y = yz.taban[i] - yz.h[i] - k.r * .5
                else:                          # kenara geldi, aşağı dökülsün
                    k.x += yon * 2
                    k.kay = None
                continue
            k.y += k.hiz * dt
            k.x += (ruzgar + math.sin(self.t * 1.3 + k.faz) * 16) * dt
            for yz in yuzeyler:
                if yz.kondu_mu(k.x, k.y):
                    if yz.dolu_mu(k.x):
                        k.kay = (yz, yz.kayma_yonu(k.x))
                    else:
                        yz.ekle(k.x, k.r)
                        self.basa_al(k)
                    break
            else:
                if k.y > self.height() + 10:
                    self.basa_al(k)
        self.agac.ilerle(dt)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.demo:
            p.fillRect(self.rect(), QColor("#1b2a49"))
            for ad, x, y, kenar in self.ikon_kutulari():
                p.drawImage(QRectF(x, y, kenar, kenar), demo_resmi(ad))

        self.gunes_ciz(p)

        # Birikmiş ve yağan kar
        for yz in self.yuzeyler():
            yz.ciz(p)
        p.setPen(Qt.NoPen)
        p.setOpacity(1 - self.gunes)           # güneşte havadaki kar solar
        a = self.agac.geometry()
        if not self.demo:
            a.translate(-self.x(), -self.y())
        for k in self.taneler:
            # Ağacın önünden geçenleri ağaç penceresi çiziyor; iki kere çizme
            if a.x() < k.x < a.x() + a.width() and a.y() < k.y < a.y() + a.height():
                continue
            p.setBrush(QColor(255, 255, 255, int(110 + k.r * 42)))
            p.drawEllipse(QPointF(k.x, k.y), k.r, k.r)


def bellek():
    """(şu an kullanılan RAM, en çok kullanılan RAM) MB olarak."""
    if sys.platform != "win32":
        return 0.0, 0.0
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = w.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]
    b = (ctypes.c_size_t * 9)()                # ilk alan: boyut + sayfa hatası sayısı
    ctypes.cast(b, ctypes.POINTER(w.DWORD))[0] = ctypes.sizeof(b)
    k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), b, ctypes.sizeof(b))
    return round(b[2] / 2 ** 20, 1), round(b[1] / 2 ** 20, 1)


def bellegi_birak():
    """Açılışta ya da gösteride kullanılıp artık gerekmeyen belleği geri verir."""
    gc.collect()
    QPixmapCache.clear()
    if sys.platform == "win32":
        from ctypes import wintypes as w
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = w.HANDLE
        k.SetProcessWorkingSetSize.argtypes = [w.HANDLE, ctypes.c_size_t, ctypes.c_size_t]
        tam = ctypes.c_size_t(-1)
        k.SetProcessWorkingSetSize(k.GetCurrentProcess(), tam, tam)


def geri_plana_al(acik=True):
    """Windows'a "bu iş acil değil" de: önce diğer programlar çalışsın."""
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = w.HANDLE
    k.SetPriorityClass.argtypes = [w.HANDLE, w.DWORD]
    ben = k.GetCurrentProcess()
    k.SetPriorityClass(ben, 0x4000 if acik else 0x20)  # normalin altı / normal
    try:                                       # verimlilik modu (EcoQoS)
        k.SetProcessInformation.argtypes = [w.HANDLE, ctypes.c_int,
                                            ctypes.c_void_p, w.DWORD]
        k.SetProcessInformation(ben, 4, (w.ULONG * 3)(1, 1, int(acik)), 12)
        # RAM daralırsa Windows önce bizden alsın (bellek önceliği: çok düşük)
        k.SetProcessInformation(ben, 0, (w.ULONG * 1)(1), 4)
    except AttributeError:
        pass                                   # eski Windows


def pythonw():
    """Terminal penceresi açmayan Python."""
    yol = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return yol if os.path.lexists(yol) else sys.executable


PAKET = getattr(sys, "frozen", False)   # .exe olarak mı çalışıyoruz?
STORE = "\\WindowsApps\\" in sys.executable and PAKET   # Store'dan mı kuruldu?


def kisayol_yaz(yol, hedef, arguman, klasor, simge):
    """Windows'un kendi arayüzüyle (IShellLink) .lnk dosyası yazar."""
    from ctypes import wintypes as w
    P, vp = ctypes.POINTER, ctypes.c_void_p
    ole = ctypes.WinDLL("ole32")
    ole.CoCreateInstance.argtypes = [vp, vp, w.DWORD, vp, P(vp)]
    birak = com_metot(2)
    link, dosya = vp(), vp()
    if ole.CoCreateInstance(guid("00021401-0000-0000-C000-000000000046"), None, 1,
                            guid("000214F9-0000-0000-C000-000000000046"),
                            ctypes.byref(link)) != 0:
        raise OSError("kısayol oluşturulamadı")
    try:
        metin = w.LPCWSTR
        com_metot(20, metin)(link, hedef)
        com_metot(11, metin)(link, arguman)
        com_metot(9, metin)(link, klasor)
        com_metot(17, metin, ctypes.c_int)(link, simge, 0)
        if com_metot(0, vp, P(vp))(link, guid("0000010B-0000-0000-C000-000000000046"),
                                   ctypes.byref(dosya)) != 0:
            raise OSError("kısayol kaydedilemedi")
        try:
            if com_metot(6, metin, w.BOOL)(dosya, yol, True) != 0:
                raise OSError("kısayol kaydedilemedi")
        finally:
            birak(dosya)
    finally:
        birak(link)


def kisayol_koy(simge):
    """Masaüstüne aç/kapa kısayolu koyar."""
    dosya = "" if PAKET else os.path.abspath(__file__)
    hedef = sys.executable if PAKET else pythonw()
    simge.pixmap(64, 64).save(str(SIMGE), "ICO")
    masa = QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)
    try:
        kisayol_yaz(os.path.join(os.path.normpath(masa), "New Years Tree.lnk"), hedef,
                    f'"{dosya}"' if dosya else "", os.path.dirname(dosya or hedef),
                    str(SIMGE))
    except OSError as hata:
        print("Kısayol:", hata)
    KISAYOL.write_text(dosya or hedef, "utf-8")


def kisayol_sor(simge):
    """İlk açılışta (ya da program taşındıysa) bir kere sorar."""
    yer = sys.executable if PAKET else os.path.abspath(__file__)
    if STORE:
        return
    if PAKET and Path(yer).with_name("unins000.exe").exists():
        return                                 # kısayolu kurulum programı koydu
    if KISAYOL.exists() and KISAYOL.read_text("utf-8") == yer:
        return
    KISAYOL.write_text(yer, "utf-8")           # hayır dese de bir daha sorma
    kutu = QMessageBox(QMessageBox.Question, AD, yazi("kisayol_sor"),
                       QMessageBox.Yes | QMessageBox.No)
    kutu.setWindowIcon(simge)
    kutu.setWindowFlag(Qt.WindowStaysOnTopHint)
    if kutu.exec() == QMessageBox.Yes:
        kisayol_koy(simge)


def kendini_dene():
    """--selftest: Windows'a özel kısımları bir kere çalıştırır (CI için)."""
    app = QApplication(sys.argv)
    sus = Sus()
    sus.show()
    sus.agac.show()
    sonuc = {"platform": sys.platform}
    if sys.platform == "win32":
        ikonlar, sekiller = [], ikon_sekilleri()
        try:
            ikonlar = ikonlari_bul()
        except OSError as hata:                # CI'da masaüstü olmayabilir
            sonuc["ikon_hata"] = str(hata)
        sonuc["ikon"] = len(ikonlar)
        sonuc["ornek"] = ikonlar[:3]
        sonuc["sekil"] = len(sekiller)
        sonuc["eslesen"] = sum(k[0] in sekiller for k in ikonlar)
        sus.guc_ayarla()
        sus.guc_ayarla()
        deneme = os.path.abspath("selftest-ığş.lnk")
        kisayol_yaz(deneme, sys.executable, '"a b"', os.getcwd(), sys.executable)
        sonuc["kisayol"] = os.path.getsize(deneme) > 0
        os.remove(deneme)
    for _ in range(60):
        sus.ilerle()
        app.processEvents()
    sus.kutla(2027, 1, prova=True)
    for _ in range(90):
        sus.parti.ilerle()
    sus.parti.grab()
    sus.hava_degis()
    sus.agac.duzenle_degis()
    sus.agac.grab()
    sus.grab()
    sus.agac.duzenle_degis()
    for model in MODELLER:
        sus.agac.agac.model_sec(model)
        sus.agac.yeniden_ciz()
        sus.agac.grab()
    for tema in TEMALAR:
        sus.agac.agac.tema_giydir(tema)
    for h in [q[3] for q in sus.agac.agac.ekranda if not isinstance(q[3][3], str)]:
        sus.agac.hediye_ac(h)
        for _ in range(30):
            sus.agac.ilerle(.04)
        sus.agac.grab()
    Rehber().grab()
    sus.agac.surpriz = sus.agac.agac.acilan = None
    sus.agac.agac.model_sec("klasik")
    sonuc["ram_once"], sonuc["ram_en_cok"] = bellek()
    bellegi_birak()
    for _ in range(120):
        sus.ilerle()
        app.processEvents()
    sonuc["ram_calisirken"] = bellek()[0]
    bellegi_birak()
    sonuc["ram_dururken"] = bellek()[0]
    sonuc["tamam"] = True
    metin = json.dumps(sonuc)
    if sys.stdout:
        print(metin)
    Path("selftest.json").write_text(metin, "utf-8")


def main():
    if "--selftest" in sys.argv:
        kendini_dene()
        return
    demo = "--demo" in sys.argv
    prova = "--party" in sys.argv
    if prova:
        global SAAT_FARKI
        an = datetime.now()
        SAAT_FARKI = datetime(an.year + 1, 1, 1) - an - timedelta(seconds=15)
    KLASOR.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32" and not demo:
        if not PAKET and os.path.basename(sys.executable).lower() == "python.exe" and (
                pythonw() != sys.executable):
            # Terminalden açıldı: arka planda yeniden başlat, terminali bırak
            import subprocess
            subprocess.Popen([pythonw(), os.path.abspath(__file__), *sys.argv[1:]],
                             creationflags=0x00000008 | 0x00000200, close_fds=True)
            print("Tamam! Terminali kapatabilirsin. / You can close this terminal.")
            return
        if sys.stdout is None:
            sys.stdout = sys.stderr = open(GUNLUK, "w", encoding="utf-8", buffering=1)
    if sys.platform == "win32":
        geri_plana_al()

    app = QApplication(sys.argv)
    QPixmapCache.setCacheLimit(512)            # varsayılan 10 MB, bize gerekmez
    app.setApplicationName(AD)
    app.setQuitOnLastWindowClosed(demo)
    if not demo:
        # Zaten açıksa ona "kapan" de: kısayol böylece aç/kapa düğmesi olur.
        # İki kopya 1 baytlık ortak bellekle haberleşir, ağ kullanılmaz.
        hat = QSharedMemory("new-years-tree")
        for _ in range(30):
            if hat.attach():
                if hat.data() is not None:
                    hat.data()[0] = 1
                hat.detach()
                if not prova:
                    return
            elif hat.create(1) and hat.data() is not None:
                hat.data()[0] = 0
                dinle = QTimer(app, interval=300)
                dinle.timeout.connect(lambda: hat.data()[0] == 1 and app.quit())
                dinle.start()
                break
            # Öbür kopya tam o anda açılıyor ya da kapanıyor: biraz bekle.
            # Olmazsa ağaç yine açılır, sadece kısayolla kapanmaz.
            QThread.msleep(100)

    sus = Sus(demo)
    if prova:
        sus.kutlanan = 0
        sus.agac.kaydet = lambda: None         # prova ayarlara yazılmasın
    sus.show()
    if not demo:
        sus.agac.show()
        sus.lower()
        simge = sus.agac.agac.simge()
        menu = QMenu()

        def sayac_degis():
            sus.sayac_acik = not sus.sayac_acik
            sus.agac.kaydet()

        isler = [("isik", sus.agac.isik_degis), ("don", sus.agac.don_degis),
                 ("buyut", lambda: sus.agac.boyut_degis(40)),
                 ("kucult", lambda: sus.agac.boyut_degis(-40)),
                 ("kose", sus.agac.taraf_degis), ("hava", sus.hava_degis),
                 ("temizle", sus.kari_temizle), ("sayac", sayac_degis),
                 ("prova", lambda: sus.kutla(yila_kalan()[0], 5, prova=True))]
        if sys.platform == "win32" and not STORE:
            isler.append(("kisayol", lambda: kisayol_koy(simge)))

        def liste(anahtar, on_ek, adlar, simdiki, sec):
            """İçinden biri seçilen alt menü."""
            alt = menu.addMenu(yazi(anahtar))
            grup = QActionGroup(alt)
            for ad in adlar:
                e = grup.addAction(yazi(on_ek + ad))
                e.setCheckable(True)
                e.setData(ad)
                e.triggered.connect(lambda _=False, a=ad: sec(a))
                alt.addAction(e)

            def tazele():
                for e in grup.actions():
                    e.setChecked(e.data() == simdiki())
                    if e.data() == "benim":
                        e.setVisible(sus.agac.tema == "benim" or bool(sus.agac.benim))
            alt.aboutToShow.connect(tazele)

        def rehber_ac():
            if getattr(sus, "rehber", None):
                sus.rehber.raise_()
                return

            def bitti():
                sus.rehber = None
                sus.birak.start()
                if not sus.agac.rehber_goruldu:
                    sus.agac.rehber_goruldu = True
                    sus.agac.kaydet()
            sus.rehber = Rehber(bitti)
            sus.rehber.show()
            sus.rehber.activateWindow()

        def ilk_acilis():
            if sys.platform == "win32":
                kisayol_sor(simge)
            if not sus.agac.rehber_goruldu and not prova:
                rehber_ac()

        liste("model", "m_", MODELLER, lambda: sus.agac.agac.model, sus.agac.model_sec)
        liste("tema", "t_", (*TEMALAR, "benim"), lambda: sus.agac.tema, sus.agac.tema_sec)
        menu.addSeparator()
        isler.append(("rehber", rehber_ac))
        for anahtar, is_ in (*isler, ("cik", app.quit)):
            eylem = QAction(yazi(anahtar), menu)
            eylem.triggered.connect(lambda _=False, f=is_: f())
            menu.addAction(eylem)
        sus.agac.menu = menu
        tepsi = QSystemTrayIcon(simge, app)
        tepsi.setToolTip(AD)
        tepsi.setContextMenu(menu)
        tepsi.show()
        QTimer.singleShot(800, ilk_acilis)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
