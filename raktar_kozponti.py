import os
import re
import json
import sqlite3
import base64
import urllib.request
from datetime import datetime
import streamlit as st

RAKTAR_DB = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
RAKTAR_BEALL_FAJL = os.path.join("Helyi_Adatbazis", "raktar_beallitasok.json")

FOKATEGORIAK = [
    "Összes",
    "Csövek",
    "Idomok",
    "Menetes szerelvények (közcsavar, karmantyú, szűkítő)",
    "Csapok, sarokszelepek, nyomáscsökkentők",
    "Szigetelő anyagok",
    "Rögzítő elemek",
    "Szaniter és lefolyó szerelvények",
    "Fűtés- és hűtéstechnika",
    "Vízórák, műszerek és segédanyagok",
]

ANYAGOK = [
    "Összes",
    "PVC",
    "KG-PVC",
    "PP / HT-PP",
    "PPR",
    "Réz",
    "PEX/AL/PEX (ötrétegű)",
    "Inox (rozsdamentes)",
    "Szénacél / Horganyzott",
    "KPE / LPE",
    "Kaucsuk / Polifoam / Kőzetgyapot",
    "Egyéb",
]

JELOLESEK = [
    "Összes",
    "BB",
    "KB",
    "KK",
    "Press",
    "Kulcsos",
    "Forrasztható",
    "Tokos",
    "Menetes",
    "Egyéb",
]

def _beallitasok_betolt() -> dict:
    alap = {"alapertelmezett_arres_szazalek": 25.0, "alapertelmezett_min_db": 5.0, "alapertelmezett_min_fm": 10.0}
    if os.path.exists(RAKTAR_BEALL_FAJL):
        try:
            with open(RAKTAR_BEALL_FAJL, "r", encoding="utf-8") as f:
                adat = json.load(f)
                if isinstance(adat, dict):
                    alap.update(adat)
        except Exception:
            pass
    return alap

def _beallitasok_ment(adat: dict):
    try:
        os.makedirs(os.path.dirname(RAKTAR_BEALL_FAJL), exist_ok=True)
        with open(RAKTAR_BEALL_FAJL, "w", encoding="utf-8") as f:
            json.dump(adat, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def _db_kapcsolat():
    os.makedirs(os.path.dirname(RAKTAR_DB), exist_ok=True)
    conn = sqlite3.connect(RAKTAR_DB, check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS raktar_tetelek (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hely TEXT NOT NULL DEFAULT 'szervizauto',
            cikkszam TEXT DEFAULT '',
            megnevezes TEXT NOT NULL,
            fokategoria TEXT DEFAULT 'Idomok',
            anyag TEXT DEFAULT 'Réz',
            jeloles TEXT DEFAULT 'Egyéb',
            meret TEXT DEFAULT '',
            egyseg TEXT DEFAULT 'db',
            keszlet REAL DEFAULT 0.0,
            min_keszlet REAL DEFAULT 5.0,
            beszerzesi_ar REAL DEFAULT 0.0,
            arres_szazalek REAL DEFAULT 25.0,
            frissitve TEXT DEFAULT ''
        )
    """)
    try:
        conn.execute("ALTER TABLE raktar_tetelek ADD COLUMN gyarto TEXT DEFAULT ''")
    except Exception:
        pass
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rak_hely_kat ON raktar_tetelek(hely, fokategoria, anyag, jeloles)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rak_keres ON raktar_tetelek(cikkszam, megnevezes, meret)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS raktar_mozgas_naplo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datum TEXT,
            hely TEXT,
            cikkszam TEXT,
            megnevezes TEXT,
            valtozas REAL,
            egyseg TEXT,
            dokumentum_sorszam TEXT
        )
    """)
    conn.commit()
    return conn
def _auto_kategorizal(nev: str, cikkszam: str = "") -> tuple:
    """Név és cikkszám alapján automatikusan felismeri a főkategóriát, anyagot, jelölést, méretet és egységet."""
    s = f"{cikkszam} {nev}".lower()

    if any(k in s for k in ("csőhéj", "szigetel", "kaiflex", "armaflex", "polifoam", "kőzetgyapot", "teflon", "kenderkóc", "loctite")):
        kat = "Szigetelő anyagok"
    elif any(k in s for k in ("bilincs", "dübel", "menetes szár", "konzol", "szerelősín", "fali korong", "tűzgátló")):
        kat = "Rögzítő elemek"
    elif any(k in s for k in ("golyóscsap", "sarokszelep", "nyomáscsökkentő", "visszacsapó", "biztonsági szelep", "szűrő", "csap")):
        kat = "Csapok, sarokszelepek, nyomáscsökkentők"
    elif any(k in s for k in ("közcsavar", "karmantyú", "szűkítő", "dugó", "sapka", "hollander")):
        kat = "Menetes szerelvények (közcsavar, karmantyú, szűkítő)"
    elif any(k in s for k in ("szifon", "padlóösszefolyó", "zuhanyfolyóka", "wc", "flexibilis")):
        kat = "Szaniter és lefolyó szerelvények"
    elif any(k in s for k in ("osztó", "radiátor", "termofej", "légtelenítő", "tágulási", "szivattyú")):
        kat = "Fűtés- és hűtéstechnika"
    elif any(k in s for k in ("vízóra", "manométer", "hőmérő", "forrasz", "síkosító")):
        kat = "Vízórák, műszerek és segédanyagok"
    elif any(k in s for k in ("könyök", "t-idom", "t idom", "ív", "idom", "toldó", "csatlakozó", "átmenet")):
        kat = "Idomok"
    elif "cső" in s:
        kat = "Csövek"
    else:
        kat = "Idomok"

    if "kg" in s and "pvc" in s:
        anyag = "KG-PVC"
    elif "pvc" in s:
        anyag = "PVC"
    elif "ppr" in s or "pp-r" in s:
        anyag = "PPR"
    elif "pp" in s or "ht" in s:
        anyag = "PP / HT-PP"
    elif "pex" in s or "ötrétegű" in s or "5 rétegű" in s or "th " in s:
        anyag = "PEX/AL/PEX (ötrétegű)"
    elif "inox" in s or "rozsdamentes" in s or "316" in s or "304" in s:
        anyag = "Inox (rozsdamentes)"
    elif "réz" in s or "sárgaréz" in s or "vörösréz" in s:
        anyag = "Réz"
    elif "kpe" in s or "lpe" in s:
        anyag = "KPE / LPE"
    elif "acél" in s or "horganyzott" in s or "vas" in s:
        anyag = "Szénacél / Horganyzott"
    elif any(k in s for k in ("kaucsuk", "polifoam", "kőzetgyapot", "pe ")):
        anyag = "Kaucsuk / Polifoam / Kőzetgyapot"
    else:
        anyag = "Egyéb"

    if re.search(r'\bbb\b', s):
        jel = "BB"
    elif re.search(r'\bkb\b', s):
        jel = "KB"
    elif re.search(r'\bkk\b', s):
        jel = "KK"
    elif "press" in s:
        jel = "Press"
    elif "kulcsos" in s:
        jel = "Kulcsos"
    elif "forraszt" in s:
        jel = "Forrasztható"
    elif "tokos" in s:
        jel = "Tokos"
    elif "menet" in s:
        jel = "Menetes"
    else:
        jel = "Egyéb"

    m_meret = re.search(r'(dn\s*\d+|\d+\s*[x×]\s*\d+(?:\s*[x×]\s*\d+)?|\d+/\d+"?|\d+\s*mm)', nev, flags=re.IGNORECASE)
    meret = m_meret.group(1).strip() if m_meret else ""
    egyseg = "fm" if kat == "Csövek" or "csőhéj" in s else "db"
    return kat, anyag, jel, meret, egyseg

def szabvanyos_katalogus_generalasa(hely: str, arres_szazalek: float = 25.0) -> int:
    """Legenerálja a teljes szabványos épületgépészeti alapanyag-katalógust a választott raktárba."""
    conn = _db_kapcsolat()
    most = datetime.now().strftime("%Y.%m.%d %H:%M")
    tetelek = []

    csovek = [
        ("Csövek", "PVC", "Tokos", "PVC lefolyócső", ["DN32", "DN40", "DN50", "DN75", "DN110", "DN125", "DN160", "DN200"], 650),
        ("Csövek", "KG-PVC", "Tokos", "KG-PVC külső csatornacső SN4", ["DN110", "DN125", "DN160", "DN200", "DN250", "DN315"], 1450),
        ("Csövek", "PP / HT-PP", "Tokos", "HT-PP beltéri lefolyócső", ["DN32", "DN40", "DN50", "DN75", "DN110"], 790),
        ("Csövek", "PPR", "Egyéb", "PPR vízvezeték cső PN20", ["20x2.8", "25x3.5", "32x4.4", "40x5.5", "50x6.9", "63x8.6"], 620),
        ("Csövek", "Réz", "Forrasztható", "Vörösréz víz- és fűtéscső", ["12x1", "15x1", "18x1", "22x1", "28x1.5", "35x1.5", "42x1.5", "54x2"], 2450),
        ("Csövek", "PEX/AL/PEX (ötrétegű)", "Press", "Ötrétegű PEX/AL/PEX cső", ["16x2", "20x2", "26x3", "32x3", "40x3.5", "50x4", "63x4.5"], 540),
        ("Csövek", "Inox (rozsdamentes)", "Press", "Inox 316L rozsdamentes préselhető cső", ["15x1", "18x1", "22x1.2", "28x1.2", "35x1.5", "42x1.5", "54x1.5"], 3100),
        ("Csövek", "KPE / LPE", "Tokos", "KPE ivóvíz nyomócső PN16", ["20 mm", "25 mm", "32 mm", "40 mm", "50 mm", "63 mm"], 480),
    ]
    for kat, anyag, jel, alapnev, meretek, alap_ar in csovek:
        for i, m in enumerate(meretek):
            cikksz = f"{anyag[:3].upper()}-CSO-{m.replace(' ','').replace('/','-')}"
            tetelek.append((hely, cikksz, f"{alapnev} {m}", kat, anyag, jel, m, "fm", 0.0, 10.0, round(alap_ar * (1 + i * 0.35)), arres_szazalek, most))

    idom_tipusok = ["Könyök 90°", "Könyök 45°", "T-idom", "Karmantyú / Toldó", "Szűkítő", "Végzáró dugó"]
    idom_anyagok = [
        ("PVC", "Tokos", ["DN32", "DN40", "DN50", "DN75", "DN110", "DN160"], 290),
        ("PP / HT-PP", "Tokos", ["DN32", "DN40", "DN50", "DN75", "DN110"], 340),
        ("PPR", "Egyéb", ["20 mm", "25 mm", "32 mm", "40 mm", "50 mm"], 260),
        ("Réz", "Forrasztható", ["12 mm", "15 mm", "18 mm", "22 mm", "28 mm", "35 mm"], 590),
        ("Réz", "Press", ["15 mm", "18 mm", "22 mm", "28 mm", "35 mm"], 1490),
        ("PEX/AL/PEX (ötrétegű)", "Press", ["16x2", "20x2", "26x3", "32x3", "40x3.5"], 1350),
        ("PEX/AL/PEX (ötrétegű)", "Kulcsos", ["16x2", "20x2", "26x3", "32x3"], 1250),
        ("Inox (rozsdamentes)", "Press", ["15 mm", "18 mm", "22 mm", "28 mm", "35 mm", "42 mm", "54 mm"], 2150),
        ("KPE / LPE", "Tokos", ["20 mm", "25 mm", "32 mm", "40 mm", "50 mm"], 890),
    ]
    for anyag, jel, meretek, alap_ar in idom_anyagok:
        for it in idom_tipusok:
            for i, m in enumerate(meretek):
                cikksz = f"{anyag[:3].upper()}-{it[:3].upper()}-{m.replace(' ','')}"
                tetelek.append((hely, cikksz, f"{anyag} {it} {m} ({jel})", "Idomok", anyag, jel, m, "db", 0.0, 5.0, round(alap_ar * (1 + i * 0.25)), arres_szazalek, most))

    menetes_meretek = ['3/8"', '1/2"', '3/4"', '1"', '5/4"', '6/4"', '2"']
    menetes_elemek = [
        ("Közcsavar", "KK", 420),
        ("Karmantyú", "BB", 460),
        ("Könyök 90°", "BB", 590),
        ("Könyök 90°", "KB", 640),
        ("T-idom", "BBB", 780),
        ("Szűkítő közcsavar", "KK", 510),
        ("Szűkítő karmantyú", "KB", 540),
        ("Záródugó", "K", 310),
        ("Zárósapka", "B", 330),
        ("Hollanderes csatlakozó", "KB", 1190),
    ]
    for elem_nev, jel_nyers, alap_ar in menetes_elemek:
        jel = "BB" if "BB" in jel_nyers else ("KB" if "KB" in jel_nyers else ("KK" if "KK" in jel_nyers else "Menetes"))
        for i, m in enumerate(menetes_meretek):
            cikksz = f"REZ-{elem_nev[:4].upper()}-{jel}-{m.replace('/','-').replace('\"','')}"
            tetelek.append((hely, cikksz, f"Sárgaréz {elem_nev} {jel_nyers} {m}", "Menetes szerelvények (közcsavar, karmantyú, szűkítő)", "Réz", jel, m, "db", 0.0, 5.0, round(alap_ar * (1 + i * 0.3)), arres_szazalek, most))

    csapok = [
        ("Golyóscsap BB", "Réz", "BB", ['1/2"', '3/4"', '1"', '5/4"', '6/4"', '2"'], 2190),
        ("Golyóscsap KB", "Réz", "KB", ['1/2"', '3/4"', '1"', '5/4"'], 2350),
        ("Sarokszelep szűrős króm", "Réz", "KK", ['1/2"-3/8"', '1/2"-1/2"'], 2250),
        ("Nyomáscsökkentő manométerrel", "Réz", "BB", ['1/2"', '3/4"', '1"', '5/4"'], 14900),
        ("Y-szűrő ferde ülepítős", "Réz", "BB", ['1/2"', '3/4"', '1"', '5/4"'], 2490),
        ("Rugós visszacsapó szelep", "Réz", "BB", ['1/2"', '3/4"', '1"', '5/4"'], 1990),
        ("KPE elzáró golyóscsap", "KPE / LPE", "Tokos", ["20 mm", "25 mm", "32 mm", "40 mm"], 2890),
    ]
    for nev_alap, anyag, jel, meretek, alap_ar in csapok:
        for i, m in enumerate(meretek):
            cikksz = f"CSAP-{nev_alap[:4].upper()}-{m.replace('/','-').replace('\"','').replace(' ','')}"
            tetelek.append((hely, cikksz, f"{nev_alap} {m}", "Csapok, sarokszelepek, nyomáscsökkentők", anyag, jel, m, "db", 0.0, 3.0, round(alap_ar * (1 + i * 0.25)), arres_szazalek, most))

    szig_rogz = [
        ("Polifoam PE csőhéj 9 mm falvastagság", "Szigetelő anyagok", "Kaucsuk / Polifoam / Kőzetgyapot", ["15 mm", "18 mm", "22 mm", "28 mm", "35 mm", "42 mm"], "fm", 240),
        ("Kaiflex / Armaflex kaucsuk csőhéj 13 mm", "Szigetelő anyagok", "Kaucsuk / Polifoam / Kőzetgyapot", ["15 mm", "18 mm", "22 mm", "28 mm", "35 mm"], "fm", 690),
        ("Gumibetétes csőbilincs M8/M10", "Rögzítő elemek", "Szénacél / Horganyzott", ["15-19 mm", "20-24 mm", "25-30 mm", "32-36 mm", "40-45 mm", "48-54 mm", "110 mm"], "db", 220),
    ]
    for nev_alap, kat, anyag, meretek, egys, alap_ar in szig_rogz:
        for i, m in enumerate(meretek):
            cikksz = f"{kat[:3].upper()}-{nev_alap[:4].upper()}-{m.replace(' ','')}"
            tetelek.append((hely, cikksz, f"{nev_alap} {m}", kat, anyag, "Egyéb", m, egys, 0.0, 10.0 if egys == "fm" else 10.0, round(alap_ar * (1 + i * 0.18)), arres_szazalek, most))

    meglevo = {r[0] for r in conn.execute("SELECT cikkszam FROM raktar_tetelek WHERE hely = ? AND cikkszam != ''", (hely,)).fetchall()}
    ujak = [t for t in tetelek if t[1] not in meglevo]
    if ujak:
        conn.executemany("""
            INSERT INTO raktar_tetelek (hely, cikkszam, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek, frissitve)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ujak)
        conn.commit()
    conn.close()
    return len(ujak)
def _szamla_feldolgozo_ai_vagy_fajl(feltoltott_fajl) -> list:
    """PDF, Excel, CSV vagy lefényképezett számla (JPG/PNG/WEBP) tételes kiolvasása."""
    nev = feltoltott_fajl.name.lower()
    nyers_bytes = feltoltott_fajl.getvalue()
    talalt_sorok = []

    if nev.endswith((".xlsx", ".xls", ".csv")):
        try:
            import pandas as pd
            import io
            if nev.endswith(".csv"):
                df = pd.read_csv(io.BytesIO(nyers_bytes), sep=None, engine="python")
            else:
                df = pd.read_excel(io.BytesIO(nyers_bytes))
            for _, row in df.iterrows():
                ertekek = [str(v).strip() for v in row.values if str(v).strip() not in ("", "nan", "None")]
                if not ertekek:
                    continue
                cikksz = ""
                megnev = ""
                menny = 1.0
                netto_ar = 0.0
                for col_name, val in row.items():
                    cn = str(col_name).lower()
                    vs = str(val).strip()
                    if vs in ("", "nan", "None"):
                        continue
                    if any(k in cn for k in ("cikksz", "sku", "kód", "kod")) and not cikksz:
                        cikksz = vs
                    elif any(k in cn for k in ("megnev", "termék", "termek", "név", "nev", "leírás")) and not megnev:
                        megnev = vs
                    elif any(k in cn for k in ("menny", "db", "fm", "qty")):
                        try:
                            menny = float(re.sub(r"[^\d\.,]", "", vs).replace(",", "."))
                        except Exception:
                            pass
                    elif any(k in cn for k in ("egységár", "egysegar", "nettó", "netto", "ár", "ar")) and netto_ar == 0.0:
                        try:
                            netto_ar = float(re.sub(r"[^\d\.,]", "", vs).replace(",", "."))
                        except Exception:
                            pass
                if not megnev:
                    megnev = max(ertekek, key=len)
                kat, anyag, jel, meret, egyseg = _auto_kategorizal(megnev, cikksz)
                talalt_sorok.append({
                    "Cikkszám": cikksz,
                    "Gyártó": "",
                    "Megnevezés": megnev,
                    "Főkategória": kat,
                    "Anyag": anyag,
                    "Jelölés": jel,
                    "Méret": meret,
                    "Mennyiség": menny,
                    "Egység": egyseg,
                    "Nettó beszerzési egységár (Ft)": netto_ar,
                })
            return talalt_sorok
        except Exception:
            pass

    # PDF vagy Fotó (JPG, PNG, WEBP) feldolgozása Gemini AI Vision / Dokumentum-elemzővel
    api_kulcs = os.environ.get("GEMINI_API_KEY", "") or st.session_state.get("gemini_api_key", "")
    if not api_kulcs:
        try:
            if os.path.exists("vallalkozoi_profil.json"):
                vp = json.load(open("vallalkozoi_profil.json", encoding="utf-8"))
                api_kulcs = vp.get("gemini_api_key", "")
        except Exception:
            pass

    if api_kulcs:
        try:
            mime = "application/pdf" if nev.endswith(".pdf") else ("image/png" if nev.endswith(".png") else "image/jpeg")
            b64_adat = base64.b64encode(nyers_bytes).decode("utf-8")
            prompt = (
                "Olvasd ki erről a beszállítói számláról / szállítólevélről az ÖSSZES tételt! "
                "Válaszolj KIZÁRÓLAG érvényes JSON tömbbel, minden tételnél ezekkel a mezőkkel: "
                '[{"cikkszam": "...", "megnevezes": "...", "mennyiseg": 1, "egyseg": "db vagy fm", "netto_egysegar": 0}]. '
                "Csak a tiszta JSON-t add vissza!"
            )
            payload = {
                "contents": [{
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": mime, "data": b64_adat}}
                    ]
                }]
            }
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_kulcs}"
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
            resp = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
            szoveg = resp["candidates"][0]["content"]["parts"][0]["text"]
            m_json = re.search(r'\[.*\]', szoveg, flags=re.DOTALL)
            if m_json:
                elemek = json.loads(m_json.group(0))
                for el in elemek:
                    cikksz = str(el.get("cikkszam", "")).strip()
                    megnev = str(el.get("megnevezes", "")).strip()
                    if not megnev:
                        continue
                    kat, anyag, jel, meret, alap_egys = _auto_kategorizal(megnev, cikksz)
                    egys = str(el.get("egyseg", "")).strip().lower()
                    if egys not in ("db", "fm"):
                        egys = alap_egys
                    talalt_sorok.append({
                        "Cikkszám": cikksz,
                        "Gyártó": str(el.get("gyarto", "")).strip(),
                        "Megnevezés": megnev,
                        "Főkategória": kat,
                        "Anyag": anyag,
                        "Jelölés": jel,
                        "Méret": meret,
                        "Mennyiség": float(el.get("mennyiseg", 1) or 1),
                        "Egység": egys,
                        "Nettó beszerzési egységár (Ft)": float(el.get("netto_egysegar", 0) or 0),
                    })
                return talalt_sorok
        except Exception as e:
            st.warning(f"AI számlaolvasási megjegyzés: {e}")

    # Offline PDF szöveg-visszaesés, ha nincs API kulcs
    if nev.endswith(".pdf"):
        try:
            import pypdf, io
            reader = pypdf.PdfReader(io.BytesIO(nyers_bytes))
            teljes_txt = "\n".join(p.extract_text() or "" for p in reader.pages)
            for sor in teljes_txt.splitlines():
                m = re.search(r'^([A-Za-z0-9\-/]{3,20})?\s*(.{6,80}?)\s+(\d+(?:[,\.]\d+)?)\s*(db|fm|m)\s+(\d[\d\s\.,]*)\s*(?:Ft|HUF)?$', sor.strip(), flags=re.IGNORECASE)
                if m:
                    cikksz = (m.group(1) or "").strip()
                    megnev = m.group(2).strip()
                    menny = float(m.group(3).replace(",", "."))
                    egys = "fm" if m.group(4).lower() in ("fm", "m") else "db"
                    ar = float(re.sub(r"[^\d\.]", "", m.group(5).replace(",", ".")))
                    kat, anyag, jel, meret, _ = _auto_kategorizal(megnev, cikksz)
                    talalt_sorok.append({
                        "Cikkszám": cikksz,
                        "Gyártó": str(el.get("gyarto", "")).strip(),
                        "Megnevezés": megnev,
                        "Főkategória": kat,
                        "Anyag": anyag,
                        "Jelölés": jel,
                        "Méret": meret,
                        "Mennyiség": menny,
                        "Egység": egys,
                        "Nettó beszerzési egységár (Ft)": ar,
                    })
        except Exception:
            pass

    return talalt_sorok

def _raktar_azonnali_felho_es_json_mentes():
    """Minden manualis raktari muvelet utan azonnal szinkronizalja a raktar_keszlet.json-t es a felho DB-t."""
    try:
        conn_s = _db_kapcsolat()
        sorok_s = conn_s.execute(
            "SELECT id, hely, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek, frissitve FROM raktar_tetelek"
        ).fetchall()
        conn_s.close()
        lista_s = []
        for r in sorok_s:
            lista_s.append({
                "id": r[0], "hely": r[1], "cikkszam": r[2], "gyarto": r[3],
                "megnevezes": r[4], "fokategoria": r[5], "anyag": r[6],
                "jeloles": r[7], "meret": r[8], "egyseg": r[9],
                "keszlet": float(r[10] or 0.0), "min_keszlet": float(r[11] or 0.0),
                "beszerzesi_ar": float(r[12] or 0.0), "arres_szazalek": float(r[13] or 25.0),
                "frissitve": r[14] or ""
            })
        with open("raktar_keszlet.json", "w", encoding="utf-8") as jf:
            json.dump(lista_s, jf, ensure_ascii=False, indent=2)
        import kozos_motor as _km_rk
        sb_rk = _km_rk.get_sb()
        if sb_rk is not None:
            _km_rk.raktar_ment(sb_rk, lista_s)
            if os.path.exists(DB_UTVONAL):
                with open(DB_UTVONAL, "rb") as dbf:
                    sb_rk.storage.from_(_km_rk.BUCKET_NEV).upload(
                        "rendszer/epuletgepeszet_raktar.db",
                        dbf.read(),
                        {"content-type": "application/octet-stream", "x-upsert": "true"}
                    )
    except Exception:
        pass

def _egy_raktar_nezet(hely: str, cimke: str, beall: dict):
    """Webshop-szintű szűrőkkel, riasztásokkal és Excel-szerűen szerkeszthető táblázattal ellátott raktárnézet."""
    conn = _db_kapcsolat()

    # 1. Automatikus készletfogyás-riasztás (minimum alatti tételek)
    alacsony = conn.execute(
        "SELECT id, cikkszam, megnevezes, anyag, meret, keszlet, min_keszlet, egyseg FROM raktar_tetelek WHERE hely = ? AND min_keszlet > 0 AND keszlet <= min_keszlet ORDER BY keszlet ASC",
        (hely,)
    ).fetchall()

    if alacsony:
        with st.expander(f"🚨 KÉSZLETFOGYÁS RIASZTÁS ({cimke}): {len(alacsony)} db tétel a minimum érték alatt!", expanded=True):
            for a in alacsony[:15]:
                ikon = "🔴 ELFOGYOTT" if float(a[5]) <= 0 else "🟠 MINIMUM ALATT"
                st.markdown(f"- **{ikon}:** `[{a[1] or '-'}]` **{a[2]}** ({a[3]}, {a[4]}) — Jelenlegi: **{a[5]:g} {a[7]}** | Minimum: **{a[6]:g} {a[7]}**")
            if len(alacsony) > 15:
                st.caption(f"...és további {len(alacsony) - 15} tétel a minimum érték alatt.")
            csv_sorok = ["Cikkszam;Megnevezes;Anyag;Meret;Jelenlegi_keszlet;Minimum_keszlet;Egyseg;Rendelendo_mennyiseg"]
            for a in alacsony:
                hiany = max(1.0, float(a[6]) - float(a[5]) + float(a[6]))
                csv_sorok.append(f"{a[1]};{a[2]};{a[3]};{a[4]};{a[5]:g};{a[6]:g};{a[7]};{hiany:g}")
            st.download_button(
                f"📥 Beszerzendő hiánylista letöltése ({len(alacsony)} tétel, CSV/Excel)",
                data="\n".join(csv_sorok).encode("utf-8-sig"),
                file_name=f"Hianylista_{hely}_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                key=f"dl_hiany_{hely}"
            )

    # 2. Webshop-szintű többszintű szűrőpanel + tételes keresősáv
    f1, f2, f3, f4, f5 = st.columns([1.3, 1.2, 0.9, 1.2, 2.0])
    val_kat = f1.selectbox("Főkategória:", FOKATEGORIAK, key=f"f_kat_{hely}")
    val_anyag = f2.selectbox("Anyagösszetétel:", ANYAGOK, key=f"f_any_{hely}")
    val_jel = f3.selectbox("Jelölés (BB/KB):", JELOLESEK, key=f"f_jel_{hely}")
    keres_gyarto = f4.text_input(
        "🏭 Gyártó kereső:",
        placeholder="pl. Viega, Herz, Geberit...",
        key=f"f_gyarto_{hely}"
    ).strip()
    keres_txt = f5.text_input(
        "🔍 Tételes keresés (név, cikkszám, méret, anyag, BB/KB):",
        placeholder="pl. 20x2, BB 1/2, PPR könyök...",
        key=f"f_keres_{hely}"
    ).strip()

    csak_alacsony = st.checkbox("⚠️ Csak a minimum készlet alatti tételek mutatása", key=f"f_csak_alacs_{hely}")

    sql = "SELECT id, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek FROM raktar_tetelek WHERE hely = ?"
    params = [hely]
    if val_kat != "Összes":
        sql += " AND fokategoria = ?"
        params.append(val_kat)
    if val_anyag != "Összes":
        sql += " AND anyag = ?"
        params.append(val_anyag)
    if val_jel != "Összes":
        sql += " AND jeloles = ?"
        params.append(val_jel)
    if csak_alacsony:
        sql += " AND min_keszlet > 0 AND keszlet <= min_keszlet"
    if keres_gyarto:
        sql += " AND gyarto LIKE ?"
        params.append(f"%{keres_gyarto}%")
    if keres_txt:
        for szo in keres_txt.split():
            sql += " AND (cikkszam LIKE ? OR megnevezes LIKE ? OR anyag LIKE ? OR jeloles LIKE ? OR meret LIKE ?)"
            minta = f"%{szo}%"
            params.extend([minta, minta, minta, minta, minta])

    ossz_db = conn.execute(sql.replace("SELECT id, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek", "SELECT COUNT(*)"), params).fetchone()[0]
    sql += " ORDER BY fokategoria ASC, anyag ASC, megnevezes ASC LIMIT 1000"
    sorok = conn.execute(sql, params).fetchall()

    # 3. Új egyedi tétel gyors felvétele ebbe a raktárba
    with st.expander(f"➕ Új tétel felvétele ({cimke})", expanded=False):
        u1, u_gy, u2, u3, u4 = st.columns([1.0, 1.1, 2.0, 1.2, 1.2])
        uj_cikksz = u1.text_input("Cikkszám:", key=f"uj_cs_{hely}")
        uj_gyarto = u_gy.text_input("Gyártó:", placeholder="pl. Viega / Herz", key=f"uj_gy_{hely}")
        uj_nev = u2.text_input("Megnevezés *:", placeholder="pl. Sárgaréz közcsavar BB 1/2\"", key=f"uj_nev_{hely}")
        uj_kat = u3.selectbox("Főkategória:", FOKATEGORIAK[1:], index=FOKATEGORIAK[1:].index(val_kat) if val_kat in FOKATEGORIAK[1:] else 0, key=f"uj_kat_{hely}")
        uj_anyag = u4.selectbox("Anyag:", ANYAGOK[1:], index=ANYAGOK[1:].index(val_anyag) if val_anyag in ANYAGOK[1:] else 0, key=f"uj_any_{hely}")

        u5, u6, u7, u8, u9, u10 = st.columns([1.0, 1.0, 0.9, 1.0, 1.0, 1.1])
        uj_jel = u5.selectbox("Jelölés:", JELOLESEK[1:], key=f"uj_jel_{hely}")
        uj_meret = u6.text_input("Méret:", placeholder="pl. 20x2 / 1/2\"", key=f"uj_mer_{hely}")
        uj_egys = u7.selectbox("Egység:", ["db", "fm"], key=f"uj_egy_{hely}")
        uj_keszl = u8.number_input("Készlet:", min_value=0.0, value=10.0, step=1.0, key=f"uj_kesz_{hely}")
        uj_min = u9.number_input("Min. riasztás:", min_value=0.0, value=5.0, step=1.0, key=f"uj_min_{hely}")
        uj_ar = u10.number_input("Besz. nettó ár (Ft):", min_value=0.0, value=0.0, step=100.0, key=f"uj_ar_{hely}")

        if st.button("✅ Tétel hozzáadása a táblázathoz", key=f"uj_ment_{hely}", type="primary"):
            if not uj_nev.strip():
                st.error("A megnevezés megadása kötelező!")
            else:
                conn.execute("""
                    INSERT INTO raktar_tetelek (hely, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek, frissitve)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (hely, uj_cikksz.strip(), uj_gyarto.strip(), uj_nev.strip(), uj_kat, uj_anyag, uj_jel, uj_meret.strip(), uj_egys, uj_keszl, uj_min, uj_ar, float(beall.get("alapertelmezett_arres_szazalek", 25.0)), datetime.now().strftime("%Y.%m.%d %H:%M")))
                conn.commit()
                conn.close()
                _raktar_azonnali_felho_es_json_mentes()
                st.success("✅ Új tétel rögzítve!")
                st.rerun()

    # 4. Excel-szerűen szerkeszthető, görgethető táblázat
    if not sorok:
        st.info("Nincs a szűrésnek megfelelő tétel. Használd a '📦 Katalógus Generátor & Import' lapfület a szabványos épületgépészeti méretsor betöltéséhez, vagy vegyél fel új tételt!")
    else:
        import raktar_tomeg_muveletek as _rtm
        st.caption(f"Találatok száma: **{ossz_db} tétel**")
        _mind_kijelolve, _ed_key, _torol_gomb = _rtm.render_tomeg_kijeloles_es_torles(
            hely, cimke, sorok, conn, _raktar_azonnali_felho_es_json_mentes
        )
        tabla_adat = []
        for r in sorok:
            besz_ar = float(r[11] or 0)
            arres_sz = float(r[12] if r[12] is not None else beall.get("alapertelmezett_arres_szazalek", 25.0))
            eladasi_ar = round(besz_ar * (1.0 + arres_sz / 100.0))
            allapot = "🔴 HIÁNY" if (float(r[10] or 0) > 0 and float(r[9] or 0) <= float(r[10] or 0)) else "🟢 OK"
            tabla_adat.append({
                "Állapot": allapot,
                "Cikkszám": str(r[1] or ""),
                "Gyártó": str(r[2] or ""),
                "Megnevezés": str(r[3] or ""),
                "Főkategória": str(r[4] or "Idomok"),
                "Anyag": str(r[5] or "Réz"),
                "Jelölés": str(r[6] or "Egyéb"),
                "Méret": str(r[7] or ""),
                "Egység": str(r[8] or "db"),
                "Raktárkészlet": float(r[9] or 0.0),
                "Min. készlet": float(r[10] or 0.0),
                "Besz. ár (Ft)": besz_ar,
                "Árrés (%)": arres_sz,
                "Eladási ár (Ft)": eladasi_ar,
                "Törlés": _mind_kijelolve,
            })

        szerk = st.data_editor(
            tabla_adat,
            key=_ed_key,
            height=480,
            use_container_width=True,
            hide_index=True,
            disabled=["Állapot", "Eladási ár (Ft)"],
            column_config={
                "Állapot": st.column_config.TextColumn("Állapot", width="small"),
                "Cikkszám": st.column_config.TextColumn("Cikkszám", width="small"),
                "Gyártó": st.column_config.TextColumn("Gyártó", width="small"),
                "Megnevezés": st.column_config.TextColumn("Megnevezés", width="large"),
                "Főkategória": st.column_config.SelectboxColumn("Főkategória", options=FOKATEGORIAK[1:], width="medium"),
                "Anyag": st.column_config.SelectboxColumn("Anyag", options=ANYAGOK[1:], width="small"),
                "Jelölés": st.column_config.SelectboxColumn("Jelölés", options=JELOLESEK[1:], width="small"),
                "Méret": st.column_config.TextColumn("Méret", width="small"),
                "Egység": st.column_config.SelectboxColumn("Egység", options=["db", "fm"], width="small"),
                "Raktárkészlet": st.column_config.NumberColumn("Készlet", min_value=0.0, step=1.0, width="small"),
                "Min. készlet": st.column_config.NumberColumn("Min. készlet", min_value=0.0, step=1.0, width="small"),
                "Besz. ár (Ft)": st.column_config.NumberColumn("Besz. ár (Ft)", min_value=0.0, step=10.0, width="small"),
                "Árrés (%)": st.column_config.NumberColumn("Árrés (%)", min_value=0.0, max_value=500.0, step=1.0, width="small"),
                "Eladási ár (Ft)": st.column_config.NumberColumn("Eladási ár (Ft)", width="small"),
                "Törlés": st.column_config.CheckboxColumn("Törlés", width="small"),
            }
        )

        if _torol_gomb:
            _rtm.vegrehajt_kijeloltek_torlese(cimke, sorok, szerk, conn, _raktar_azonnali_felho_es_json_mentes, hely)

        if st.button(f"💾 {cimke} módosításainak mentése / törlése", key=f"ment_btn_{hely}", type="primary", use_container_width=True):
            most = datetime.now().strftime("%Y.%m.%d %H:%M")
            for idx_s, s_sor in enumerate(szerk):
                rec_id = sorok[idx_s][0]
                if s_sor.get("Törlés"):
                    conn.execute("DELETE FROM raktar_tetelek WHERE id = ?", (rec_id,))
                else:
                    conn.execute("""
                        UPDATE raktar_tetelek
                        SET cikkszam=?, gyarto=?, megnevezes=?, fokategoria=?, anyag=?, jeloles=?, meret=?, egyseg=?, keszlet=?, min_keszlet=?, beszerzesi_ar=?, arres_szazalek=?, frissitve=?
                        WHERE id=?
                    """, (
                        str(s_sor.get("Cikkszám", "")).strip(),
                        str(s_sor.get("Gyártó", "")).strip(),
                        str(s_sor.get("Megnevezés", "")).strip(),
                        str(s_sor.get("Főkategória", "Idomok")).strip(),
                        str(s_sor.get("Anyag", "Réz")).strip(),
                        str(s_sor.get("Jelölés", "Egyéb")).strip(),
                        str(s_sor.get("Méret", "")).strip(),
                        str(s_sor.get("Egység", "db")).strip(),
                        float(s_sor.get("Raktárkészlet", 0.0) or 0.0),
                        float(s_sor.get("Min. készlet", 0.0) or 0.0),
                        float(s_sor.get("Besz. ár (Ft)", 0.0) or 0.0),
                        float(s_sor.get("Árrés (%)", 25.0) or 25.0),
                        most,
                        rec_id,
                    ))
            conn.commit()
            conn.close()
            _raktar_azonnali_felho_es_json_mentes()
            st.success(f"✅ {cimke} változásai sikeresen elmentve!")
            st.rerun()

    conn.close()


def raktar_es_szervizauto_oldal():
    """Fő raktárkészlet-kezelő felület külön Szervizautó és Központi Raktár lapfülekkel."""
    beall = _beallitasok_betolt()

    with st.expander("⚙️ Globális Raktári Árrés és Alapértelmezett Riasztási Beállítások", expanded=False):
        b1, b2, b3, b4 = st.columns(4)
        uj_arres = b1.number_input("Alapértelmezett raktári árrés (%):", min_value=0.0, max_value=500.0, value=float(beall.get("alapertelmezett_arres_szazalek", 25.0)), step=1.0, key="rak_glob_arres")
        uj_min_db = b2.number_input("Alap min. készlet (db):", min_value=0.0, value=float(beall.get("alapertelmezett_min_db", 5.0)), step=1.0, key="rak_glob_mindb")
        uj_min_fm = b3.number_input("Alap min. készlet (fm):", min_value=0.0, value=float(beall.get("alapertelmezett_min_fm", 10.0)), step=1.0, key="rak_glob_minfm")
        if b4.button("💾 Alkalmazás", key="rak_glob_ment", use_container_width=True):
            beall["alapertelmezett_arres_szazalek"] = uj_arres
            beall["alapertelmezett_min_db"] = uj_min_db
            beall["alapertelmezett_min_fm"] = uj_min_fm
            _beallitasok_ment(beall)
            conn = _db_kapcsolat()
            conn.execute("UPDATE raktar_tetelek SET arres_szazalek = ?", (uj_arres,))
            conn.commit()
            conn.close()
            _raktar_azonnali_felho_es_json_mentes()
            st.success("✅ Globális árrés minden raktári tételre alkalmazva!")
            st.rerun()

    lap_auto, lap_raktar, lap_attarol, lap_ajanlat_levon, lap_szamla, lap_kat = st.tabs([
        "🚐 Szervizautó Készlet",
        "🏭 Központi Raktárkészlet",
        "🔄 Áttárolás (Raktár ➡️ Szervizautó)",
        "📋 Árajánlat Készletlevonás",
        "🧾 Tételes Számla Bevételező",
        "📦 Katalógus Generátor"
    ])

    with lap_auto:
        import flotta_raktar_hid as _frh_auto
        _kiv_auto_1 = _frh_auto.aktiv_szervizauto_valaszto("rk_lap_auto", raktar_szerkesztes=True)
        _egy_raktar_nezet(_kiv_auto_1["hely_kod"], f"Szervizautó Készlet — {_kiv_auto_1['megnevezes']} [{_kiv_auto_1['rendszam']}]", beall)

    with lap_raktar:
        _egy_raktar_nezet("kozponti_raktar", "Központi Raktárkészlet", beall)

    with lap_attarol:
        import flotta_raktar_hid as _frh_att
        _kiv_auto_2 = _frh_att.aktiv_szervizauto_valaszto("rk_lap_attarol")
        _akt_auto_hely = _kiv_auto_2["hely_kod"]
        _akt_auto_nev = f"{_kiv_auto_2['megnevezes']} [{_kiv_auto_2['rendszam']}]"
        st.subheader(f"🔄 Készletmozgatás & Áttárolás (Központi Raktár ↔ {_akt_auto_nev})")
        conn_at = _db_kapcsolat()

        # A) 1 kattintásos reggeli feltöltés a kiválasztott Szervizautó minimum alatti tételeihez
        auto_hiany = conn_at.execute("""
            SELECT a.id, a.cikkszam, a.gyarto, a.megnevezes, a.fokategoria, a.anyag, a.jeloles, a.meret, a.egyseg,
                   a.keszlet, a.min_keszlet, a.beszerzesi_ar, a.arres_szazalek,
                   r.id AS r_id, r.keszlet AS r_keszlet
            FROM raktar_tetelek a
            JOIN raktar_tetelek r ON r.hely = 'kozponti_raktar'
              AND ((a.cikkszam != '' AND a.cikkszam = r.cikkszam) OR LOWER(a.megnevezes) = LOWER(r.megnevezes))
            WHERE a.hely = ? AND a.min_keszlet > 0 AND a.keszlet < a.min_keszlet AND r.keszlet > 0
        """, (_akt_auto_hely,)).fetchall()

        with st.container():
            st.markdown("#### ⚡ 1 kattintásos Reggeli Szervizautó Feltöltés (Hiánylista alapján)")
            if not auto_hiany:
                st.info("Jelenleg nincs olyan minimum alatti tétel a Szervizautóban, amelyből a Központi Raktárban elérhető készlet van.")
            else:
                st.warning(f"🚐 **{len(auto_hiany)} tétel** tölthető fel azonnal a Központi Raktárból a Szervizautó minimum készletszintjére:")
                for h in auto_hiany[:12]:
                    szukseges = max(0.0, float(h[10]) - float(h[9]))
                    atviheto = min(szukseges, float(h[14]))
                    st.markdown(f"- `{h[1] or '-'}` **{h[3]}** ({h[7]}): Autóban **{h[9]:g} {h[8]}** (Min: {h[10]:g}) | Raktárban: **{h[14]:g} {h[8]}** ➡️ Áttárolható: **{atviheto:g} {h[8]}**")
                if st.button("🚀 Összes hiányzó tétel azonnali áttárolása (Központi Raktár ➡️ Szervizautó)", key="attarol_auto_mind", type="primary", use_container_width=True):
                    most = datetime.now().strftime("%Y.%m.%d %H:%M")
                    db_mozg = 0
                    for h in auto_hiany:
                        szukseges = max(0.0, float(h[10]) - float(h[9]))
                        atviheto = min(szukseges, float(h[14]))
                        if atviheto > 0:
                            conn_at.execute("UPDATE raktar_tetelek SET keszlet = keszlet - ?, frissitve = ? WHERE id = ?", (atviheto, most, h[13]))
                            conn_at.execute("UPDATE raktar_tetelek SET keszlet = keszlet + ?, frissitve = ? WHERE id = ?", (atviheto, most, h[0]))
                            conn_at.execute("INSERT INTO raktar_mozgas_naplo (datum, hely, cikkszam, megnevezes, valtozas, egyseg, dokumentum_sorszam) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                            (most, "attarolas_rak_auto", h[1], h[3], atviheto, h[8], "REGGELI_FELTOLTES"))
                            db_mozg += 1
                    conn_at.commit()
                    conn_at.close()
                    st.success(f"✅ Kész! {db_mozg} tétel sikeresen átvezetve a Központi Raktárból a Szervizautóba!")
                    st.rerun()

        st.divider()
        st.markdown("#### 📦 Egyedi tétel áttárolása két készlet között")
        irany = st.radio(
            "Áttárolás iránya:",
            ["🏭 Központi Raktár ➡️ 🚐 Szervizautó", "🚐 Szervizautó ➡️ 🏭 Központi Raktár"],
            horizontal=True,
            key="attarol_irany"
        )
        forras_kod = "kozponti_raktar" if irany.startswith("🏭") else _akt_auto_hely
        cel_kod = _akt_auto_hely if forras_kod == "kozponti_raktar" else "kozponti_raktar"

        at1, at2, at3 = st.columns([1.2, 1.8, 2.5])
        at_gyarto = at1.text_input("Gyártó szűrő:", key="at_gyarto").strip()
        at_keres = at2.text_input("Keresés név, cikkszám, méret, BB/KB:", key="at_keres").strip()

        sql_at = "SELECT id, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek FROM raktar_tetelek WHERE hely = ? AND keszlet > 0"
        p_at = [forras_kod]
        if at_gyarto:
            sql_at += " AND gyarto LIKE ?"
            p_at.append(f"%{at_gyarto}%")
        if at_keres:
            for szo in at_keres.split():
                sql_at += " AND (cikkszam LIKE ? OR megnevezes LIKE ? OR anyag LIKE ? OR jeloles LIKE ? OR meret LIKE ?)"
                m = f"%{szo}%"
                p_at.extend([m, m, m, m, m])
        sql_at += " ORDER BY megnevezes ASC LIMIT 120"
        forras_tetelek = conn_at.execute(sql_at, p_at).fetchall()

        if not forras_tetelek:
            at3.info("Nincs elérhető (>0) készletű tétel a forrás helyen.")
        else:
            opciok_at = [
                f"[{r[1] or '-'}] {r[2] + ' - ' if r[2] else ''}{r[3]} ({r[7]}) — Elérhető: {r[9]:g} {r[8]}"
                for r in forras_tetelek
            ]
            kiv_at_i = at3.selectbox("Áttárolandó tétel:", range(len(opciok_at)), format_func=lambda i: opciok_at[i], key="at_sel")
            kiv_at = forras_tetelek[kiv_at_i]

            m_at1, m_at2 = st.columns([1.2, 2.5])
            at_menny = m_at1.number_input(
                f"Átviendő mennyiség ({kiv_at[8]}):",
                min_value=0.1,
                max_value=float(kiv_at[9]),
                value=min(1.0, float(kiv_at[9])),
                step=1.0,
                key="at_menny"
            )
            if m_at2.button("🔄 Áttárolás végrehajtása", key="at_vegrehajt", type="primary"):
                most = datetime.now().strftime("%Y.%m.%d %H:%M")
                conn_at.execute("UPDATE raktar_tetelek SET keszlet = keszlet - ?, frissitve = ? WHERE id = ?", (float(at_menny), most, kiv_at[0]))
                cel_sor = None
                if kiv_at[1]:
                    cel_sor = conn_at.execute("SELECT id FROM raktar_tetelek WHERE hely = ? AND cikkszam = ?", (cel_kod, kiv_at[1])).fetchone()
                if not cel_sor:
                    cel_sor = conn_at.execute("SELECT id FROM raktar_tetelek WHERE hely = ? AND LOWER(megnevezes) = LOWER(?)", (cel_kod, kiv_at[3])).fetchone()

                if cel_sor:
                    conn_at.execute("UPDATE raktar_tetelek SET keszlet = keszlet + ?, frissitve = ? WHERE id = ?", (float(at_menny), most, cel_sor[0]))
                else:
                    conn_at.execute("""
                        INSERT INTO raktar_tetelek (hely, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek, frissitve)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (cel_kod, kiv_at[1], kiv_at[2], kiv_at[3], kiv_at[4], kiv_at[5], kiv_at[6], kiv_at[7], kiv_at[8], float(at_menny), float(kiv_at[10]), float(kiv_at[11]), float(kiv_at[12]), most))

                conn_at.execute("INSERT INTO raktar_mozgas_naplo (datum, hely, cikkszam, megnevezes, valtozas, egyseg, dokumentum_sorszam) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (most, f"{forras_kod}->{cel_kod}", kiv_at[1], kiv_at[3], float(at_menny), kiv_at[8], "ATTAROLAS"))
                conn_at.commit()
                conn_at.close()
                st.success(f"✅ {kiv_at[3]} ({at_menny:g} {kiv_at[8]}) sikeresen áttárolva ({irany})!")
                st.rerun()
        conn_at.close()

    with lap_ajanlat_levon:
        st.subheader("📋 Tételes Árajánlat / Projekt konvertálása és készletlevonás")
        st.caption("Válassz ki egy elfogadott vagy lezárt Tételes Árajánlatot / Projektet! A rendszer megkeresi a tételekhez tartozó Szervizautó vagy Központi Raktár készletet, és egy lépésben levonja a felhasznált anyagokat.")
        try:
            import kozos_motor as _km_rk
            csomagok = _km_rk.csomagok_betolt(_km_rk.get_sb())
        except Exception:
            csomagok = []

        projektek = [c for c in csomagok if isinstance(c, dict) and "SZTORNÓ" not in str(c.get("statusz", "")).upper()]
        if not projektek:
            st.info("Még nincs mentett Tételes Árajánlat vagy Projekt az adatbázisban.")
        else:
            p_opciok = [
                f"{p.get('sorszam', '-')} — {p.get('ugyfel', {}).get('nev', 'Ismeretlen ügyfél')} ({p.get('dok_tipus', '')} | {p.get('datum', '')} | Státusz: {p.get('statusz', '')})"
                for p in projektek
            ]
            kiv_p_idx = st.selectbox("Válassz projektet / árajánlatot:", range(len(p_opciok)), format_func=lambda i: p_opciok[i], key="aj_levon_sel")
            kiv_proj = projektek[kiv_p_idx]

            # Összegyűjtjük a projektben szereplő összes tételt
            proj_tetelek = list(kiv_proj.get("tetelek", []) or [])
            if not proj_tetelek:
                for d_elem in kiv_proj.get("dokumentumok", []) or []:
                    if isinstance(d_elem, dict) and d_elem.get("tetelek"):
                        proj_tetelek.extend(d_elem.get("tetelek", []))

            if not proj_tetelek:
                st.warning("A kiválasztott dokumentumban nem található tételes anyaglista.")
            else:
                alap_forras = st.radio("Alapértelmezett levonási készlet:", ["🚐 Szervizautó", "🏭 Központi Raktár"], horizontal=True, key="aj_levon_hely")
                forras_kod_aj = "szervizauto" if "Szervizautó" in alap_forras else "kozponti_raktar"

                conn_aj = _db_kapcsolat()
                osszes_raktar = conn_aj.execute(
                    "SELECT id, hely, cikkszam, gyarto, megnevezes, meret, egyseg, keszlet FROM raktar_tetelek WHERE hely = ? ORDER BY megnevezes ASC",
                    (forras_kod_aj,)
                ).fetchall()
                conn_aj.close()

                parositott_tabla = []
                raktar_nev_lista = ["(Nincs megfeleltetve — kihagyás)"] + [
                    f"#{r[0]} | [{r[2] or '-'}] {r[3] + ' ' if r[3] else ''}{r[4]} ({r[5]}) [Készlet: {r[7]:g} {r[6]}]"
                    for r in osszes_raktar
                ]

                for pt in proj_tetelek:
                    pt_nev = str(pt.get("Megnevezés") or pt.get("megnevezes") or "").strip()
                    pt_menny = float(pt.get("Mennyiség") or pt.get("mennyiseg") or 0.0)
                    pt_egys = str(pt.get("Egység") or pt.get("egyseg") or "db").strip()
                    if not pt_nev or pt_menny <= 0:
                        continue

                    legjobb_idx = 0
                    legjobb_pont = 0
                    szavak = [sz.lower() for sz in re.split(r"[\s(),;/]+", pt_nev) if len(sz) >= 2]
                    for idx_r, r in enumerate(osszes_raktar, start=1):
                        cel_s = f"{r[2]} {r[3]} {r[4]} {r[5]}".lower()
                        pont = sum(2 if sz in cel_s else 0 for sz in szavak)
                        if r[2] and r[2].lower() in pt_nev.lower():
                            pont += 10
                        if pont > legjobb_pont:
                            legjobb_pont = pont
                            legjobb_idx = idx_r

                    parositott_tabla.append({
                        "Levonjuk?": legjobb_idx > 0 and legjobb_pont >= 4,
                        "Árajánlat tétel": pt_nev,
                        "Levonandó mennyiség": pt_menny,
                        "Egység": pt_egys,
                        "Megfeleltetett raktári tétel": raktar_nev_lista[legjobb_idx] if legjobb_pont >= 4 else raktar_nev_lista[0],
                    })
                st.caption("Ellenőrizd a megfeleltetett tételeket (ha valamelyik munkadíj, vedd ki a pipát a 'Levonjuk?' oszlopból!):")
                szerk_par = st.data_editor(
                    parositott_tabla,
                    key=f"aj_levon_editor_{kiv_p_idx}",
                    height=360,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Levonjuk?": st.column_config.CheckboxColumn("Levonjuk?", width="small"),
                        "Árajánlat tétel": st.column_config.TextColumn("Árajánlat tétel", width="large"),
                        "Levonandó mennyiség": st.column_config.NumberColumn("Mennyiség", min_value=0.0, step=1.0, width="small"),
                        "Egység": st.column_config.TextColumn("Egység", width="small"),
                        "Megfeleltetett raktári tétel": st.column_config.SelectboxColumn("Raktári tétel", options=raktar_nev_lista, width="large"),
                    }
                )

                lezar_statusz = st.checkbox("✅ Levonás után a projekt státuszát állítsuk át 'BEÉPÍTVE / LEZÁRVA' állapotra", value=True, key="aj_levon_lezar")

                if st.button("📉 Kiválasztott anyagok levonása a raktárkészletből", key="aj_levon_futtat", type="primary", use_container_width=True):
                    conn_exec = _db_kapcsolat()
                    most = datetime.now().strftime("%Y.%m.%d %H:%M")
                    levont_db = 0
                    for sor in szerk_par:
                        if not sor.get("Levonjuk?"):
                            continue
                        cel_txt = str(sor.get("Megfeleltetett raktári tétel", ""))
                        m_id = re.match(r"^#(\d+)\s*\|", cel_txt)
                        menny_l = float(sor.get("Levonandó mennyiség", 0.0) or 0.0)
                        if m_id and menny_l > 0:
                            rid = int(m_id.group(1))
                            r_info = conn_exec.execute("SELECT cikkszam, megnevezes, egyseg, keszlet FROM raktar_tetelek WHERE id = ?", (rid,)).fetchone()
                            if r_info:
                                uj_k = max(0.0, float(r_info[3] or 0.0) - menny_l)
                                conn_exec.execute("UPDATE raktar_tetelek SET keszlet = ?, frissitve = ? WHERE id = ?", (uj_k, most, rid))
                                conn_exec.execute(
                                    "INSERT INTO raktar_mozgas_naplo (datum, hely, cikkszam, megnevezes, valtozas, egyseg, dokumentum_sorszam) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                    (most, forras_kod_aj, r_info[0], r_info[1], -menny_l, r_info[2], str(kiv_proj.get("sorszam", "")))
                                )
                                levont_db += 1
                    conn_exec.commit()
                    conn_exec.close()

                    if lezar_statusz and levont_db > 0:
                        try:
                            kiv_proj["statusz"] = "BEÉPÍTVE / LEZÁRVA"
                            _km_rk.csomag_hozzaad_vagy_frissit(_km_rk.get_sb(), kiv_proj)
                        except Exception:
                            pass

                    st.success(f"✅ Kész! {levont_db} tétel mennyisége levonva a(z) {alap_forras} készletből!")
                    st.rerun()

    with lap_szamla:
        st.subheader("🧾 Beszállítói tételes számla beolvasása és bevételezése")
        st.caption("Tölts fel egy tételes számlát vagy szállítólevelet (PDF, Excel .xlsx/.csv, vagy akár mobiltelefonnal lefotózott papírszámla JPG/PNG képét). A rendszer beazonosítja a cikkszámot, megnevezést, anyagot, méretet és árat!")
        sz_fajl = st.file_uploader("Tallózd be a számlát (PDF, XLSX, CSV, JPG, PNG, WEBP):", type=["pdf", "xlsx", "xls", "csv", "jpg", "jpeg", "png", "webp"], key="szamla_uploader")
        if sz_fajl is not None:
            if st.button("🔍 Számla tételeinek kiolvasása és beazonosítása", key="szamla_elemzes_btn", type="primary"):
                with st.spinner("Tételek kiolvasása, anyag és méret azonosítása folyamatban..."):
                    st.session_state["beolvasott_szamla_tetelek"] = _szamla_feldolgozo_ai_vagy_fajl(sz_fajl)

        tetelek_elonezet = st.session_state.get("beolvasott_szamla_tetelek", [])
        if tetelek_elonezet:
            st.success(f"✅ {len(tetelek_elonezet)} tétel beazonosítva! Ellenőrizd vagy módosítsd a cellákat bevételezés előtt:")
            szerk_szamla = st.data_editor(
                tetelek_elonezet,
                key="szamla_bevetel_editor",
                height=360,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Főkategória": st.column_config.SelectboxColumn("Főkategória", options=FOKATEGORIAK[1:]),
                    "Anyag": st.column_config.SelectboxColumn("Anyag", options=ANYAGOK[1:]),
                    "Jelölés": st.column_config.SelectboxColumn("Jelölés", options=JELOLESEK[1:]),
                    "Egység": st.column_config.SelectboxColumn("Egység", options=["db", "fm"]),
                }
            )
            cel_hely_nev = st.radio("Hová vételezzük be a tételeket?", ["🚐 Szervizautó Készlet", "🏭 Központi Raktárkészlet"], horizontal=True, key="szamla_cel_hely")
            cel_kod = "szervizauto" if "Szervizautó" in cel_hely_nev else "kozponti_raktar"

            if st.button("📥 Beazonosított tételek bevételezése a raktárkészletbe", key="szamla_vegl_bevetel", type="primary", use_container_width=True):
                conn = _db_kapcsolat()
                most = datetime.now().strftime("%Y.%m.%d %H:%M")
                arres_al = float(beall.get("alapertelmezett_arres_szazalek", 25.0))
                for s in szerk_szamla:
                    cikksz = str(s.get("Cikkszám", "")).strip()
                    gyarto_s = str(s.get("Gyártó", "")).strip()
                    megnev = str(s.get("Megnevezés", "")).strip()
                    if not megnev:
                        continue
                    kat = str(s.get("Főkategória", "Idomok")).strip()
                    anyag = str(s.get("Anyag", "Réz")).strip()
                    jel = str(s.get("Jelölés", "Egyéb")).strip()
                    meret = str(s.get("Méret", "")).strip()
                    egys = str(s.get("Egység", "db")).strip()
                    menny = float(s.get("Mennyiség", 0.0) or 0.0)
                    ar = float(s.get("Nettó beszerzési egységár (Ft)", 0.0) or 0.0)
                    min_k = float(beall.get("alapertelmezett_min_fm", 10.0) if egys == "fm" else beall.get("alapertelmezett_min_db", 5.0))

                    meglevo = None
                    if cikksz:
                        meglevo = conn.execute("SELECT id, keszlet FROM raktar_tetelek WHERE hely = ? AND cikkszam = ?", (cel_kod, cikksz)).fetchone()
                    if not meglevo:
                        meglevo = conn.execute("SELECT id, keszlet FROM raktar_tetelek WHERE hely = ? AND LOWER(megnevezes) = LOWER(?)", (cel_kod, megnev)).fetchone()

                    if meglevo:
                        uj_kesz = float(meglevo[1] or 0.0) + menny
                        conn.execute(
                            "UPDATE raktar_tetelek SET keszlet = ?, beszerzesi_ar = CASE WHEN ? > 0 THEN ? ELSE beszerzesi_ar END, frissitve = ? WHERE id = ?",
                            (uj_kesz, ar, ar, most, meglevo[0])
                        )
                    else:
                        conn.execute("""
                            INSERT INTO raktar_tetelek (hely, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek, frissitve)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (cel_kod, cikksz, gyarto_s, megnev, kat, anyag, jel, meret, egys, menny, min_k, ar, arres_al, most))
                conn.commit()
                conn.close()
                _raktar_azonnali_felho_es_json_mentes()
                st.session_state["beolvasott_szamla_tetelek"] = []
                st.success(f"✅ {len(szerk_szamla)} tétel sikeresen bevételezve ({cel_hely_nev})!")
                st.rerun()

    with lap_kat:
        st.markdown("""<style>
        div[data-testid="stTabs"] button p { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
        div[data-testid="stButton"] > button[kind="secondary"] p { color: #0B2545 !important; -webkit-text-fill-color: #0B2545 !important; font-weight: 800 !important; }
        </style>""", unsafe_allow_html=True)
        st.subheader("📦 Szabványos Épületgépészeti Katalógus Generálása")
        st.caption("Egyetlen kattintással feltöltheted a teljes szabványos épületgépészeti alapanyag-mátrixot (PVC, KG-PVC, PP, PPR, Réz, PEX/AL/PEX, Inox, KPE csövek, összes BB/KB/KK/Press idom, közcsavarok, karmantyúk, golyóscsapok, nyomáscsökkentők, szigetelők és rögzítők teljes méretsorral).")
        if st.session_state.get("kat_gen_uzenet"):
            st.success(st.session_state.pop("kat_gen_uzenet"))
        g1, g2 = st.columns(2)
        if g1.button("🚐 Szabványos katalógus betöltése -> Szervizautóba", key="gen_kat_auto", use_container_width=True):
            db_uj = szabvanyos_katalogus_generalasa("szervizauto", float(beall.get("alapertelmezett_arres_szazalek", 25.0)))
            st.session_state["kat_gen_uzenet"] = f"✅ Kész! {db_uj} db új szabványos épületgépészeti tétel bekerült a '🚐 Szervizautó Készlet' lapfülre (ha 0 volt, már mind szerepel benne)!"
            st.rerun()
        if g2.button("🏭 Szabványos katalógus betöltése -> Központi Raktárba", key="gen_kat_rak", use_container_width=True):
            db_uj = szabvanyos_katalogus_generalasa("kozponti_raktar", float(beall.get("alapertelmezett_arres_szazalek", 25.0)))
            st.session_state["kat_gen_uzenet"] = f"✅ Kész! {db_uj} db új szabványos épületgépészeti tétel bekerült a '🏭 Központi Raktárkészlet' lapfülre (ha 0 volt, már mind szerepel benne)!"
            st.rerun()


def anyag_valaszto_es_levonas(dok_sorszam: str, state_key: str = "kiv_raktar_anyagok") -> list:
    """Kivitelezési varázslók (Munkalap, Teljesítési igazolás, SOS — NEM Árajánlat!) számára tételes raktári anyagválasztó."""
    conn = _db_kapcsolat()
    if state_key not in st.session_state:
        st.session_state[state_key] = []

    with st.expander("🚐🏭 Beépített anyagok kiválasztása a Szervizautóból / Raktárból (árréssel növelt áron)", expanded=False):
        v1, v2, v3 = st.columns([1.2, 1.8, 2.5])
        hely_val = v1.selectbox("Forrás készlet:", ["🚐 Szervizautó", "🏭 Központi Raktár"], key=f"{state_key}_hely")
        hely_kod = "szervizauto" if "Szervizautó" in hely_val else "kozponti_raktar"
        keres_v = v2.text_input("Keresés név, cikkszám, méret, BB/KB szerint:", key=f"{state_key}_keres").strip()

        sql = "SELECT id, cikkszam, megnevezes, anyag, jeloles, meret, egyseg, keszlet, beszerzesi_ar, arres_szazalek FROM raktar_tetelek WHERE hely = ?"
        params = [hely_kod]
        if keres_v:
            for szo in keres_v.split():
                sql += " AND (cikkszam LIKE ? OR megnevezes LIKE ? OR anyag LIKE ? OR jeloles LIKE ? OR meret LIKE ?)"
                minta = f"%{szo}%"
                params.extend([minta, minta, minta, minta, minta])
        sql += " ORDER BY megnevezes ASC LIMIT 100"
        talalatok = conn.execute(sql, params).fetchall()

        if talalatok:
            opciok = [
                f"[{r[1] or '-'}] {r[2]} ({r[3]}, {r[5]}) — Készlet: {r[7]:g} {r[6]} | Eladási ár: {round(float(r[8] or 0)*(1+float(r[9] or 25)/100)):,} Ft/{r[6]}".replace(",", " ")
                for r in talalatok
            ]
            kiv_idx = v3.selectbox("Talált tétel:", range(len(opciok)), format_func=lambda i: opciok[i], key=f"{state_key}_sel")
            kiv_sor = talalatok[kiv_idx]

            m1, m2 = st.columns([1.2, 2.5])
            beepitett_menny = m1.number_input(f"Beépített mennyiség ({kiv_sor[6]}):", min_value=0.1, value=1.0, step=1.0, key=f"{state_key}_menny")
            elad_egysegar = round(float(kiv_sor[8] or 0) * (1.0 + float(kiv_sor[9] or 25.0) / 100.0))
            if m2.button("➕ Hozzáadás a beépített anyagokhoz és levonás a készletből", key=f"{state_key}_add", type="primary"):
                uj_kesz = max(0.0, float(kiv_sor[7] or 0.0) - float(beepitett_menny))
                conn.execute("UPDATE raktar_tetelek SET keszlet = ?, frissitve = ? WHERE id = ?", (uj_kesz, datetime.now().strftime("%Y.%m.%d %H:%M"), kiv_sor[0]))
                conn.execute(
                    "INSERT INTO raktar_mozgas_naplo (datum, hely, cikkszam, megnevezes, valtozas, egyseg, dokumentum_sorszam) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (datetime.now().strftime("%Y.%m.%d %H:%M"), hely_kod, kiv_sor[1], kiv_sor[2], -float(beepitett_menny), kiv_sor[6], dok_sorszam)
                )
                conn.commit()
                st.session_state[state_key].append({
                    "Cikkszám": kiv_sor[1],
                    "Megnevezés": kiv_sor[2],
                    "Anyag": kiv_sor[3],
                    "Méret": kiv_sor[5],
                    "Mennyiség": float(beepitett_menny),
                    "Egység": kiv_sor[6],
                    "Nettó egységár (Ft)": elad_egysegar,
                    "Nettó összesen (Ft)": round(elad_egysegar * float(beepitett_menny)),
                    "Forrás": hely_val,
                })
                st.success(f"✅ {kiv_sor[2]} ({beepitett_menny:g} {kiv_sor[6]}) hozzáadva {elad_egysegar:,} Ft/{kiv_sor[6]} árréssel növelt áron, és levonva a készletből!".replace(",", " "))
                st.rerun()

    conn.close()
    return st.session_state[state_key]



def varazslo_raktar_beilleszto(cel_tetelek_lista: list, dok_sorszam: str = "", key_prefix: str = "vrk"):
    """Kivitelezési varázslók (Munkalap, Teljesítési igazolás, SOS, Szerződés - NEM Árajánlat!) raktári anyagválasztója."""
    conn = _db_kapcsolat()
    with st.expander("🚐🏭 Beépített anyagok kiválasztása a Szervizautóból / Raktárból (árréssel növelt áron + készletlevonás)", expanded=False):
        v1, v2, v3, v4 = st.columns([1.1, 1.2, 1.8, 2.4])
        hely_val = v1.selectbox("Forrás készlet:", ["🚐 Szervizautó", "🏭 Központi Raktár"], key=f"{key_prefix}_hely")
        hely_kod = "szervizauto" if "Szervizautó" in hely_val else "kozponti_raktar"
        keres_gy = v2.text_input("Gyártó:", placeholder="pl. Viega, Herz...", key=f"{key_prefix}_gy").strip()
        keres_v = v3.text_input("Anyag, méret, BB/KB, cikkszám:", placeholder="pl. 20x2, BB 1/2...", key=f"{key_prefix}_keres").strip()

        sql = "SELECT id, cikkszam, gyarto, megnevezes, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek FROM raktar_tetelek WHERE hely = ?"
        params = [hely_kod]
        if keres_gy:
            sql += " AND gyarto LIKE ?"
            params.append(f"%{keres_gy}%")
        if keres_v:
            for szo in keres_v.split():
                sql += " AND (cikkszam LIKE ? OR megnevezes LIKE ? OR anyag LIKE ? OR jeloles LIKE ? OR meret LIKE ?)"
                minta = f"%{szo}%"
                params.extend([minta, minta, minta, minta, minta])
        sql += " ORDER BY megnevezes ASC LIMIT 120"
        talalatok = conn.execute(sql, params).fetchall()

        if not talalatok:
            v4.info("Nincs találat a szűrésre.")
        else:
            opciok = [
                f"[{r[1] or '-'}] {r[2] + ' - ' if r[2] else ''}{r[3]} ({r[6]}) | Készlet: {r[8]:g} {r[7]} | Eladási ár: {round(float(r[10] or 0)*(1+float(r[11] or 25)/100)):,} Ft/{r[7]}".replace(",", " ")
                for r in talalatok
            ]
            kiv_idx = v4.selectbox("Talált tétel:", range(len(opciok)), format_func=lambda i: opciok[i], key=f"{key_prefix}_sel")
            kiv_sor = talalatok[kiv_idx]

            m1, m2, m3 = st.columns([1.2, 1.5, 2.3])
            beepitett_menny = m1.number_input(f"Beépített ({kiv_sor[7]}):", min_value=0.1, value=1.0, step=1.0, key=f"{key_prefix}_menny")
            elad_egysegar = round(float(kiv_sor[10] or 0) * (1.0 + float(kiv_sor[11] or 25.0) / 100.0))
            m2.markdown(f"<div style='padding-top:26px;'>Árréssel növelt egységár:<br><b style='color:#D4AF37;'>{elad_egysegar:,} Ft / {kiv_sor[7]}</b></div>".replace(",", " "), unsafe_allow_html=True)

            if m3.button("➕ Hozzáadás a tételekhez és levonás a készletből", key=f"{key_prefix}_add", type="primary", use_container_width=True):
                uj_kesz = max(0.0, float(kiv_sor[8] or 0.0) - float(beepitett_menny))
                conn.execute("UPDATE raktar_tetelek SET keszlet = ?, frissitve = ? WHERE id = ?", (uj_kesz, datetime.now().strftime("%Y.%m.%d %H:%M"), kiv_sor[0]))
                conn.execute(
                    "INSERT INTO raktar_mozgas_naplo (datum, hely, cikkszam, megnevezes, valtozas, egyseg, dokumentum_sorszam) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (datetime.now().strftime("%Y.%m.%d %H:%M"), hely_kod, kiv_sor[1], kiv_sor[3], -float(beepitett_menny), kiv_sor[7], dok_sorszam)
                )
                conn.commit()
                teljes_nev = f"{kiv_sor[2] + ' ' if kiv_sor[2] else ''}{kiv_sor[3]} ({kiv_sor[6]})".strip()
                cel_tetelek_lista.append({
                    "Megnevezés": teljes_nev,
                    "Mennyiség": float(beepitett_menny),
                    "Egység": kiv_sor[7],
                    "Egységár": elad_egysegar,
                    "Összesen": round(elad_egysegar * float(beepitett_menny)),
                })
                figy = ""
                if float(kiv_sor[9] or 0) > 0 and uj_kesz <= float(kiv_sor[9] or 0):
                    figy = f" ⚠️ FIGYELEM: A készlet a minimum ({kiv_sor[9]:g} {kiv_sor[7]}) alá csökkent (maradt: {uj_kesz:g} {kiv_sor[7]})!"
                st.session_state[f"{key_prefix}_uzenet"] = f"✅ {teljes_nev} ({beepitett_menny:g} {kiv_sor[7]}) hozzáadva {elad_egysegar:,} Ft/{kiv_sor[7]} árréssel növelt áron, és levonva a készletből!{figy}".replace(",", " ")
                st.rerun()

        if st.session_state.get(f"{key_prefix}_uzenet"):
            uz = st.session_state.pop(f"{key_prefix}_uzenet")
            if "FIGYELEM" in uz:
                st.warning(uz)
            else:
                st.success(uz)
    conn.close()
