# New Year's Tree for Desktops

A spinning 3D tree for your Windows desktop, with snow that piles up on your icons.

![The tree on a desktop, with snow on the icons](docs/screenshot.jpg)

**[Download for Windows](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest/download/NewYearsTree-Setup.exe)** · [Website](https://semasertt.github.io/new-years-tree-for-desktops/) · [Türkçe](#türkçe)

## What it does

- Counts down to the New Year and sets off fireworks at midnight, if your PC is on. It uses your computer's own clock, so it works offline.
- Snow settles on the real outline of each icon and slides off when there is too much.
- Hover over the tree for its buttons: **pencil** to decorate, **sun/snow** to switch the weather, **cross** to close.
- With the pencil on, click an ornament to paint it, or pick a type on the right to recolor all of them. Drag empty space to turn the tree.
- Scroll over the tree to resize it. With the pencil off, drag it anywhere on the main screen.
- It pauses when windows cover the desktop, when the CPU is busy, after 3 idle minutes and in battery saver.

## Install

1. Download and open `NewYearsTree-Setup.exe`. It installs for your user only, without admin rights.
2. Double-click the desktop shortcut to open the tree, and again to close it.

Remove it from **Settings > Apps**. Prefer no installer? Each [release](https://github.com/semasertt/new-years-tree-for-desktops/releases) also has a portable zip.

**Windows may show "Windows protected your PC"** because the app has no paid code-signing certificate. Some antivirus programs are also wary of new, rarely downloaded apps.

What the app does and does not do:

- It works offline, never connects to the internet and collects nothing. The two-line [privacy policy](https://semasertt.github.io/new-years-tree-for-desktops/privacy.html) says the same.
- It needs no admin rights and does not start with Windows.
- It finds your icons through the documented Windows shell interface (`IFolderView2`) and does not touch the memory of other programs.
- It writes only its own settings, in `%APPDATA%\NewYearsTree`.
- GitHub Actions builds every release from this code, and each release lists SHA-256 checksums.

## Run from source

```
pip install -r requirements.txt
python new_years_tree.py
```

`--party` pretends it is 15 seconds to midnight, to try the fireworks. `--demo` opens a normal window with fake icons, and also works on macOS and Linux. Size, speed, colors and snow are settings at the top of `new_years_tree.py`.

## Known limits

- Snow and the tree stay on the main screen.
- Win+D may hide them until you minimize windows normally.

Found a bug? Open an issue with your Windows version, display scale and a screenshot.

---

## Türkçe

Windows masaüstün için dönen 3D yılbaşı ağacı. Kar, ikonlarının üstünde birikiyor.

1. **[NewYearsTree-Setup.exe](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest/download/NewYearsTree-Setup.exe)**'yi indir ve aç. Yönetici izni istemez.
2. Masaüstündeki kısayola çift tıkla, açılır. Bir daha çift tıkla, kapanır.

Ağacın üstüne gelince düğmeler çıkar: **kalem** süsleri boyar, **güneş/kar** havayı değiştirir, **çarpı** kapatır. Yeni yıla geri sayar, gece yarısı bilgisayarın açıksa havai fişek patlatır. Tekerlekle ağacı büyütüp küçültebilir, kalem kapalıyken sürükleyip taşıyabilirsin.

Programın ücretli imza sertifikası olmadığı için Windows uyarı gösterebilir. İnternete bağlanmaz, bilgi toplamaz, başka programların belleğine dokunmaz.

## License

[MIT](LICENSE). Bundled libraries: [THIRD_PARTY.md](THIRD_PARTY.md).
