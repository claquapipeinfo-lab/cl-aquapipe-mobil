import os
import re
import json
import unicodedata
from datetime import datetime
from supabase import create_client

SUPABASE_URL = "https://" + "wveiouzslaqeihyhkcaw.supabase.co"
SUPABASE_KEY = "sb_publishable_yjYJuPNcPYrH2_bYJpheOg_71U67WKZ"
BUCKET_NEV = "cl-aquapipe-fajlok"
PROFIL_FAJL = "vallalkozoi_profil.json"
ELRENDEZES_FAJL = "admin_elrendezes.json"

def get_sb():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def szam_tisztit(ertek) -> int:
    s = re.sub(r"[^\d]", "", str(ertek or "0"))
    return int(s) if s else 0

def biztonsagos_nev(szoveg: str) -> str:
    norm = unicodedata.normalize("NFKD", str(szoveg or "fajl")).encode("ASCII", "ignore").decode("ASCII")
    return re.sub(r"[^A-Za-z0-9_-]", "_", norm).strip("_") or "CL_Fajl"

SZAKMA_STRUKTURA = {
    "Épületgépészet": ["Vízvezetékszerelő", "Fűtésszerelő", "Gázszerelő", "Klíma- és hőszivattyú-szerelő", "Szellőzéstechnika"],
    "Villamosság": ["Erősáramú villanyszerelő", "Gyengeáramú / Okosotthon szerelő", "Napelem / Töltőállomás kivitelező"],
    "Szerkezetépítés": ["Kőműves", "Ács-állványozó", "Tetőfedő-bádogos"],
    "Szakipari munkák": ["Hideg-meleg burkoló", "Festő-mázoló-tapétázó", "Gipszkartonozó / Szárazépítő"],
    "Fővállalkozás": ["Generálkivitelező", "Műszaki ellenőr / Felelős műszaki vezető"]
}

ALAP_PROFIL = {
    "beallitva": False,
    "cegnev": "",
    "szekhely": "",
    "adoszam": "",
    "nyilvantartasi_szam": "",
    "bankszamla": "",
    "felelos_nev": "",
    "igazolvany_szam": "",
    "telefon": "",
    "email": "",
    "weboldal": "",
    "szakmak": {"Épületgépészet": ["Vízvezetékszerelő", "Fűtésszerelő", "Gázszerelő"]},
    "utolso_modositas": ""
}

def profil_szoveges_blokk(profil: dict) -> str:
    sorok = []
    for foszakma, alszakmak in profil.get("szakmak", {}).items():
        if alszakmak:
            sorok.append(f"{foszakma}: {', '.join(alszakmak)}")
    return " | ".join(sorok) if sorok else "Általános kivitelezés"
def profil_betolt(sb) -> dict:
    if os.path.exists(PROFIL_FAJL):
        try:
            d = json.load(open(PROFIL_FAJL, "r", encoding="utf-8"))
            if d.get("cegnev"):
                return d
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{PROFIL_FAJL}")
        if adat:
            d = json.loads(adat.decode("utf-8"))
            with open(PROFIL_FAJL, "w", encoding="utf-8") as fp:
                json.dump(d, fp, ensure_ascii=False, indent=2)
            return d
    except Exception:
        pass
    return ALAP_PROFIL.copy()

def profil_ment(sb, profil: dict):
    profil["beallitva"] = True
    profil["utolso_modositas"] = datetime.now().strftime("%Y.%m.%d. %H:%M")
    with open(PROFIL_FAJL, "w", encoding="utf-8") as fp:
        json.dump(profil, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(f"rendszer/{PROFIL_FAJL}", json.dumps(profil, ensure_ascii=False, indent=2).encode("utf-8"), {"x-upsert": "true"})
    except Exception:
        pass

ALAP_ELRENDEZES = {
    "pc_oszlop": 3,
    "mobil_oszlop": 2,
    "csempek": [
        {"id": "uj_projekt", "ikon": "📄", "nev": "ÚJ PROJEKT / FŐDOKUMENTUM", "aktiv": True},
        {"id": "sos_munka", "ikon": "🚨", "nev": "SOS HIBAELHÁRÍTÁS & KÁRMENTÉS", "aktiv": True},
        {"id": "mentett_dok", "ikon": "📁", "nev": "MENTETT DOKUMENTUMOK", "aktiv": True},
        {"id": "munkanaptar", "ikon": "📅", "nev": "MUNKANAPTÁR (0–24)", "aktiv": True},
        {"id": "uzenetkozpont", "ikon": "✉️", "nev": "E-MAIL & ÜZENETKÖZPONT", "aktiv": True},
        {"id": "vallalkozoi_profil", "ikon": "🏢", "nev": "VÁLLALKOZÓI PROFIL", "aktiv": True}
    ]
}

def elrendezes_betolt(sb) -> dict:
    if os.path.exists(ELRENDEZES_FAJL):
        try:
            return json.load(open(ELRENDEZES_FAJL, "r", encoding="utf-8"))
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{ELRENDEZES_FAJL}")
        if adat:
            d = json.loads(adat.decode("utf-8"))
            with open(ELRENDEZES_FAJL, "w", encoding="utf-8") as fp:
                json.dump(d, fp, ensure_ascii=False, indent=2)
            return d
    except Exception:
        pass
    return json.loads(json.dumps(ALAP_ELRENDEZES))

def elrendezes_ment(sb, elrendezes: dict):
    with open(ELRENDEZES_FAJL, "w", encoding="utf-8") as fp:
        json.dump(elrendezes, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(f"rendszer/{ELRENDEZES_FAJL}", json.dumps(elrendezes, ensure_ascii=False, indent=2).encode("utf-8"), {"x-upsert": "true"})
    except Exception:
        pass
