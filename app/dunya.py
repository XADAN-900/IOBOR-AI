"""World-language layer: every living language, built on two open-source tools.

  Babel      (Unicode CLDR)  names in English, Turkish and the language itself, writing direction, 600+ language names
  py3langid  (langid.py)     offline detection of 140+ languages

Both are optional: when a package is missing (and cannot be installed) every function degrades to "unknown", so the
64 hand-tuned languages in dil.py keep working exactly as before.
"""
import sys
import unicodedata

_Locale = None
_YOK = set()
_LID = None
_ADLAR = None
_TUM = None


def _babel():
    global _Locale
    if _Locale is None and "babel" not in _YOK:
        try:
            try:
                import babel.core as bc
            except ImportError:
                import araclar
                araclar.gerek("babel")
                import babel.core as bc
            _Locale = bc.Locale
        except Exception:  # noqa
            _YOK.add("babel")
    return _Locale


def _kat(s):
    return unicodedata.normalize("NFKD", (s or "").lower().translate(str.maketrans("İIı", "iii"))).encode("ascii", "ignore").decode() or (s or "").lower()


def _isim(s):
    return (s or "").strip().lower().translate(str.maketrans("İIı", "iii"))


def _yerel(kod):
    L = _babel()
    if not L:
        return None
    try:
        return L.parse(kod.replace("-", "_"))
    except Exception:  # noqa
        return None


def var(kod):
    L = _babel()
    if not L or not kod:
        return False
    try:
        return kod in L("en").languages
    except Exception:  # noqa
        return False


def en_ad(kod):
    L = _babel()
    try:
        return L("en").languages.get(kod) if L else None
    except Exception:  # noqa
        return None


def tr_ad(kod):
    L = _babel()
    try:
        return L("tr").languages.get(kod) if L else None
    except Exception:  # noqa
        return None


def ad(kod):
    """Language name in the language itself (e.g. 'íslenska', 'Èdè Yorùbá')."""
    l = _yerel(kod)
    if not l:
        return None
    try:
        s = l.get_display_name(l)
        return (s[:1].upper() + s[1:]) if s else None
    except Exception:  # noqa
        return None


def rtl(kod):
    l = _yerel(kod)
    try:
        return bool(l and l.text_direction == "rtl")
    except Exception:  # noqa
        return False


def kodlar():
    """Codes of all living languages that have full CLDR data (~310)."""
    global _TUM
    if _TUM is None:
        try:
            from babel import localedata
            _TUM = sorted(i for i in localedata.locale_identifiers() if "_" not in i and i not in ("und", "root"))
        except Exception:  # noqa
            _TUM = []
    return _TUM


def bul(s):
    """'icelandic', 'İzlandaca', 'íslenska', 'is', 'yor' ... -> language code or None (all 600+ Babel languages)."""
    global _ADLAR
    s = _isim(s)
    L = _babel()
    if not s or not L:
        return None
    if _ADLAR is None:
        _ADLAR = {}
        try:
            en = L("en").languages
            tr = L("tr").languages
            for k, v in en.items():
                if "_" in k:
                    continue
                for a in (k, v, tr.get(k)):
                    if a:
                        _ADLAR.setdefault(_isim(a), k)
                        _ADLAR.setdefault(_kat(a), k)
            for k in kodlar():
                n = ad(k)
                if n:
                    _ADLAR.setdefault(_isim(n), k)
                    _ADLAR.setdefault(_kat(n), k)
        except Exception:  # noqa
            pass
    if s in _ADLAR:
        return _ADLAR[s]
    k = _kat(s)
    if k in _ADLAR:
        return _ADLAR[k]
    if len(s) >= 3:
        for a, kod in _ADLAR.items():
            if a.startswith(s) or a.startswith(k):
                return kod
    return None


# ------------------------------------------------------------------ detection
def _model():
    global _LID
    if _LID is None and "langid" not in _YOK:
        try:
            try:
                import py3langid.langid as lg
            except ImportError:
                import araclar
                araclar.gerek("py3langid")
                import py3langid.langid as lg
            import os
            _LID = lg.LanguageIdentifier.from_modelpath(os.path.join(lg.MODEL_DIR, lg.MODEL_FILE), norm_probs=True)
        except Exception:  # noqa
            _YOK.add("langid")
    return _LID


_DUZELT = {"nb": "no", "nn": "no", "iw": "he", "in": "id", "jw": "jv"}


def tespit(metin):
    """-> (language code, probability 0..1) from py3langid, or (None, 0.0) when unavailable / text too short."""
    m = _model()
    if not m or not metin or len(metin.strip()) < 12:
        return None, 0.0
    try:
        kod, p = m.classify(metin)
        return _DUZELT.get(kod, kod), float(p)
    except Exception:  # noqa
        return None, 0.0


def hazir():
    return bool(_babel()) and bool(_model())


if __name__ == "__main__":
    print(len(kodlar()), "languages;", "detector:", bool(_model()), file=sys.stderr)
