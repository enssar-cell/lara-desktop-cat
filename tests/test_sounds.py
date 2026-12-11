import random
import wave
from pathlib import Path

from desktop_cat import config
from desktop_cat.sounds import MeowPlayer

ROOT = Path(__file__).resolve().parents[1]
SOUNDS = ROOT / "assets/sounds"


def test_volume_is_quiet():
    assert 0 < config.MEOW_VOLUME <= 0.4


def test_player_uses_configured_volume(qapp, tmp_path):
    w = wave.open(str(tmp_path / "meow_x.wav"), "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(b"\0\0" * 4410)
    w.close()
    p = MeowPlayer(tmp_path, random.Random(0))
    assert len(p._effects) == 1
    assert all(abs(e.volume() - config.MEOW_VOLUME) < 0.01 for e in p._effects)


def test_player_without_files_is_silent(qapp, tmp_path):
    p = MeowPlayer(tmp_path, random.Random(0))
    assert p.files == []
    p.play()


def test_player_volume_can_change(qapp, tmp_path):
    w = wave.open(str(tmp_path / "meow_x.wav"), "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(b"\0\0" * 4410)
    w.close()
    p = MeowPlayer(tmp_path, random.Random(0))
    p.set_volume(0.8)
    assert all(abs(e.volume() - 0.8) < 0.01 for e in p._effects)


def test_purr_plays_only_if_a_purr_file_exists(qapp, tmp_path):
    import random
    from desktop_cat.sounds import MeowPlayer
    p = MeowPlayer(tmp_path, random.Random(1))
    assert p.purr_effects == []
    p.purr()                                       # dosya yok: sessiz, hata yok
