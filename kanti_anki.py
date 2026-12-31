"""Kanti Tiny offline card audio generator for Anki."""
import ctypes
import hashlib
import html
import os
import platform
import re
import struct
import threading

SAMPLE_RATE = 24000
DEFAULT_SEED = 0x5EED1234


class KantiEmptyTextError(ValueError):
    pass


def strip_card_html(raw):
    text = re.sub(r"\[sound:[^\]]+\]", " ", str(raw or ""))
    # A cloze is read as its answer: {{c1::Paris::city}} becomes Paris.
    while True:
        plain = re.sub(r"\{\{c\d+::((?:(?!\{\{|\}\}).)*?)(?:::(?:(?!\{\{|\}\}).)*)?\}\}", r"\1", text, flags=re.S)
        if plain == text:
            break
        text = plain
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _platform_tag():
    sys_name = platform.system()
    mach = platform.machine().lower()
    if sys_name == "Darwin":
        arch = "arm64" if mach in ("arm64", "aarch64") else "x86_64"
        return f"darwin-{arch}", "libkanti.dylib"
    if sys_name == "Windows":
        return "windows-x86_64", "kanti.dll"
    arch = "aarch64" if mach in ("arm64", "aarch64") else "x86_64"
    return f"linux-{arch}", "libkanti.so"


def find_library(explicit_path=None):
    if explicit_path and os.path.isfile(explicit_path):
        return explicit_path
    env_path = os.environ.get("KANTI_LIB_PATH")
    if env_path and os.path.isfile(env_path):
        return env_path
    tag, name = _platform_tag()
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (
        os.path.join(here, "native", tag, name),
        os.path.join(here, "native", name),
        os.path.join(here, name),
        os.path.join(here, "..", "..", "core", "native", "build", "cross", tag, name),
        os.path.join(here, "..", "..", "core", "native", "build", name),
    ):
        if os.path.isfile(cand):
            return cand
    raise RuntimeError(f"Could not locate {tag}/{name}")


class KantiAnkiEngine:
    sample_rate = SAMPLE_RATE
    default_seed = DEFAULT_SEED

    def __init__(self, lib_path=None):
        self._lib = ctypes.CDLL(find_library(lib_path))
        self._lib.kanti_init.argtypes = []
        self._lib.kanti_say_pcm.argtypes = [ctypes.c_char_p, ctypes.c_uint32, ctypes.POINTER(ctypes.POINTER(ctypes.c_int16))]
        self._lib.kanti_say_pcm.restype = ctypes.c_int
        self._lib.kanti_free.argtypes = [ctypes.c_void_p]
        self._lock = threading.Lock()
        self._lib.kanti_init()

    def say_bytes(self, text, seed=DEFAULT_SEED):
        """24 kHz mono samples as little-endian 16-bit bytes."""
        if not isinstance(text, str) or not text.strip():
            raise KantiEmptyTextError("Text to speak must not be empty.")
        ptr = ctypes.POINTER(ctypes.c_int16)()
        with self._lock:
            n = self._lib.kanti_say_pcm(text.encode("utf-8"), ctypes.c_uint32(seed), ctypes.byref(ptr))
            if n == -2:
                raise KantiEmptyTextError("Text to speak must not be empty.")
            if n <= 0 or not ptr:
                raise RuntimeError(f"Synthesis failed ({n})")
            try:
                return ctypes.string_at(ptr, 2 * n)
            finally:
                self._lib.kanti_free(ptr)

    def say(self, text, seed=DEFAULT_SEED):
        pcm = self.say_bytes(text, seed)
        return list(struct.unpack(f"<{len(pcm) // 2}h", pcm))

    def card_audio(self, text, seed=DEFAULT_SEED):
        """The file name and the WAV bytes for one card field."""
        clean = strip_card_html(text)
        if not clean:
            raise KantiEmptyTextError("Card field has no readable text.")
        pcm = self.say_bytes(clean, seed)
        head = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(pcm), b"WAVE", b"fmt ", 16, 1, 1,
                           SAMPLE_RATE, 2 * SAMPLE_RATE, 2, 16, b"data", len(pcm))
        digest = hashlib.sha256(f"{seed}:{clean}".encode("utf-8")).hexdigest()[:16]
        return f"kanti_{digest}.wav", head + pcm

    def generate_card_audio(self, text, media_dir, seed=DEFAULT_SEED):
        filename, wav = self.card_audio(text, seed)
        os.makedirs(media_dir, exist_ok=True)
        path = os.path.join(media_dir, filename)
        with open(path, "wb") as f:
            f.write(wav)
        return filename, f"[sound:{filename}]", path
