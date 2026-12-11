import ast
import re
from pathlib import Path

from desktop_cat import i18n
from desktop_cat.i18n import EN, resolve, set_language, t

SRC = Path(__file__).resolve().parents[1] / "src" / "desktop_cat"


def teardown_function():
    set_language("tr")


def test_turkish_is_the_source_text():
    set_language("tr")
    assert t("Mama ver") == "Mama ver"
    assert t("{name} şu an", name="Pamuk") == "Pamuk şu an"


def test_english_translates_and_fills_placeholders():
    set_language("en")
    assert t("Mama ver") == "Feed"
    assert t("{name} şu an", name="Pamuk") == "Pamuk is"


def test_unknown_text_falls_back_to_itself():
    set_language("en")
    assert t("böyle bir metin yok") == "böyle bir metin yok"


def test_resolve_picks_saved_language_else_system():
    assert resolve("en", "tr_TR") == "en"
    assert resolve("tr", "en_US") == "tr"
    assert resolve("", "tr_TR") == "tr"
    assert resolve("", "de_DE") == "en"
    assert resolve("xx", "tr_TR") == "tr"


def test_every_translation_keeps_the_placeholders():
    for tr_text, en_text in EN.items():
        assert set(re.findall(r"{\w+}", tr_text)) == set(re.findall(r"{\w+}", en_text)), tr_text


def _t_calls():
    for f in SRC.glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "t" and n.args \
                    and isinstance(n.args[0], ast.Constant):
                yield f.name, n.args[0].value


def test_every_wrapped_text_has_an_english_translation():
    missing = sorted({(f, s) for f, s in _t_calls() if s not in EN})
    assert not missing, missing


def test_no_untranslated_turkish_left_in_the_ui_code():
    """Türkçe harf içeren her arayüz metni t(...) içinde ya da EN sözlüğünde olmalı."""
    wrapped = {s for _, s in _t_calls()} | set(EN)
    # arayüz metni olmayanlar: isimden kimlik üreten harf tablosu, yazı tipi harf eşlemesi,
    # ekrana çıkmayan iç hata
    not_ui = {"characters.py", "ui_kit.py", "roster.py"}
    left = []
    for f in SRC.glob("*.py"):
        if f.name == "i18n.py" or f.name in not_ui:
            continue
        tree = ast.parse(f.read_text(encoding="utf-8"))
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
                and n.body and isinstance(n.body[0], ast.Expr)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs \
                    and re.search(r"[çğıöşüÇĞİÖŞÜ]", n.value) and n.value not in wrapped:
                left.append((f.name, n.lineno, n.value))
    assert not left, left


def test_language_module_state():
    set_language("en")
    assert i18n.LANG == "en"


# simge adları ve kapatma düğmesinin işareti yazı değildir
NOT_TEXT = {"paw", "food", "toy", "sleep", "wake", "clock", "sound", "mute", "X"}
UI_CALLS = ("_label", "PixelButton", "PixelCheck", "SwatchButton", "setText", "setToolTip",
            "header", "QAction", "Bubble", "drawText", "setPlaceholderText", "setWindowTitle")


def test_ui_calls_never_get_a_raw_text():
    """Ekrana yazı koyan çağrılara düz metin değil, t(...) verilir (Türkçe harfsiz olsa da)."""
    raw = []
    for f in SRC.glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if not isinstance(n, ast.Call):
                continue
            name = getattr(n.func, "id", None) or getattr(n.func, "attr", "")
            if name not in UI_CALLS:
                continue
            for a in n.args:
                if isinstance(a, ast.Constant) and isinstance(a.value, str) \
                        and any(c.isalpha() for c in a.value) and a.value not in NOT_TEXT:
                    raw.append((f.name, n.lineno, a.value))
    assert not raw, raw
