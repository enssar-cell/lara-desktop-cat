"""Arayüz dili. Metinler kodda Türkçe yazılır; t() seçili dil İngilizceyse karşılığını verir.

Dil uygulama açılırken bir kez seçilir (set_language). Değişince uygulama yeniden başlar.
"""
from __future__ import annotations

LANGUAGES = {"tr": "Türkçe", "en": "English"}
LANG = "tr"


def set_language(code: str) -> None:
    global LANG
    LANG = code if code in LANGUAGES else "tr"


def resolve(saved: str, system_locale: str) -> str:
    """Kayıtlı dil varsa o; yoksa sistem dili Türkçeyse Türkçe, değilse İngilizce."""
    if saved in LANGUAGES:
        return saved
    return "tr" if system_locale.lower().startswith("tr") else "en"


def t(text: str, **values) -> str:
    out = EN.get(text, text) if LANG == "en" else text
    return out.format(**values) if values else out


EN: dict[str, str] = {
    # kedinin durumu (panel)
    "Oturuyor": "Sitting",
    "Geziniyor": "Wandering",
    "İmleci kovalıyor": "Chasing the cursor",
    "Zıplıyor": "Jumping",
    "Düşüyor": "Falling",
    "Uyuyor": "Sleeping",
    "Miyavlıyor": "Meowing",
    "Kucağında": "In your arms",
    "Tırmanıyor": "Climbing",
    "Duvara tutunuyor": "Clinging to the wall",
    "Patisini yalıyor": "Grooming",
    "Geriniyor": "Stretching",
    "Pusuda": "Lurking",
    "Atılıyor": "Pouncing",
    "Mama yiyor": "Eating",
    "Mola hatırlatıyor": "Break reminder",
    "Seviliyor": "Being petted",
    "Fareyi kovalıyor": "Chasing the mouse",
    "Acıktı": "Hungry",
    "Saklanıyor": "Hidden",
    # aksesuarlar
    "Kurdele": "Bow",
    "Taç": "Crown",
    "Çiçek": "Flower",
    "Parti şapkası": "Party hat",
    # tepsi menüsü ve panel
    "Paneli aç": "Open panel",
    "Mama ver": "Feed",
    "Oyuncak at": "Throw toy",
    "Çıkış": "Quit",
    "Paneli kapat": "Close panel",
    "Karakter değiştir": "Change character",
    "Gizle": "Hide",
    "Göster": "Show",
    "Uyut": "Sleep",
    "Uyandır": "Wake up",
    "Yanıma gel": "Come here",
    "BUGÜN": "TODAY",
    "EYLEMLER": "ACTIONS",
    "AYARLAR": "SETTINGS",
    "Ses": "Sound",
    "Mola": "Break",
    "Hareket": "Energy",
    "Sakin": "Calm",
    "Normal": "Normal",
    "Hareketli": "Lively",
    "Boy": "Size",
    "Acıkınca mama istesin": "Ask for food when hungry",
    "Windows açılınca başlasın": "Start with Windows",
    "Kapat": "Quit",
    "Uygulamayı kapat": "Quit the app",
    "{name} şu an": "{name} is",
    "{n} dk": "{n} min",
    "%{n}": "{n}%",
    "{h} sa {m} dk": "{h} h {m} min",
    "Mama {n}": "Food {n}",
    "Fare {n}": "Mice {n}",
    "Sevilme {n}": "Pets {n}",
    "Uyku {d}": "Sleep {d}",
    "Dil: Türkçe": "Language: English",
    "Dili değiştir (uygulama yeniden başlar)": "Change language (the app restarts)",
    # konuşma balonu
    "Karnım acıktı!": "I'm hungry!",
    "mama ver · tıkla: sonra": "feed me · click: later",
    "Mola zamanı!": "Break time!",
    "kalk biraz gerin · tıkla: ertele": "get up and stretch · click: snooze",
    # karakter penceresi
    "Karakterler": "Characters",
    "Bir kediye tıkla, ekrandaki kedi o olsun.": "Click a cat to put it on your screen.",
    "Fotoğraftan yeni kedi": "New cat from a photo",
    "Yeni kedi": "New cat",
    "Düzenle": "Edit",
    "Sil": "Delete",
    "Dışa aktar": "Export",
    "Kediyi .kedi dosyası olarak kaydet, arkadaşına gönder":
        "Save the cat as a .kedi file to send to a friend",
    "İçe al": "Import",
    "Arkadaşının gönderdiği .kedi dosyasını ekle": "Add a .kedi file a friend sent you",
    "Kafasına takılsın:": "Wear on the head:",
    "Tıkladıkça sıradaki aksesuar (ekrandaki kedi için)":
        "Click for the next accessory (for the cat on screen)",
    "İkinci kedi de dolaşsın:": "Second cat walking around:",
    "Tıkladıkça sıradaki kedi; Yok = tek kedi": "Click for the next cat; None = one cat",
    "Aksesuar: {name}": "Accessory: {name}",
    "Arkadaş: {name}": "Friend: {name}",
    "Yok": "None",
    "Vazgeç": "Cancel",
    "Evet, sil": "Yes, delete",
    "Kediyi dışa aktar": "Export cat",
    "Kedi içe al": "Import cat",
    "Kedi dosyası (*.kedi)": "Cat file (*.kedi)",
    "{name} kaydedildi: {file}": "{name} saved: {file}",
    "{name} eklendi. Tıklayınca ekranda dolaşır.": "{name} added. Click it to put it on screen.",
    "{name} silinsin mi?": "Delete {name}?",
    "Kaydedilemedi. Başka bir klasör dene.": "Couldn't save. Try another folder.",
    "Kaydedilemedi (disk ya da izin sorunu).": "Couldn't save (disk or permission problem).",
    # kedi düzenleyici
    "Resimler (*.png *.jpg *.jpeg *.bmp *.webp)": "Images (*.png *.jpg *.jpeg *.bmp *.webp)",
    "Fotoğraf seç": "Choose photo",
    "Fotoğrafta tüye tıkla:": "Click the fur in the photo:",
    "Ana renk": "Main colour",
    "Koyu renk": "Dark colour",
    "Kedinin genel tüy rengi": "The cat's overall fur colour",
    "Tüyün gölgeli, koyu tonu": "The shaded, darker tone of the fur",
    "Çizgili": "Striped",
    "Tekir çizgileri": "Tabby stripes",
    "Beyaz göğüs/pati": "White chest/paws",
    "Göğüs, ağız, pati uçları ve karın beyaz": "White chest, muzzle, paw tips and belly",
    "İsim": "Name",
    "ör. Pamuk": "e.g. Mittens",
    "İptal": "Cancel",
    "Oluştur": "Create",
    "Kaydet": "Save",
    "Kedini düzenle": "Edit your cat",
    "Kedinin fotoğrafı": "Your cat's photo",
    "Kedinin tüyüne tıkla: renk oradan alınır": "Click the cat's fur: the colour is taken from there",
    "Fotoğraf seçmek için tıkla": "Click to choose a photo",
    "Kedinin\nfotoğrafını\nseçmek için tıkla": "Click to\nchoose your\ncat's photo",
    "Bu dosya açılamadı. PNG ya da JPG bir fotoğraf seç.":
        "Couldn't open this file. Choose a PNG or JPG photo.",
    "Bu kedi silinmiş; kaydedilemedi.": "This cat was deleted; couldn't save.",
    "Kaydedilemedi (disk ya da izin sorunu). Tekrar dene.":
        "Couldn't save (disk or permission problem). Try again.",
    # hata iletileri (kullanıcıya gösterilir)
    "isim 1-16 karakter olmalı": "name must be 1-16 characters",
    "Lara değiştirilemez": "Lara can't be changed",
    "bu kedi silinmiş": "this cat was deleted",
    "Lara silinemez": "Lara can't be deleted",
    "Lara dışa aktarılamaz.": "Lara can't be exported.",
    "Kedi bilgisi bozuk.": "The cat data is damaged.",
    "Fotoğraf kaydedilemedi.": "Couldn't save the photo.",
    "Dosya çok büyük (en fazla 5 MB).": "The file is too big (5 MB at most).",
    "Dosya açılamadı ya da bozuk.": "The file couldn't be opened or is damaged.",
    "Kedinin fotoğrafı bozuk.": "The cat's photo is damaged.",
    "Bu dosya bir kedi dosyası değil.": "This is not a cat file.",
}
