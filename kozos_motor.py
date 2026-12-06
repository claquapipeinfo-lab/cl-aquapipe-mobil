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
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

SZAKMAI_SZERZODES_ZARADEKOK = {
    "Épületgépészet": "A Vállalkozó a vízellátási, csatornázási, fűtési és gázszerelési munkákat az MSZ EN 806 szabványsorozat, a 11/2013. (III. 21.) NGM rendelet (GMBSZ), valamint a gyártói beépítési előírások maradéktalan betartásával végzi. Rejtett vezetékek elburkolása előtt nyomáspróba-jegyzőkönyv felvétele kötelező.",
    "Villamosság": "A Vállalkozó a villanyszerelési munkákat az MSZ HD 60364 szabványsorozat (érintésvédelem, túláram- és túlfeszültség-védelem) előírásai szerint végzi, és az elkészült hálózatról első felülvizsgálati jegyzőkönyvet ad át.",
    "Szerkezetépítés": "A Vállalkozó a kőműves, ács és tetőfedő szerkezeti munkákat az OTÉK és az érvényes statikai/kiviteli tervek szerint, első osztályú minőségben végzi.",
    "Szakipari munkák": "A Vállalkozó a burkolási, festési és szárazépítési munkákat a megfelelő alapfelület-előkészítés (alapozás, vízszigetelés) után, a technológiai száradási idők betartásával végzi.",
    "Fővállalkozás": "A Vállalkozó fővállalkozóként felel a szakágak összehangolásáért, az építési napló vezetéséért és a határidőre történő műszaki átadásért."
}

def elo_web_keres(kerdes: str, max_db: int = 8) -> list:
    eredm = []
    try:
        qw = urllib.parse.quote(kerdes)
        wh = "hu." + "wikipedia.org"
        wurl = f"https://{wh}/w/api.php?action=query&list=search&srsearch={qw}&format=json&utf8=1"
        wd = json.loads(urllib.request.urlopen(urllib.request.Request(wurl, headers={"User-Agent": "CL-AquaPipe/3.0"}), timeout=6).read().decode("utf-8"))
        for sr in wd.get("query", {}).get("search", [])[:4]:
            snip = re.sub(r"<.*?>", "", sr.get("snippet", ""))
            eredm.append({"cim": f"Műszaki Tudástár: {sr.get('title', '')}", "leiras": snip, "ar": 0, "norma_ora": 1.0})
    except Exception:
        pass
    try:
        q = urllib.parse.quote(kerdes)
        host = "news." + "google.com"
        url = f"https://{host}/rss/search?q={q}&hl=hu&gl=HU&ceid=HU:hu"
        root = ET.fromstring(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=6).read())
        for item in root.findall(".//item")[:max_db]:
            c = (item.findtext("title") or "").strip()
            d = re.sub(r"<.*?>", "", item.findtext("description") or "").strip()
            ar_m = re.search(r"(\d[\d\s\.]{1,8})\s*(Ft|HUF)", f"{c} {d}", re.IGNORECASE)
            if c:
                eredm.append({"cim": c, "leiras": d[:240], "ar": szam_tisztit(ar_m.group(1)) if ar_m else 0, "norma_ora": 1.0})
    except Exception:
        pass
    return eredm

def online_anyag_kereses(keresoszo: str) -> list:
    return elo_web_keres(f"{keresoszo} ár Ft építőipar épületgépészet", max_db=8)

def online_terc_kereses(munka_nev: str) -> list:
    return elo_web_keres(f"TERC ETALON Építési normagyűjtemény {munka_nev} normaidő rezsióradíj", max_db=8)
CSOMAGOK_INDEX = "dokumentum_csomagok.json"

def uj_csomag_sorszam(sb, tipus: str = "PROJEKT") -> str:
    ev = datetime.now().year
    elotag = "SOS" if tipus == "SOS" else "CLA"
    csomagok = csomagok_betolt(sb)
    azonos = [c for c in csomagok if str(c.get("sorszam", "")).startswith(f"{elotag}-{ev}-")]
    kov = len(azonos) + 1
    return f"{elotag}-{ev}-{kov:04d}"

def csomagok_betolt(sb) -> list:
    if os.path.exists(CSOMAGOK_INDEX):
        try:
            return json.load(open(CSOMAGOK_INDEX, "r", encoding="utf-8"))
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{CSOMAGOK_INDEX}")
        if adat:
            lista = json.loads(adat.decode("utf-8"))
            with open(CSOMAGOK_INDEX, "w", encoding="utf-8") as fp:
                json.dump(lista, fp, ensure_ascii=False, indent=2)
            return lista
    except Exception:
        pass
    return []

def csomagok_ment(sb, lista: list):
    with open(CSOMAGOK_INDEX, "w", encoding="utf-8") as fp:
        json.dump(lista, fp, ensure_ascii=False, indent=2)
    try:
        sb.storage.from_(BUCKET_NEV).upload(f"rendszer/{CSOMAGOK_INDEX}", json.dumps(lista, ensure_ascii=False, indent=2).encode("utf-8"), {"x-upsert": "true"})
    except Exception:
        pass

def csomag_hozzaad_vagy_frissit(sb, uj_csomag: dict):
    lista = csomagok_betolt(sb)
    meglevo_idx = next((i for i, c in enumerate(lista) if c.get("sorszam") == uj_csomag.get("sorszam")), None)
    if meglevo_idx is not None:
        lista[meglevo_idx] = uj_csomag
    else:
        lista.insert(0, uj_csomag)
    csomagok_ment(sb, lista)
