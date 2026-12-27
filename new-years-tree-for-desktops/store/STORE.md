# Microsoft Store başvurusu

1. https://storedeveloper.microsoft.com adresinden **Individual** hesap aç. Kişisel Microsoft hesabı, kimlik ve selfie ister.
2. Partner Center > Apps and games > New product > **MSIX or PWA app**. Adı ayır: `New Year's Tree for Desktops`.
3. **Product identity** sayfasındaki üç değeri kopyala (Name, Publisher, PublisherDisplayName).
4. GitHub'da Actions > **Microsoft Store package** > Run workflow. Değerleri yapıştır, bitince `NewYearsTree-msix` dosyasını indir, zip'ten çıkar.
5. Partner Center'da başvuruyu doldur, `.msix` dosyasını **Packages** kısmına yükle.

## Alanlar

- **Price:** Free
- **Category:** Personalization
- **Privacy policy URL:** https://semasertt.github.io/new-years-tree-for-desktops/privacy.html
- **Website:** https://semasertt.github.io/new-years-tree-for-desktops/
- **Support:** https://github.com/semasertt/new-years-tree-for-desktops/issues
- **Personal data:** toplamıyor
- **Screenshots:** `docs/` klasöründeki `screenshot.jpg` ve `midnight-full.jpg` (PNG isterse kaydedip çevir)

**runFullTrust neden gerekli?** (İngilizce sorulur, bunu yapıştır)

> This is a classic desktop (Win32) app built with Python and Qt. It needs full trust to draw a click-through window behind other windows and to read desktop icon positions through the Windows shell interface IFolderView2, so that snow can settle on them. It does not use the network and does not need admin rights.

## Notes for certification

> The app has no main window. After launch, a tree appears at the bottom right of the desktop, behind open windows, so please minimize them. Hover over the tree for its buttons. To preview the New Year fireworks, right-click the tray icon and choose "Preview the fireworks". Launching the app a second time closes it.

## Description (English)

A spinning 3D tree for your desktop, with snow that piles up on your icons.

Decorate it yourself: recolor one ornament or all of them at once, resize the tree, and drag it where you like. Bring out the sun to melt the snow. The tree counts down to the New Year, and if your PC is on at midnight, fireworks fill the screen.

The app works offline, collects nothing, and pauses when windows cover the desktop, when your PC is busy and in battery saver.

## Açıklama (Türkçe)

Masaüstün için dönen 3D yılbaşı ağacı. Kar, ikonlarının üstünde birikiyor.

Ağacını kendin süsle: ister tek süsü, ister hepsini birden boya. Boyutunu ayarla, istediğin yere sürükle. Güneşi çıkarıp karı erit. Ağaç yeni yıla geri sayar, gece yarısı bilgisayarın açıksa ekranda havai fişekler patlar.

İnternetsiz çalışır, veri toplamaz. Masaüstü kapalıyken, bilgisayar yoğunken ve pil tasarrufunda kendini durdurur.
