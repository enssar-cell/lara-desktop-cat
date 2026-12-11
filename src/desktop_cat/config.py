"""Tüm ayarlar tek yerde. Sayıları değiştirerek kedinin davranışını ayarlayabilirsin."""

SPRITE_SIZE = 112         # kaynak çizim karesi (px)
CAT_AREA = 2160           # ayakta duran kedinin karedeki piksel alanı; içe aktarıcı
                          # görseldeki SCALE karesini bu alana göre küçültür


def settings_path() -> str:
    """Kontrol panelinin ayar dosyası (testlerde DESKTOP_CAT_SETTINGS ile değişir)."""
    import os
    return os.environ.get("DESKTOP_CAT_SETTINGS") or os.path.join(
        os.environ.get("APPDATA", os.path.expanduser("~")), "desktop-cat", "settings.json")


SIZE_MIN, SIZE_MAX = 50, 200   # paneldeki boy kaydırıcısının aralığı (%)


def _user_scale() -> float:
    """Panelde seçilen kedi boyu (%), başlangıç için."""
    import json
    try:
        with open(settings_path(), encoding="utf-8") as f:
            size = json.load(f).get("size", 100)
    except (OSError, ValueError, AttributeError):
        return 1.0
    if not isinstance(size, int):
        return 1.0
    return min(max(size, SIZE_MIN), SIZE_MAX) / 100


SCALE = _user_scale()     # ekranda büyütme (panelden canlı değişir: set_scale)
CAT_SIZE = round(SPRITE_SIZE * SCALE)


def set_scale(scale: float) -> None:
    """Kedinin boyunu değiştirir; çizimler SpriteSet.set_size ile yeniden ölçeklenmeli."""
    global SCALE, CAT_SIZE
    SCALE = scale
    CAT_SIZE = round(SPRITE_SIZE * scale)

FPS = 30
WINDOW_POLL_MS = 200
ANIM_FPS = 8
IDLE_ANIM_FPS = 3           # otururken kuyruk sallama hızı
GROOM_ANIM_FPS = 4          # patisini yalama hızı
EAT_ANIM_FPS = 2.5          # mama yerken çiğneme hızı
WALK_ANIM_FPS = 12          # yürüme karesi hızı (bacaklar yürüme hızına uysun)
HOLD_WIGGLE_EVERY = 3.0     # tutulurken kaç saniyede bir kısa debelenme (kalan zaman ilk kare)
HOLD_WIGGLE_FRAME = 0.18    # debelenmede her karenin süresi (s)
ZZZ_FPS = 2                 # uyku Zzz efektinin hızı

GRAVITY = 2500.0          # px/s²
WALK_SPEED = 60.0         # px/s
FOLLOW_SPEED = 90.0       # px/s
FOLLOW_RADIUS = 200
FOLLOW_STOP = 20
P_FOLLOW = 0.5              # imleç yaklaşınca ilgilenme ihtimali
FOLLOW_MAX_TIME = 6.0       # en fazla bu kadar sn ilgilenir, sonra sıkılır
FOLLOW_COOLDOWN = 15.0      # sıkılınca bu kadar sn imleci görmezden gelir

JUMP_REACH_X = 250
JUMP_REACH_Y = 250
JUMP_DURATION = 0.6
JUMP_ARC = 40

SLEEP_MIN = 30.0
SLEEP_MAX = 120.0
MEOW_DURATION = 1.0
MEOW_VOLUME = 0.3          # 0..1, miyav ses seviyesi
IDLE_MIN = 2.0
IDLE_MAX = 6.0
WALK_MIN = 2.0
WALK_MAX = 6.0

P_JUMP = 0.25
P_SLEEP_FLOOR = 0.10
P_SLEEP_WINDOW = 0.35
P_CLIMB = 0.50
P_GROOM = 0.20              # otururken patisini yalama ihtimali
GROOM_MIN = 3.0
GROOM_MAX = 7.0
STRETCH_FRAMES = (0.35, 0.45, 1.0, 0.45, 0.55, 0.4)  # gerinme karelerinin süreleri (3.: esneme)
STRETCH_TIME = sum(STRETCH_FRAMES)  # uyanınca gerinme süresi (s), bir kez oynar
P_POUNCE = 0.5              # imlecin yanına varınca pusuya yatıp atılma ihtimali
CROUCH_TIME = 1.2           # pusuda popo sallama süresi (s)
POUNCE_DURATION = 0.35      # atılma süresi (s)
POUNCE_ARC = 25             # atılma yüksekliği (px)

# Mama ve oyuncak
ITEM_SIZE = 32              # eşya penceresi (px)
ITEM_WALK_SPEED = 90.0      # eşyaya giderken hız (px/s)
ITEM_MAX_AGE = 300.0        # eşya en fazla bu kadar sn ekranda kalır
EAT_TIME = 5.0              # yemek süresi (s)
FOOD_GAP = 0.35             # yerken kabın kedi merkezine uzaklığı (CAT * bu)
EMPTY_BOWL_TIME = 4.0       # boş kap bu kadar sn sonra kaybolur
TOY_POUNCE_DIST = 110       # fare (tahmini yeri) bu kadar yakındaysa atılır (px)
TOY_HIT = 40                # atılınca bu yakınlıktaki fareyi yakalar
TOY_CROUCH_TIME = 0.35      # fareye atılmadan önceki kısa pusu (s)
CHASE_SPEED = 160.0         # fareyi kovalarken hız (px/s)
TOY_PLAYS = 4               # fareyi kaç kez yakalayınca oyun biter
TOY_PAUSE = 0.6             # ıskalayınca bir sonraki kovalamaya kadar bekleme (s)
TOY_BORED_TIME = 60.0       # bu kadar kovalayıp yakalayamazsa sıkılır
# Oyuncak fare kendi kendine koşturur
MOUSE_SPEED = 110.0         # koşturma hızı (px/s)
MOUSE_FLEE_SPEED = 240.0    # yakalanıp bırakılınca kaçış hızı (px/s)
MOUSE_RUN = (0.4, 1.4)      # bir koşturmanın süresi (s, en az-en çok)
MOUSE_PAUSE = (0.4, 1.6)    # duraklama süresi (s)
MOUSE_CAUGHT_TIME = 1.5     # yakalanınca donup kalma süresi (s)
MOUSE_FLEE_TIME = 1.0       # kaçış süresi (s)
MOUSE_SCARE_DIST = 160      # kedi bu kadar yakınsa koşturmaya ondan uzağa başlar

# Klavyeye tepki ve mola hatırlatıcısı (süreler sn)
TYPING_MIN = 4.0            # bu kadar aralıksız yazınca "yazıyor" sayılır
TYPING_GAP = 3.0            # yazarken bu kadar duraksama sayılmaz
AWAY_TIME = 180.0           # bu kadar giriş yoksa uzakta: kedi uyur, sen dönünce uyanır
WATCH_TIME = 20.0           # yazarken yanına gelip bu kadar izler
WATCH_COOLDOWN = 120.0      # iki izleme arası en az bu kadar
BREAK_EVERY = 50 * 60.0     # bu kadar aralıksız çalışınca mola hatırlatır
BREAK_IDLE_RESET = 5 * 60.0  # bu kadar uzak kalmak mola sayılır
BREAK_SNOOZE = 10 * 60.0    # hatırlatma kapatılınca bu kadar sonra tekrar
REMIND_MEOW_EVERY = 4.0     # hatırlatırken kaç sn'de bir miyavlar
REMIND_MAX = 60.0           # en fazla bu kadar hatırlatır, sonra erteler
SURFACE_HEADROOM = 0.5      # pencere üstünde kedinin bu kadarı ekrana sığmalı

# Pencere kenarına tırmanma
CLIMB_SPEED = 80.0          # px/s
CLIMB_MAX = 1400            # en fazla bu kadar yukarı tırmanır
CLIMB_REACH_X = 400         # kenar en fazla bu kadar uzaktaysa gider
LATCH_HEIGHT = 50            # duvara sıçrayıp tutunma yüksekliği (px)
LATCH_TIME = 0.35           # sıçrama süresi (sn)
CLIMB_INSET = 0.3           # tırmanırken kedinin merkezi kenardan CAT*bu kadar dışarıda

SUPPORT_TOLERANCE = 3

# Sürüklerken savrulma
DRAG_THRESHOLD = 4          # bu kadar px oynarsa tıklama değil sürükleme
SWAY_MAX = 25.0             # derece
SWAY_GAIN = 0.05            # derece / (px/s)
SWAY_STIFFNESS = 150.0
SWAY_DAMPING = 14.0

# sevme: imleç kedinin üstünde gezinirken biriken mesafe (px) eşiği aşınca mırlar
PET_STROKE = 90.0
PET_DECAY = 60.0          # gezinme durunca sayaç saniyede bu kadar azalır
PET_LINGER = 1.5          # sevme bitince bu kadar sonra normale döner (sn)

# gün düzeni: gece daha çok ve daha uzun uyur (bilgisayar saati)
NIGHT_START, NIGHT_END = 23, 7
NIGHT_SLEEP_MULT = 2.5
NIGHT_SLEEP_LONGER = 1.5
# açlık: son mamadan bu kadar sonra (uygulama açıkken) mama ister, sonra arada bir tekrar
HUNGER_AFTER = 3 * 3600.0
HUNGER_REPEAT = 20 * 60.0

# arkadaş kedi: arada bir (sn) ana kedinin yanına gidip oturur
FRIEND_VISIT_MIN, FRIEND_VISIT_MAX = 40.0, 90.0
