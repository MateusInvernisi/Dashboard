import hashlib, re

_PASTEL1 = ["#fbb4ae","#b3cde3","#ccebc5","#decbe4","#fed9a6",
            "#ffffcc","#e5d8bd","#fddaec","#f2f2f2"]
_SET3 = ["#8dd3c7","#ffffb3","#bebada","#fb8072","#80b1d3",
         "#fdb462","#b3de69","#fccde5","#d9d9d9","#bc80bd",
         "#ccebc5","#ffed6f"]

def _color_hash(label: str, n_eps: int = 10) -> str:
    if not label:
        return "#cccccc"
    palette = _PASTEL1 if n_eps <= 9 else _SET3
    key = label.strip().lower().encode("utf-8")
    base = int(hashlib.md5(key).hexdigest()[:8], 16)
    return palette[base % len(palette)]

def palette_for(labels: list[str]) -> tuple[list[str], list[str]]:
    domain = sorted({(x or "").strip().lower() for x in labels})
    range_hex = [_color_hash(x) for x in domain]
    return domain, range_hex

def canonicalize_device(s: str | None) -> str:
    if not s:
        return "NAO_ESPECIFICADO"
    t = (s or "").strip().lower()
    t = re.sub(r"\s+", " ", t)
    MAP = {
        "cvc": "CVC",
        "cateter venoso central": "CVC",
        "foley": "FOLEY",
        "sonda vesical de demora": "FOLEY",
        "art line": "ART_LINE",
        "linha arterial": "ART_LINE",
        "sonda nasoenteral": "SNE", "sonda nasoenterica": "SNE", "sne": "SNE",
        "sonda nasogastrica": "SNG", "sng": "SNG",
        "dreno torax": "DRENO_TORAX", "dreno tórax": "DRENO_TORAX", "dreno torácico": "DRENO_TORAX",
        "penrose": "PENROSE", "pensore": "PENROSE",
    }
    return MAP.get(t, t.upper())
