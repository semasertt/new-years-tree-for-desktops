"""
macOS'a özel kısımlar: pencerelerin yeri ve sırası, Dock, masaüstü ikonları, izin.

Yalnızca Mac'te yüklenir. Klavyeyi ya da fareyi dinlemez, ekranı kaydetmez,
internete çıkmaz. İkonların yerini, kullanıcı izin verdiyse, Finder'a sorar.
"""
import ctypes
import os
import signal
import subprocess
import threading

import numpy as np
import objc
import Quartz
from AppKit import (NSApplication, NSApplicationActivationPolicyAccessory,
                    NSApplicationActivationPolicyRegular,
                    NSCompositingOperationSourceOver, NSEvent, NSGraphicsContext,
                    NSImage, NSWindow, NSWindowCollectionBehaviorCanJoinAllSpaces,
                    NSWindowCollectionBehaviorIgnoresCycle,
                    NSWindowCollectionBehaviorStationary, NSWorkspace)
from Foundation import (NSURL, NSAppleEventManager, NSMakeRect, NSObject, NSProcessInfo,
                        NSZeroRect)
from PySide6.QtCore import QObject, QProcess, QRect, Signal
from PySide6.QtGui import QGuiApplication

# Masaüstü ikonlarının hemen üstü. Sıradan her pencere bundan yukarıdadır, onun
# için ağaç ve kar hiçbir programın önüne çıkmaz; masaüstü gösterilince de kalır.
IKON_KATI = Quartz.CGWindowLevelForKey(Quartz.kCGDesktopIconWindowLevelKey)
KAR_KATI, PERDE_KATI, AGAC_KATI = IKON_KATI + 1, IKON_KATI + 2, IKON_KATI + 3
KUTLAMA_KATI = 25                          # menü çubuğunun da üstü (NSStatusWindowLevel)
HER_MASAUSTUNDE = (NSWindowCollectionBehaviorCanJoinAllSpaces
                   | NSWindowCollectionBehaviorStationary
                   | NSWindowCollectionBehaviorIgnoresCycle)

# Türkçe/İngilizce yazıların Mac'te değişenleri
METIN = {
    "tr": {
        "cubuk": "Dock'ta göster",
        "ipucu_boyut": "İki parmakla kaydır: boyut  ·  Sürükle: taşı",
        "ikon_kar": "Kar ikonlarda da biriksin",
        "ikon_sor": "Kar masaüstü ikonlarının üstünde de biriksin mi?",
        "ikon_sor_alt": "Bunun için macOS, Finder'ı denetleme izni isteyecek. "
                        "Uygulama yalnızca ikonların adını, türünü ve yerini sorar; "
                        "hiçbir dosyayı değiştirmez ve hiçbir yere göndermez.\n\n"
                        "İzin vermezsen kar yine yağar, yalnızca ikonlarda birikmez.",
        "ikon_evet": "Evet, biriksin", "ikon_hayir": "Hayır",
        "izin_yok": "Finder izni kapalı",
        "izin_yok_alt": "Karın ikonlarda birikmesi için Sistem Ayarları > Gizlilik ve "
                        "Güvenlik > Otomasyon bölümünde New Year's Tree altındaki "
                        "Finder'ı aç, sonra bu seçeneğe yeniden tıkla.",
        "ayarlari_ac": "Ayarları aç", "tamam": "Tamam",
        "r_satir": [
            ("fare", "Ağacın üstüne gel", "Düğmeler yalnızca o zaman görünür."),
            ("gunes", "Kar ve güneş", "Güneşe bas, biriken kar erisin."),
            ("kalem", "Kendin süsle", "Kaleme bas, bir renk seç, süse tıkla."),
            ("hediye", "Hediyeleri aç", "Kutulara tıkla, içlerinde sürpriz var."),
            ("tasi", "Taşı, büyüt, çevir", "Sürükle: taşı  ·  Kıstır: boyut  ·  Yana kaydır: çevir"),
            ("menu", "Daha fazlası sağ tıkta", "İki parmakla dokun: modeller, renkler, kar miktarı."),
            ("carpi", "Kapat", "Çarpıya bas ya da Dock'taki ağaca tıkla."),
        ],
        "r_son": "Yılbaşı gecesi Mac'in açıksa havai fişekler seni bekliyor.",
    },
    "en": {
        "cubuk": "Show in the Dock",
        "ipucu_boyut": "Scroll with two fingers to resize, drag to move",
        "ikon_kar": "Snow on desktop icons",
        "ikon_sor": "Let snow settle on your desktop icons too?",
        "ikon_sor_alt": "macOS will ask you to let the app control Finder. The app only "
                        "asks for the name, type and position of your icons. It changes "
                        "no files and sends nothing anywhere.\n\n"
                        "If you say no, it still snows, just not on the icons.",
        "ikon_evet": "Yes, please", "ikon_hayir": "No",
        "izin_yok": "Finder access is off",
        "izin_yok_alt": "To let snow settle on your icons, open System Settings > Privacy "
                        "& Security > Automation, turn on Finder under New Year's Tree, "
                        "then choose this option again.",
        "ayarlari_ac": "Open Settings", "tamam": "OK",
        "r_satir": [
            ("fare", "Hover over the tree", "Its buttons appear only then."),
            ("gunes", "Snow and sun", "Press the sun to melt the snow."),
            ("kalem", "Make it yours", "Press the pencil, pick a color, click an ornament."),
            ("hediye", "Open the gifts", "Click a box to find a little surprise."),
            ("tasi", "Move, resize, turn", "Drag: move  ·  Pinch: resize  ·  Scroll sideways: turn"),
            ("menu", "Right-click for more", "Tap with two fingers: styles, colors, snow."),
            ("carpi", "Close it", "Press the cross, or click the tree in the Dock."),
        ],
        "r_son": "Leave your Mac on at midnight on New Year's Eve for the fireworks.",
    },
}


# ----------------------------------------------------------------- Pencereler
def pencere(widget):
    """Qt penceresinin arkasındaki NSWindow."""
    return objc.objc_object(c_void_p=int(widget.winId())).window()


def yerlestir(widget, kat, fare=None):
    """Pencereyi masaüstü katına koyar; her Space'te görünür, gölgesi olmaz.

    fare: True tıklamaları alır, False alttakine geçirir, None dokunma.
    """
    w = pencere(widget)
    if w is None:
        return
    if w.level() != kat:
        w.setLevel_(kat)
    if w.collectionBehavior() != HER_MASAUSTUNDE:
        w.setCollectionBehavior_(HER_MASAUSTUNDE)
        w.setHasShadow_(False)
        w.setCanHide_(False)                   # Cmd+H ağacı götürmesin
        if hasattr(w, "setHidesOnDeactivate_"):
            w.setHidesOnDeactivate_(False)
    if fare is not None and bool(w.ignoresMouseEvents()) == fare:
        w.setIgnoresMouseEvents_(not fare)


def fareyi_al(widget, al):
    """Ağacın saydam köşeleri altındaki ikonlara tıklamayı engellemesin."""
    w = pencere(widget)
    if w is not None and bool(w.ignoresMouseEvents()) == al:
        w.setIgnoresMouseEvents_(not al)


def farenin_altinda():
    """Farenin altındaki en üst pencere: (numarası, katı). Boşsa (0, çok aşağı)."""
    no = NSWindow.windowNumberAtPoint_belowWindowWithWindowNumber_(
        NSEvent.mouseLocation(), 0)
    if no <= 0:
        return 0, IKON_KATI - 1000
    bilgi = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionIncludingWindow, no)
    return no, int(bilgi[0].get("kCGWindowLayer", 0)) if bilgi else IKON_KATI - 1000


def agac_acikta(agac):
    """Farenin olduğu yerde ağacın önünde başka bir pencere var mı? Yoksa True."""
    return farenin_altinda()[1] <= AGAC_KATI


def masaustunde():
    """Fare masaüstünün (bir programın ya da ağacın değil) üstünde mi?"""
    return farenin_altinda()[1] <= KAR_KATI


def fare_basili():
    return bool(NSEvent.pressedMouseButtons() & 1)


def finder_onde():
    on = NSWorkspace.sharedWorkspace().frontmostApplication()
    return on is None or on.bundleIdentifier() == "com.apple.finder"


def pencere_kutulari():
    """Ekrandaki sıradan pencerelerin kutuları (içeriklerine bakılmaz)."""
    ben, kutular = os.getpid(), []
    for w in Quartz.CGWindowListCopyWindowInfo(
            Quartz.kCGWindowListOptionOnScreenOnly
            | Quartz.kCGWindowListExcludeDesktopElements, 0) or ():
        if (0 <= w.get("kCGWindowLayer", 0) <= 8 and w.get("kCGWindowAlpha", 1) > .5
                and w.get("kCGWindowOwnerPID") != ben):
            b = w["kCGWindowBounds"]
            kutular.append((b["X"], b["Y"], b["X"] + b["Width"], b["Y"] + b["Height"]))
    return kutular


def kilitli():
    """Ekran kilitli mi, oturum arkada mı?"""
    d = Quartz.CGSessionCopyCurrentDictionary()
    return d is not None and (bool(d.get("CGSSessionScreenIsLocked", 0))
                              or not d.get("kCGSSessionOnConsoleKey", 1))


def one_gel():
    """Menü ve kartlar açılırken: dışına tıklayınca kapanabilsinler."""
    NSApplication.sharedApplication().activateIgnoringOtherApps_(True)


def tik_titresimi():
    """Boy sınırına gelince trackpad'de hafif bir tık."""
    from AppKit import NSHapticFeedbackManager
    NSHapticFeedbackManager.defaultPerformer().performFeedbackPattern_performanceTime_(1, 1)


# ------------------------------------------------------------------ Ekran, Dock
def ekran_alani():
    """Menü çubuğunun altından ekranın en altına kadar (Dock'un arkası da dahil)."""
    e = QGuiApplication.primaryScreen()
    g, a = e.geometry(), e.availableGeometry()
    return QRect(g.x(), a.y(), g.width(), g.y() + g.height() - a.y())


def _coredock():
    if not hasattr(_coredock, "f"):
        _coredock.f = None
        try:
            k = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework"
                            "/ApplicationServices")
            _coredock.f = k.CoreDockGetRect
            _coredock.f.argtypes, _coredock.f.restype = [ctypes.c_void_p], None
        except (OSError, AttributeError):
            pass                               # bu macOS sürümünde yok
    return _coredock.f


def dock_kutusu():
    """Alttaki Dock'un ekrandaki yeri: (QRect, kesin mi) ya da (None, False).

    Yanda ya da gizliyse None. Yeri öğrenilemezse genişliği biraz geniş tahmin
    edilir: ağaç Dock'un arkasında kalmasın yeter.
    """
    e = QGuiApplication.primaryScreen()
    g, a = e.geometry(), e.availableGeometry()
    alt, tepe = g.y() + g.height(), a.y() + a.height()
    if alt - tepe < 16:
        return None, False
    adaylar = []
    f = _coredock()
    if f:
        k = (ctypes.c_double * 4)()
        f(k)
        adaylar.append(tuple(k))
    for w in Quartz.CGWindowListCopyWindowInfo(
            Quartz.kCGWindowListOptionOnScreenOnly, 0) or ():
        if w.get("kCGWindowOwnerName") == "Dock" and w.get("kCGWindowLayer") == 20:
            b = w["kCGWindowBounds"]
            adaylar.append((b["X"], b["Y"], b["Width"], b["Height"]))
    for x, y, en, boy in adaylar:
        if (80 < en < g.width() - 8 and g.x() <= x and x + en <= g.x() + g.width() + 1
                and 20 < boy < g.height() * .3 and 0 <= alt - (y + boy) < 24
                and abs(y - tepe) < 24):
            return QRect(round(x), round(y), round(en), round(boy)), True
    en = min(g.width(), _dock_genisligi() * 1.12 + 40)
    return QRect(round(g.x() + (g.width() - en) / 2), tepe, round(en), alt - tepe), False


def _dock_genisligi():
    """Dock ayarlarından yaklaşık genişlik."""
    try:
        kare = float(tercih("com.apple.dock", "tilesize", 48) or 48)
        sabit = tercih("com.apple.dock", "persistent-apps", ()) or ()
        diger = tercih("com.apple.dock", "persistent-others", ()) or ()
        adlar = {str(s.get("tile-data", {}).get("bundle-identifier", "")) for s in sabit}
        acik = sum(1 for u in NSWorkspace.sharedWorkspace().runningApplications()
                   if u.activationPolicy() == NSApplicationActivationPolicyRegular
                   and str(u.bundleIdentifier()) not in adlar)
        son = 3 if tercih("com.apple.dock", "show-recents", True) else 0
        # +3: Finder, Uygulamalar, Çöp Sepeti
        return (len(sabit) + len(diger) + acik + son + 3) * kare * 1.18 + 60
    except (AttributeError, TypeError, ValueError):
        return 1e5                             # bilinmiyor: bütün eni Dock say


def tercih(uygulama, anahtar, yoksa=None):
    from CoreFoundation import CFPreferencesAppSynchronize, CFPreferencesCopyAppValue
    CFPreferencesAppSynchronize(uygulama)
    d = CFPreferencesCopyAppValue(anahtar, uygulama)
    return yoksa if d is None else d


def dockta_goster(evet):
    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyRegular if evet
        else NSApplicationActivationPolicyAccessory)


_dinleyenler = []                              # [işlev, nesne]: silinmesinler diye


class _Dinleyici(NSObject):
    """Dock simgesine tıklanınca (ya da uygulama yeniden açılınca) haber verir."""

    def tiklandi_yanit_(self, _olay, _yanit):
        _dinleyenler[0]()


def dock_tiklaninca(islev):
    nesne = _Dinleyici.alloc().init()
    _dinleyenler[:] = [islev, nesne]
    # 'aevt' / 'rapp': macOS'un "uygulamayı yeniden aç" iletisi
    NSAppleEventManager.sharedAppleEventManager() \
        .setEventHandler_andSelector_forEventClass_andEventID_(
            nesne, b"tiklandi:yanit:", 0x61657674, 0x72617070)


# ------------------------------------------------------------- Pil, işlemci, RAM
def guc():
    """(pilde mi, düşük güç kipi mi, (boş, toplam) işlemci, kaç sn'dir dokunulmadı)"""
    if not hasattr(guc, "io"):
        guc.io = ctypes.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
        guc.io.IOPSGetTimeRemainingEstimate.restype = ctypes.c_double
        guc.c = ctypes.CDLL("/usr/lib/libSystem.dylib")
        guc.c.mach_host_self.restype = ctypes.c_uint
        guc.c.host_statistics.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.c_void_p,
                                          ctypes.c_void_p]
        guc.ben = guc.c.mach_host_self()
    pilde = guc.io.IOPSGetTimeRemainingEstimate() != -2.0       # -2: prizde
    surec = NSProcessInfo.processInfo()
    tasarruf = bool(getattr(surec, "isLowPowerModeEnabled", lambda: False)())
    sicak = surec.thermalState() >= 2          # Mac ısınmış: bir de biz yormayalım
    tik, n = (ctypes.c_uint32 * 4)(), ctypes.c_uint32(4)        # kullanıcı sistem boş nice
    guc.c.host_statistics(guc.ben, 3, tik, ctypes.byref(n))
    son = Quartz.CGEventSourceSecondsSinceLastEventType(0, Quartz.kCGAnyInputEventType)
    return pilde, tasarruf or sicak, (tik[2], sum(tik)), son


def uyutma(evet):
    """Yeni yıla dakikalar kala macOS zamanlayıcıları yavaşlatmasın."""
    simdiki = getattr(uyutma, "jeton", None)
    if evet and simdiki is None:
        uyutma.jeton = NSProcessInfo.processInfo().beginActivityWithOptions_reason_(
            0x00FFFFFF & ~(1 << 20), "New Year countdown")
    elif not evet and simdiki is not None:
        NSProcessInfo.processInfo().endActivity_(simdiki)
        uyutma.jeton = None


def bellek():
    """Etkinlik Monitörü'nün "Bellek" sütunu: MB."""
    c = ctypes.CDLL("/usr/lib/libSystem.dylib")
    b = (ctypes.c_uint64 * 32)()
    if c.proc_pid_rusage(os.getpid(), 0, b) != 0:
        return 0.0
    return round(b[9] / 2 ** 20, 1)            # ri_phys_footprint


def bellegi_birak():
    c = ctypes.CDLL("/usr/lib/libSystem.dylib")
    c.malloc_zone_pressure_relief.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    c.malloc_zone_pressure_relief(None, 0)


def tek_kopya(klasor):
    """Program zaten açıksa ona "kapan" der ve False döner (aç/kapa)."""
    import fcntl
    tek_kopya.dosya = d = open(klasor / "kilit", "a+")
    try:
        fcntl.flock(d, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        d.seek(0)
        no = d.read().strip()
        if no.isdigit():
            os.kill(int(no), signal.SIGTERM)
        return False
    d.truncate(0)
    d.write(str(os.getpid()))
    d.flush()
    return True


# ------------------------------------------------------------ Masaüstü ikonları
BETIK = """
with timeout of %d seconds
    tell application "Finder"
        set adlar to name of every item of desktop
        set yerler to desktop position of every item of desktop
        set turler to class of every item of desktop
        set sonuc to {}
        repeat with i from 1 to count of adlar
            set {x, y} to item i of yerler
            set end of sonuc to (x as text) & tab & (y as text) & tab & ¬
                ((item i of turler) as text) & tab & (item i of adlar)
        end repeat
    end tell
end timeout
set text item delimiters to linefeed
return sonuc as text
"""
RESIM = {"png", "jpg", "jpeg", "heic", "heif", "gif", "tif", "tiff", "webp", "bmp"}
VIDEO = {"mov", "mp4", "m4v", "avi", "mkv"}
KARE = 64                                      # ikon şeklinin çözünürlüğü


def kutu_sekli(en, boy):
    """Önizleme resmi: karenin ortasına sığdırılmış dikdörtgen."""
    oran = KARE / max(en, boy)
    e, b = max(2, round(en * oran)), max(2, round(boy * oran))
    a = np.zeros((KARE, KARE), np.uint8)
    x, y = (KARE - e) // 2, (KARE - b) // 2
    a[y:y + b, x:x + e] = 255
    return a


def resmin_sekli(resim):
    """NSImage'ın saydamlık haritası."""
    renk = Quartz.CGColorSpaceCreateDeviceRGB()
    c = Quartz.CGBitmapContextCreate(None, KARE, KARE, 8, KARE * 4, renk,
                                     Quartz.kCGImageAlphaPremultipliedLast)
    NSGraphicsContext.saveGraphicsState()
    try:
        NSGraphicsContext.setCurrentContext_(
            NSGraphicsContext.graphicsContextWithCGContext_flipped_(c, False))
        resim.drawInRect_fromRect_operation_fraction_(
            NSMakeRect(0, 0, KARE, KARE), NSZeroRect, NSCompositingOperationSourceOver, 1)
    finally:
        NSGraphicsContext.restoreGraphicsState()
    r = Quartz.CGBitmapContextCreateImage(c)
    ham = bytes(Quartz.CGDataProviderCopyData(Quartz.CGImageGetDataProvider(r)))
    satir = Quartz.CGImageGetBytesPerRow(r)
    return np.frombuffer(ham, np.uint8)[:satir * KARE].reshape(KARE, satir)[
        :, 3:KARE * 4:4].copy()


class Ikonlar(QObject):
    """Finder'a ikonların yerini sorar. İzin yoksa sormayı bırakır.

    Soru ayrı bir süreçte (osascript) sorulur: Finder meşgulken ya da macOS izin
    penceresi açıkken ağaç donmaz, iş bitince de bellekte bir şey kalmaz.
    """
    geldi = Signal()                           # liste yenilendi
    reddedildi = Signal()                      # kullanıcı izin vermedi
    _olculdu = Signal()

    def __init__(self, ust=None):
        super().__init__(ust)
        self.liste, self.surec = None, None    # (ad, orta x, orta y, tür)
        self.genel = {}                        # tür/uzantı -> şekil
        self.olculer = {}                      # resim dosyası -> (en, boy) ya da None
        self.olcen, self.dosya_izni = None, True
        self.izinli = False                    # Finder bir kez olsun yanıt verdi mi
        self.hata = ""
        self._olculdu.connect(self.geldi)

    def gorunum(self):
        """Finder'ın masaüstü ayarları: (ikon boyu, önizleme var mı) ya da None."""
        def dogru(d):
            return str(d).lower() in ("1", "true", "yes")
        if not dogru(tercih("com.apple.finder", "CreateDesktop", True)) or dogru(
                tercih("com.apple.WindowManager", "StandardHideDesktopIcons", False)):
            return None                        # ikonlar gizli
        d = tercih("com.apple.finder", "DesktopViewSettings", {}) or {}
        if str(d.get("GroupBy", "None")) != "None":
            return None                        # yığınlar açık: yerleri bildirilmiyor
        i = d.get("IconViewSettings", {}) or {}
        return float(i.get("iconSize", 64)), dogru(i.get("showIconPreview", True))

    def sor(self, *_):
        """Finder'a sorar; yanıt gelince geldi/reddedildi sinyali çıkar."""
        if self.surec:
            return
        if self.gorunum() is None:
            self.liste = []
            self.geldi.emit()
            return
        self.surec = s = QProcess(self)
        s.finished.connect(self.bitti)
        s.errorOccurred.connect(lambda *_: self.bitti(-1))
        # İlk soruda kullanıcı izin penceresini okuyup yanıtlayacak: uzun bekle
        s.start("/usr/bin/osascript", ["-e", BETIK % (5 if self.izinli else 300)])

    def bitti(self, kod=0, *_):
        s, self.surec = self.surec, None
        if s is None:
            return
        cikti = bytes(s.readAllStandardOutput()).decode("utf-8", "replace")
        self.hata = bytes(s.readAllStandardError()).decode("utf-8", "replace").strip()
        s.deleteLater()
        if kod == 0:
            self.izinli = True
            self.liste = self.coz(cikti)
            self.resimleri_olc()
            self.geldi.emit()
        elif "-1743" in self.hata:             # errAEEventNotPermitted
            self.izinli, self.liste = False, []
            self.reddedildi.emit()
        elif self.hata:
            print("Finder yanıt vermedi:", self.hata[:200])

    @staticmethod
    def coz(cikti):
        sonuc = []
        for satir in cikti.rstrip("\n").split("\n"):
            p = satir.split("\t", 3)
            if len(p) < 4:
                continue
            try:
                x, y = float(p[0].replace(",", ".")), float(p[1].replace(",", "."))
            except ValueError:
                continue
            if x > 0 and y > 0:                # -1: yeri belli değil
                sonuc.append((p[3], x, y, p[2].lower()))
        return sonuc

    def kutular(self, sol, ust):
        """(ad, sol, üst, kenar): ikon resimlerinin pencereye göre kareleri."""
        g = self.gorunum()
        if self.liste is None or g is None:
            return self.liste and []
        boy, onizleme = g
        return [(ad, x - boy / 2 - sol, y - boy / 2 - ust, boy)
                for ad, x, y, _tur in self.liste
                if not (onizleme and self.uzanti(ad) in RESIM | {"pdf"}
                        and self.olculer.get(ad, 0) is None)]

    @staticmethod
    def uzanti(ad):
        return ad.rpartition(".")[2].lower() if "." in ad else ""

    def sekiller(self):
        """ad -> ikonun saydamlık haritası."""
        g = self.gorunum()
        onizleme = g is None or g[1]
        return {ad: self.sekil(ad, tur, onizleme) for ad, _x, _y, tur in self.liste or ()}

    def sekil(self, ad, tur, onizleme):
        uz = self.uzanti(ad)
        if onizleme and "folder" not in tur:
            if self.olculer.get(ad):
                return kutu_sekli(*self.olculer[ad])
            if uz in VIDEO:
                return kutu_sekli(16, 9)
        anahtar = ("klasor" if "folder" in tur or "cfol" in tur else
                   "disk" if "disk" in tur else
                   "uygulama" if "application" in tur or "alias" in tur or uz == "app"
                   else uz or "txt")
        if anahtar not in self.genel:
            d = NSWorkspace.sharedWorkspace()
            if anahtar == "klasor":
                resim = NSImage.imageNamed_("NSFolder")
            elif anahtar == "disk":
                resim = d.iconForFile_("/")
            else:
                resim = d.iconForFileType_("app" if anahtar == "uygulama" else anahtar)
            a = resmin_sekli(resim) if resim is not None else None
            self.genel[anahtar] = a if a is not None and (a > 90).any() else None
        return self.genel[anahtar]

    # --- resimlerin en-boy oranı: önizlemeleri kare değil
    def resimleri_olc(self):
        g = self.gorunum()
        if not g or not g[1] or self.olcen:
            return
        yeni = [ad for ad, _x, _y, tur in self.liste
                if self.uzanti(ad) in RESIM | {"pdf"} and ad not in self.olculer]
        if not yeni:
            return
        for ad in yeni:                        # öğrenene kadar üstüne kar koyma
            self.olculer[ad] = None
        if self.dosya_izni:
            # macOS bu sırada "Masaüstü klasörüne erişim" sorabilir ve yanıt
            # gelene dek bekletir: arka planda yap
            self.olcen = threading.Thread(target=self.olc, args=(yeni,), daemon=True)
            self.olcen.start()

    def olc(self, adlar):
        masa, bulunan = os.path.expanduser("~/Desktop"), {}
        for ad in adlar:
            yol = os.path.join(masa, ad.replace("/", ":"))
            try:
                if os.stat(yol).st_flags & 0x40000000:
                    bulunan[ad] = (3, 4)       # yalnızca iCloud'da: indirme
                    continue
                os.close(os.open(yol, os.O_RDONLY))
            except PermissionError:
                self.dosya_izni = False        # izin vermedi: bir daha sorma
                break
            except OSError:
                continue
            try:
                bulunan[ad] = self.boyut(yol)
            except Exception as hata:          # bozuk dosya
                print("Resim ölçülemedi:", type(hata).__name__)
        self.olculer.update(bulunan)
        self.olcen = None
        if bulunan:
            self._olculdu.emit()

    @staticmethod
    def boyut(yol):
        """Dosyanın yalnızca başlığından (en, boy)."""
        with objc.autorelease_pool():
            url = NSURL.fileURLWithPath_(yol)
            if yol.lower().endswith(".pdf"):
                b = Quartz.CGPDFDocumentCreateWithURL(url)
                s = Quartz.CGPDFDocumentGetPage(b, 1) if b else None
                if s is None:
                    return None
                k = Quartz.CGPDFPageGetBoxRect(s, Quartz.kCGPDFCropBox).size
                return k.width, k.height
            r = Quartz.CGImageSourceCreateWithURL(url, None)
            o = Quartz.CGImageSourceCopyPropertiesAtIndex(r, 0, None) if r else None
            if not o:
                return None
            en, boy = int(o["PixelWidth"]), int(o["PixelHeight"])
            return (boy, en) if int(o.get("Orientation", 1)) >= 5 else (en, boy)


def izin_ayarlarini_ac():
    subprocess.Popen(["/usr/bin/open", "x-apple.systempreferences:"
                      "com.apple.preference.security?Privacy_Automation"])
