"""Szkoły: wykaz SIO/RSPO (adresy, typ, liczba uczniów) -> współrzędne przez adresy OSM (offline geokoder)."""
import re
import unicodedata

import pandas as pd

_PREFIX = {"ul", "ulica", "al", "aleja", "aleje", "pl", "plac", "os", "osiedle", "rondo", "skwer", "park", "im"}
_TITLE = {"dr", "gen", "ks", "mjr", "kpt", "plk", "ppor", "prof", "inz", "bp", "abp", "marsz", "marszalka", "generala",
          "doktora", "ksiedza", "majora", "kapitana", "pulkownika", "profesora", "biskupa", "sw", "swietego", "swietej"}


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).lower().replace("ł", "l"))
    return "".join(c for c in s if not unicodedata.combining(c))


def street_tokens(street) -> list:
    """Znormalizowane tokeny nazwy ulicy bez prefiksów (ul., al.) i tytułów (dr, gen., ks.)."""
    if street is None or (isinstance(street, float) and pd.isna(street)):
        return []
    t = [x for x in re.split(r"[^a-z0-9]+", _fold(street)) if x]
    return [x for x in t if x not in _PREFIX and x not in _TITLE]


def street_key(street) -> str:
    """Klucz ulicy = ostatni znaczący token (nazwisko/nazwa główna): 'ul. dr. Adama Próchnika' -> 'prochnika'."""
    t = street_tokens(street)
    return t[-1] if t else ""


def house_variants(num) -> list:
    """'7/21' -> ['7/21', '7']; '70/72' -> ['70/72', '70', '72']; wielkość liter i spacje bez znaczenia."""
    if num is None or (isinstance(num, float) and pd.isna(num)):
        return []
    n = re.sub(r"\s+", "", str(num).lower())
    out = [n]
    for part in re.split(r"[/,;-]", n):
        if part and part not in out and re.match(r"^\d+[a-z]?$", part):
            out.append(part)
    return out


def parse_tags(s) -> dict:
    """hstore z GDAL (other_tags) -> dict."""
    return dict(re.findall(r'"([^"]+)"=>"((?:[^"\\]|\\.)*)"', s or ""))


def build_address_index(addr: pd.DataFrame) -> dict:
    """addr: kolumny street, housenumber, postcode, kind ('poly'|'point'), idx. Indeks (klucz ulicy, nr) -> lista wierszy."""
    ix = {}
    for r in addr.itertuples():
        k = street_key(r.street)
        for h in house_variants(r.housenumber)[:1]:  # w OSM bierzemy numer dosłownie
            ix.setdefault((k, h), []).append(r)
    return ix


def match_address(ix, street, number, postcode=None):
    """Zwraca (wiersz OSM, metoda) albo (None, 'brak'). Preferuje poligon (budynek) i zgodny kod pocztowy."""
    toks = set(street_tokens(street))
    key = street_key(street)
    for variant_rank, h in enumerate(house_variants(number)):
        cands = ix.get((key, h), [])
        if not cands:
            continue

        def score(r):
            ov = len(toks & set(street_tokens(r.street))) / max(len(toks | set(street_tokens(r.street))), 1)
            pc = 1 if (postcode and getattr(r, "postcode", None) == postcode) else 0
            return (pc, ov, r.kind == "poly")

        best = max(cands, key=score)
        return best, ("dokladny" if variant_rank == 0 else "wariant_numeru") + (f"_{len(cands)}kand" if len(cands) > 1 else "")
    return None, "brak"
