# Lara — masaüstü kedisi 🐾

Windows masaüstünde yaşayan pixel art bir kedi. Adı **Lara**; gerçek bir kediden esinlendi.
Ekranında dolaşır, pencerelerin üstüne zıplar, kenarlarına tırmanır, uyur, mama ister,
oyuncak fare kovalar. Kendi kedinin fotoğrafını verirsen onun renklerinde yeni bir kedi
yaratabilirsin.

![Lara yürüyor, pencereye zıplıyor, sevilince kalpler çıkıyor](docs/images/demo.gif)

*English summary below.*

## İndir ve çalıştır

1. [Releases](../../releases) sayfasından son `Lara-….zip` dosyasını indir.
2. Bir klasöre aç, `Lara.exe`'ye çift tıkla. Python kurmana gerek yok.
3. Windows "tanınmayan uygulama" uyarısı gösterirse: **Ek bilgi → Yine de çalıştır**
   (exe imzalı değil).

Kedi ekranda belirir, saatin yanındaki tepside de simgesi çıkar. Tepsi simgesine
tıklayınca kontrol paneli açılır.

## Neler yapar

![Sevilen Lara](docs/images/petting.png)

- **Gezer:** yürür, koşar, pencerelerin üstüne zıplar, kenarlarına tırmanır, otururken
  patisini yalar, uyanınca gerinir.
- **İmleçle oynar:** imleç yakındaysa yanına gelir; bazen pusuya yatıp üstüne atılır.
  Fareyle tutup taşıyabilirsin.
- **Sevme:** fareyi tıklamadan kedinin üstünde gezdirince oturur, mırlar ve başından
  kalpler yükselir.
- **Mama ve oyuncak:** panelden mama kabı koy ya da oyuncak fare at.
- **Acıkır:** son mamadan 3 saat sonra ekranın ortasına gelip "Karnım acıktı!" der.
- **Gün düzeni:** gece daha çok uyur. 3 dakika bilgisayara dokunmazsan o da uyur.
- **Mola hatırlatıcısı:** uzun süre aralıksız çalışınca "Mola zamanı!" diye miyavlar.
- **Bugün:** panelde günün mama, yakalanan fare, sevilme ve uyku sayıları.

![Kontrol paneli](docs/images/panel.png)

### Kendi kedin

Panelde **Karakter değiştir → + Yeni kedi**: kedinin fotoğrafını seç, renkler kendiliğinden
önerilir (istersen fotoğrafa tıklayıp düzelt), bir isim ver. "Çizgili" ve
"Beyaz göğüs/pati" seçenekleriyle deseni ayarla.

- **Paylaş:** kedini **Dışa aktar** ile tek bir `.kedi` dosyası yap; arkadaşın **İçe al**
  ile kendi Lara'sına ekler.
- **Arkadaş kedi:** ikinci bir kedi seç, ikisi birlikte dolaşsın.
- **Aksesuar:** kurdele, taç, çiçek ya da parti şapkası.

![Karakterler](docs/images/characters.png)
![Desenler](docs/images/patterns.png)
![Aksesuarlar](docs/images/accessories.png)

### Gizlilik

İnternete hiçbir şey göndermez. Ayarlar, kediler ve istatistikler yalnızca senin
bilgisayarında, `%APPDATA%\desktop-cat\` içinde durur. Fotoğrafın küçültülmüş bir kopyası
da orada saklanır.

## Kaynak koddan çalıştırma

Python 3.11+ ve Windows gerekir.

```powershell
git clone https://github.com/enssar-cell/lara-desktop-cat.git
cd lara-desktop-cat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw run.py
```

Testler (her push'ta GitHub Actions'ta da çalışır):

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\pytest tests -q
```

Kendi `Lara.exe` zip'ini derlemek için (PyInstaller, `requirements-dev.txt` içinde):

```powershell
powershell -ExecutionPolicy Bypass -File tools\build.ps1
```

`dist\Lara\Lara.exe` ve paylaşmak için `dist\Lara-YYYYMMDD.zip` oluşur.

## Repoda neler var

| Yol | İçerik |
|---|---|
| `run.py` | Uygulamayı başlatır |
| `src/desktop_cat/cat.py` | Kedinin davranışı (durum makinesi; Qt'siz, test edilebilir) |
| `src/desktop_cat/physics.py` | Pencere kenarları, zemin, zıplama ve tırmanma hedefleri |
| `src/desktop_cat/widget.py` | Ekrandaki şeffaf kedi penceresi, Zzz, kalpler, eşyalar |
| `src/desktop_cat/sprites.py` | Çizimleri yükler, böler, büyütür, aynalar |
| `src/desktop_cat/recolor.py`, `photo.py` | Fotoğraftan renk önerisi ve kediyi yeniden boyama |
| `src/desktop_cat/characters.py`, `roster.py`, `share.py` | Karakterler, kaydetme, `.kedi` paylaşımı |
| `src/desktop_cat/panel.py`, `character_window.py`, `cat_editor.py`, `ui_kit.py` | Pixel art kontrol paneli ve pencereler |
| `src/desktop_cat/stats.py`, `routine.py`, `friend.py`, `accessories.py`, `hearts.py` | İstatistik, açlık/gece, arkadaş kedi, aksesuar, kalpler |
| `src/desktop_cat/winapi.py`, `activity.py` | Windows pencere listesi, klavye/boşta kalma takibi |
| `src/desktop_cat/config.py` | Hızlar, süreler, olasılıklar: davranışı buradan ayarla |
| `assets/sprites`, `assets/ui` | Kedi ve arayüz çizimleri |
| `assets/sounds` | Ses dosyaları buraya (`meow*.wav`, `purr*.wav`); repoda ses yok |
| `tools/` | Exe derleme, demo GIF üretme ve sprite sheet içe aktarma araçları |
| `requirements.txt` / `requirements-dev.txt` | Çalışma bağımlılığı (PySide6) / test, exe ve GIF araçları |
| `.github/workflows/test.yml` | Windows'ta otomatik test |
| `docs/antigravity-prompt-full.md` | Çizimleri üreten görsel yapay zekâ istemleri |
| `tests/` | pytest testleri |

**Ses:** repoda ses dosyası yok, kedi sessiz miyavlar. Kendi `.wav` dosyalarını
`assets/sounds/` içine `meow_1.wav`, `meow_2.wav`… (mırlama için `purr_1.wav`) adlarıyla
koyarsan çalar.

## Nasıl yapıldı

Kod [Claude Code](https://claude.com/claude-code) ile birlikte yazıldı. Çizimler Google
Antigravity'de üretilip `tools/` içindeki araçlarla temizlendi; kullanılan istemler
`docs/antigravity-prompt-full.md` içinde.

## Lisans

[MIT](LICENSE). Kullan, değiştir, kendi kedini yap. 🐈

---

## English

**Lara** is a pixel-art desktop cat for Windows. She walks around your screen, jumps onto and
climbs windows, naps, asks for food, chases a toy mouse, purrs when you stroke her with the
mouse and reminds you to take breaks. You can create your own cat from a photo (colours are
picked from the photo), share cats as `.kedi` files, add a second "friend" cat and give them
accessories. The UI is in Turkish.

- **Download:** grab the latest `Lara-….zip` from [Releases](../../releases), unzip, run
  `Lara.exe` (unsigned: choose *More info → Run anyway*).
- **From source:** Python 3.11+, `pip install -r requirements.txt`, `pythonw run.py`.
- **Privacy:** nothing is sent anywhere; data lives in `%APPDATA%\desktop-cat\`.
- **License:** MIT.
