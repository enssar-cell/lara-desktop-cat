# Lara — a desktop cat 🐾

A pixel-art cat that lives on your Windows desktop. Her name is **Lara**, and she's based on a
real cat. She walks around your screen, jumps onto windows and climbs their edges, naps,
asks for food and chases a toy mouse. Give it a photo of your own cat and it makes a new cat
in your cat's colours.

![Lara walks, jumps onto a window and gets petted](docs/images/demo.gif)

The app speaks **English** and **Turkish**. It picks your system language the first time it
starts; switch any time with the **Language** button in the panel.

*Türkçe açıklama aşağıda.*

## Download and run

1. Download the latest `Lara-….zip` from the [Releases](../../releases) page.
2. Unzip it and double-click `Lara.exe`. No Python needed.
3. If Windows shows an "unrecognised app" warning: **More info → Run anyway**
   (the exe isn't signed).

The cat appears on your screen and her icon shows up in the tray next to the clock.
Click the tray icon to open the control panel.

## What she does

- **Gets around:** walks, runs, jumps onto windows, climbs their edges, grooms her paw while
  sitting and stretches when she wakes up.
- **Plays with your cursor:** comes over when the cursor is near, and sometimes crouches and
  pounces on it. Grab her with the mouse to carry her.
- **Petting:** move the mouse over her without clicking; she sits down, purrs and hearts
  float up from her head.
- **Food and toys:** put down a food bowl or throw a toy mouse from the panel.
- **Gets hungry:** 3 hours after her last meal she comes to the middle of the screen and says
  "I'm hungry!".
- **Daily rhythm:** sleeps more at night. Leave the computer alone for 3 minutes and she
  naps too.
- **Break reminder:** after a long stretch of work she meows "Break time!".
- **Today:** the panel counts today's meals, mice caught, pets and sleep.

![Lara being petted](docs/images/petting.png)

![Control panel](docs/images/panel.png)

### Your own cat

In the panel: **Change character → + New cat**. Pick a photo of your cat; the colours are
suggested for you (click the photo to fine-tune them), then give it a name. Use the
"Striped" and "White chest/paws" options to set the pattern.

- **Share:** **Export** your cat as a single `.kedi` file; a friend adds it with **Import**.
- **Friend cat:** pick a second cat and the two walk around together.
- **Accessories:** a bow, a crown, a flower or a party hat.

![Characters](docs/images/characters.png)
![New cat from a photo](docs/images/editor.png)
![Patterns](docs/images/patterns.png)
![Accessories](docs/images/accessories.png)

### Privacy

Nothing is sent to the internet. Settings, cats and stats stay on your computer in
`%APPDATA%\desktop-cat\`, together with a small copy of your cat's photo.

## Running from source

Needs Windows and Python 3.11+.

```powershell
git clone https://github.com/enssar-cell/lara-desktop-cat.git
cd lara-desktop-cat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw run.py
```

Tests (they also run on GitHub Actions for every push):

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\pytest tests -q
```

To build your own `Lara.exe` zip (PyInstaller, listed in `requirements-dev.txt`):

```powershell
powershell -ExecutionPolicy Bypass -File tools\build.ps1
```

This creates `dist\Lara\Lara.exe` and `dist\Lara-YYYYMMDD.zip` for sharing.

## What's in the repo

| Path | Contents |
|---|---|
| `run.py` | Starts the app |
| `src/desktop_cat/cat.py` | The cat's behaviour (a state machine; no Qt, easy to test) |
| `src/desktop_cat/physics.py` | Window edges, floor, jump and climb targets |
| `src/desktop_cat/widget.py` | The transparent cat window on screen, Zzz, hearts, items |
| `src/desktop_cat/sprites.py` | Loads, slices, scales and mirrors the drawings |
| `src/desktop_cat/recolor.py`, `photo.py` | Colour suggestions from a photo and recolouring the cat |
| `src/desktop_cat/characters.py`, `roster.py`, `share.py` | Characters, saving, `.kedi` sharing |
| `src/desktop_cat/panel.py`, `character_window.py`, `cat_editor.py`, `ui_kit.py` | Pixel-art control panel and windows |
| `src/desktop_cat/i18n.py` | English translations of the interface (the code's source text is Turkish) |
| `src/desktop_cat/stats.py`, `routine.py`, `friend.py`, `accessories.py`, `hearts.py` | Stats, hunger/night, friend cat, accessories, hearts |
| `src/desktop_cat/winapi.py`, `activity.py` | Windows window list, keyboard/idle tracking |
| `src/desktop_cat/config.py` | Speeds, timings, chances: tune her behaviour here |
| `assets/sprites`, `assets/ui` | Cat and interface drawings |
| `assets/sounds` | Put sound files here (`meow*.wav`, `purr*.wav`); the repo ships no sounds |
| `tools/` | Exe build, demo GIF and sprite sheet import tools |
| `requirements.txt` / `requirements-dev.txt` | Runtime dependency (PySide6) / test, exe and GIF tools |
| `.github/workflows/test.yml` | Automatic tests on Windows |
| `docs/antigravity-prompt-full.md` | The image-AI prompts used to make the drawings |
| `tests/` | pytest tests |

**Sound:** the repo has no sound files, so she meows silently. Drop your own `.wav` files into
`assets/sounds/` as `meow_1.wav`, `meow_2.wav`… (and `purr_1.wav` for purring) and they play.

**Adding a language:** add a dictionary like `EN` in `src/desktop_cat/i18n.py` and list it in
`LANGUAGES`. A test checks that every interface text has a translation.

## How it was made

The code was written together with [Claude Code](https://claude.com/claude-code). The drawings
were generated in Google Antigravity and cleaned up with the tools in `tools/`; the prompts
are in `docs/antigravity-prompt-full.md`.

## License

[MIT](LICENSE). Use it, change it, make your own cat. 🐈

---

## Türkçe

**Lara**, Windows masaüstünde yaşayan pixel art bir kedi. Ekranında dolaşır, pencerelere
zıplar, uyur, mama ister, oyuncak fare kovalar, fareyle sevince mırlar. Kendi kedinin
fotoğrafından yeni bir kedi yaratabilir, kedini `.kedi` dosyası olarak paylaşabilirsin.

- **İndir:** [Releases](../../releases) sayfasından son zip'i indir, aç, `Lara.exe`'yi çalıştır.
- **Dil:** uygulama ilk açılışta sistem dilini seçer; paneldeki **Dil** düğmesiyle
  Türkçe/İngilizce arasında geçiş yapabilirsin.
- **Gizlilik:** internete hiçbir şey gönderilmez; veriler `%APPDATA%\desktop-cat\` içinde durur.
