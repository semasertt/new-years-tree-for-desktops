# New Year's Tree for Desktops

[English](README.md) | **Türkçe**

[![Release](https://img.shields.io/github/v/release/semasertt/new-years-tree-for-desktops)](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/semasertt/new-years-tree-for-desktops/total)](https://github.com/semasertt/new-years-tree-for-desktops/releases)
[![Build](https://github.com/semasertt/new-years-tree-for-desktops/actions/workflows/build.yml/badge.svg)](https://github.com/semasertt/new-years-tree-for-desktops/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Windows masaüstünüz için kendi etrafında dönen 3D bir yılbaşı ağacı. Kar, ikonlarınızın hatlarına yerleşir, yılbaşı gecesi ekranınızda havai fişekler patlar.

![Ağaç ve karla kaplı ikonlarla Windows masaüstü](docs/screenshot.jpg)

**[Microsoft Store'dan indirin](https://apps.microsoft.com/detail/9NDZ8JZNCLW1)** | **[Kurulum dosyası](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest/download/NewYearsTree-Setup.exe)** | **[Web sitesi](https://semasertt.github.io/new-years-tree-for-desktops/)**

## Özellikler

- **3D ağaç:** Işıklar, toplar, kurdeleler, zencefilli kurabiyeler ve hediyelerle süslüdür.
- **İkonlara uyum sağlayan kar:** Her ikonun hattını izleyerek birikir, fazlası kenarlardan dökülür.
- **Geri sayım ve havai fişek:** Ağaç yeni yıla geri sayar ve gece yarısını on saniyelik bir gösteriyle kutlar.
- **Kişiselleştirme:** Süsleri tek tek ya da topluca renklendirebilir, ağacın boyutunu ve ana ekrandaki yerini değiştirebilirsiniz.
- **Ağaç modelleri ve renk temaları:** Işıktan ağaç dahil beş model ve beş hazır renk teması arasından seçebilirsiniz.
- **Açılan hediyeler:** Bir kutuya tıkladığınızda küçük bir sürpriz ve yeni yıl dileği çıkar.
- **Dilediğiniz kadar kar:** Yoğun, normal, az ya da karsız seçeneklerinden birini belirleyin. Boş çöp kutusunun içi de karla dolar.
- **Kar ya da güneş:** Tek tıkla kar erir, bir tıkla yeniden yağar.
- **Bilgisayarınızı yormaz:** Masaüstü pencerelerle tamamen kaplıyken, işlemci yoğunken, bilgisayar üç dakika kullanılmadığında ve pil tasarrufu açıkken animasyon duraklar. Durakladığında kullandığı belleğin çoğunu Windows'a geri verir.

## Kurulum

64 bit Windows 10 (1809 veya üzeri) ya da Windows 11 gerekir.

1. [Microsoft Store](https://apps.microsoft.com/detail/9NDZ8JZNCLW1)'dan kurun ya da [`NewYearsTree-Setup.exe`](https://github.com/semasertt/new-years-tree-for-desktops/releases/latest/download/NewYearsTree-Setup.exe) dosyasını indirip çalıştırın. Yönetici izni gerekmez.
2. Ağacı Başlat menüsünden ya da kurulum dosyasının oluşturduğu masaüstü kısayolundan açın. Aynı yolla yeniden açtığınızda ağaç kapanır.

Kurulum gerektirmeyen zip dosyasını [sürümler sayfasında](https://github.com/semasertt/new-years-tree-for-desktops/releases) bulabilirsiniz. Uygulamayı kaldırmak için **Ayarlar > Uygulamalar** bölümünü kullanın.

> Kurulum dosyası henüz dijital olarak imzalı değildir. Bu nedenle Windows, "Windows bilgisayarınızı korudu" uyarısını gösterebilir. İndirdiğiniz dosyayı, her sürümle birlikte yayımlanan SHA-256 değeriyle doğrulayabilirsiniz.

## Kullanım

Denetimleri görmek için farenizi ağacın üzerine getirin.

| İşlem | Nasıl yapılır |
| --- | --- |
| Boyutlandırma | Ağacın üzerinde fare tekerleğini çevirin |
| Taşıma | Ağacı sürükleyin |
| Elle çevirme | İki parmakla yana kaydırın ya da farenin sağ tuşuyla sürükleyin |
| Süsleme | Kalemi ve bir rengi seçin, ardından bir süse tıklayın. Bitirmek için ağacın dışına tıklayın |
| Topluca renklendirme | Kalemi seçin, sağdan süs türünü, soldan rengi belirleyin |
| Kar ve güneş arasında geçiş | Güneş ya da kar tanesi simgesini seçin |
| Hediye açma | Ağacın altındaki bir kutuya tıklayın |
| Model, renk teması ya da kar miktarı değiştirme | Ağaca sağ tıklayın |
| Kapatma | Çarpı simgesini seçin ya da görev çubuğundaki ağaca tıklayıp **Ağacı kapat** deyin |

Uygulamayı ilk açtığınızda kısa bir rehber görünür. Rehberi yeniden açmak ya da havai fişekleri önizlemek için ağaca veya bildirim alanındaki simgeye sağ tıklayın.

## Güvenlik ve gizlilik

- Çevrimdışı çalışır ve veri toplamaz. Ayrıntılar için [gizlilik politikasına](https://semasertt.github.io/new-years-tree-for-desktops/privacy.html) bakabilirsiniz.
- Yönetici izni istemez ve Windows ile birlikte başlamaz.
- İkon konumlarını Windows'un belgelenmiş `IFolderView2` arayüzüyle okur, başka programların belleğine erişmez.
- Her sürüm, bu depodaki koddan GitHub Actions ile derlenir.

## Kaynak koddan çalıştırma

```
pip install -r requirements.txt
python new_years_tree.py
```

| Seçenek | Amacı |
| --- | --- |
| `--party` | Havai fişekleri önizlemek için gece yarısına 15 saniye kala başlatır |
| `--demo` | Örnek ikonlarla normal bir pencere açar, macOS ve Linux'ta da çalışır |

Boyut, hız, renk ve kar ayarları `new_years_tree.py` dosyasının başındadır.

## Bilinen sınırlamalar

- Ağaç ve kar yalnızca ana ekranda görünür.

## Katkıda bulunma

Hata bildirimlerinizi ve önerilerinizi [Issues](https://github.com/semasertt/new-years-tree-for-desktops/issues) sayfasında paylaşabilirsiniz. Lütfen Windows sürümünüzü, ekran ölçeğinizi ve bir ekran görüntüsünü ekleyin.

## Lisans

[MIT lisansıyla](LICENSE) sunulur. Birlikte dağıtılan kitaplıklar için [THIRD_PARTY.md](THIRD_PARTY.md) dosyasına bakabilirsiniz.
