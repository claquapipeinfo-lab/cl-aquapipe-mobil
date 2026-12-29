import os, io, re, csv, json, glob, zipfile, sqlite3, xml.etree.ElementTree as ET

def _json_olvas(ut, alap=None):
    if not os.path.exists(ut): return alap
    try: return json.loads(open(ut, encoding="utf-8").read())
    except Exception: return alap

def elo_kozponti_adatbazis_kontextus(kerdes: str = "") -> str:
    blokkok = ["=== ÉLŐ KÖZPONTI ADATBÁZIS (VALÓS IDEJŰ ÁLLAPOT) ==="]
    prof = _json_olvas("vallalkozoi_profil.json", {})
    if isinstance(prof, dict) and prof:
        blokkok.append(f"[VÁLLALKOZÓI PROFIL] Cég: {prof.get('cegnev','')} ; Adószám: {prof.get('adoszam','')} ; Székhely (kiszállás indulópont): {prof.get('cim','')} ; Adózás: {prof.get('afa','')} ; Szakmák: {', '.join(prof.get('szakmak',[]))}")
    kfg = _json_olvas("pc_mester_konfig.json", {})
    if isinstance(kfg, dict):
        for k, v in kfg.items():
            if any(x in k.lower() for x in ("kiszall", "dij", "rezsi", "ar", "szorzo", "km")):
                blokkok.append(f"[KÖZPONTI DÍJSZABÁS - {k}] {json.dumps(v, ensure_ascii=False)}")
    if os.path.exists("cl_aquapipe.db"):
        try:
            conn = sqlite3.connect("cl_aquapipe.db")
            tablak = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            blokkok.append(f"[ÉLŐ SQLITE TÁBLÁK] {', '.join(tablak)}")
            for tb in tablak:
                if any(x in tb.lower() for x in ("kiszall", "dij", "beallit", "konfig", "ar", "munkadij", "sablon")):
                    sorok = conn.execute(f"SELECT * FROM {tb} LIMIT 60").fetchall()
                    blokkok.append(f"[ÉLŐ DB:{tb}] {sorok}")
            conn.close()
        except Exception: pass
    szavak = [x.lower() for x in re.findall(r'\w{3,}', kerdes or "")]
    for fajl, cimke in [("sajat_munkadijak.csv", "SAJÁT MUNKADÍJ / KISZÁLLÁS"), ("anyaglista.csv", "SAJÁT ANYAGÁR")]:
        if not os.path.exists(fajl): continue
        try:
            with open(fajl, encoding="utf-8-sig", errors="ignore") as f:
                sorok = list(csv.reader(f, delimiter=";"))
                if len(sorok) <= 1: f.seek(0); sorok = list(csv.reader(f, delimiter=","))
                tal = []
                for idx, sor in enumerate(sorok[1:]):
                    stxt = " ; ".join(x.strip() for x in sor if x.strip())
                    if not stxt: continue
                    if fajl == "sajat_munkadijak.csv" or idx < 25 or not szavak or any(sz in stxt.lower() for sz in szavak):
                        tal.append(f"[{cimke}] {stxt[:180]}")
                    if len(tal) >= 90: break
                if tal: blokkok.append("\n".join(tal))
        except Exception: pass

    raktar = _json_olvas("raktar_keszlet.json", [])
    if isinstance(raktar, list) and raktar:
        blokkok.append("[RAKTÁRKÉSZLET (JSON)] " + "; ".join(f"{r.get('nev','')}: {r.get('mennyiseg',0)} {r.get('egyseg','db')} ({r.get('ar',0)} Ft)" for r in raktar[:40]))
    rk_db = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
    if os.path.exists(rk_db):
        try:
            c2 = sqlite3.connect(rk_db)
            for tb in [r[0] for r in c2.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]:
                sorok = c2.execute(f"SELECT * FROM {tb} LIMIT 40").fetchall()
                blokkok.append(f"[RAKTÁR DB:{tb}] {sorok[:25]}")
            c2.close()
        except Exception: pass
    csomagok = _json_olvas(os.path.join("Helyi_Adatbazis", "mentett_csomagok_archivum.json"), {})
    if isinstance(csomagok, dict) and csomagok:
        blokkok.append("[AKTÍV PROJEKTEK / CSOMAGOK] " + "; ".join(f"{k} ({v.get('dok_tipus','')}, {v.get('statusz','')}, {v.get('vegosszeg',0)} Ft, ügyfél: {(v.get('ugyfel') or {}).get('nev','')})" for k, v in list(csomagok.items())[-20:]))
    sab = _json_olvas(os.path.join("Helyi_Adatbazis", "pdf_arculat_sablonok.json"), {})
    if isinstance(sab, dict) and sab:
        blokkok.append("[DOKUMENTUM SABLONOK ÉS ZÁRADÉKOK] " + json.dumps({k: {"fejlec": v.get("fejlec_szoveg",""), "lablec": v.get("lablec_szoveg",""), "zaradek": v.get("egyedi_zaradek","")} for k, v in sab.items()}, ensure_ascii=False)[:3500])
    pyk = [f for f in sorted(glob.glob("*.py")) if not f.startswith("_")]
    blokkok.append(f"=== ATOMI PROGRAMTÉRKÉP ({len(pyk)} MODUL) ===\nModulok: {', '.join(pyk)}\nFolyamatlánc: Ügyfélkarton (ugyfelkarton_modul.py) - Árajánlat (varazslo_bovites.py) - Szerződés (szerzodes_varazslo.py) - (nyomasproba_modul.py) / Pótmunka (potmunka_modul.py) / SOS Munkalap (sos_bovites.py + sos_atadas_hid.py) - Átadás-Átvétel és Jótállás (atadas_modul.py) - Nyilatkozat és Sztornó (jogszabalyi_okiratok.py). Központi PDF motor: dokumentumok.py + pdf_arculat_studio.py. Raktár: raktar_kozponti.py + raktar_auto_levonas.py.")
    for f in pyk:
        if f.replace(".py", "").lower() in (kerdes or "").lower():
            blokkok.append(f"--- FORRÁSKÓD RÉSZLET ({f}) ---\n" + open(f, encoding="utf-8").read()[:6000])
    return "\n".join(blokkok)

def univerzalis_fajl_feldolgozo(feltoltott_fajlok):
    kepek, videok, hangok, szoveg_blokkok = [], [], [], []
    for f in (feltoltott_fajlok or []):
        nev = getattr(f, "name", "fajl")
        ext = os.path.splitext(nev)[1].lower()
        mime = getattr(f, "type", "") or ""
        raw = f.getvalue()
        if ext in (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tiff") or mime.startswith("image/"):
            kepek.append((nev, mime or "image/jpeg", raw))
        elif ext in (".mp4", ".mov", ".avi", ".mkv", ".webm", ".3gp") or mime.startswith("video/"):
            videok.append((nev, mime or "video/mp4", raw))
        elif ext in (".wav", ".mp3", ".m4a", ".ogg", ".aac", ".flac") or mime.startswith("audio/"):
            hangok.append((nev, mime or "audio/wav", raw))
        elif ext == ".pdf":
            try:
                import fitz
                d = fitz.open(stream=raw, filetype="pdf")
                txt = "\n".join(p.get_text() for p in d[:25])
                szoveg_blokkok.append(f"--- PDF FÁJL: {nev} ({len(d)} oldal) ---\n{txt[:16000]}")
            except Exception as e: szoveg_blokkok.append(f"[PDF hiba ({nev}): {e}]")
        elif ext == ".docx":
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    xml_data = z.read("word/document.xml")
                    root = ET.fromstring(xml_data)
                    txt = " ".join(t.text for t in root.iter() if t.text)
                    szoveg_blokkok.append(f"--- WORD DOKUMENTUM: {nev} ---\n{txt[:16000]}")
            except Exception as e: szoveg_blokkok.append(f"[DOCX hiba ({nev}): {e}]")
        elif ext in (".xlsx", ".xlsm"):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
                sorok = []
                for sh in wb.sheetnames[:8]:
                    ws = wb[sh]
                    sorok.append(f"[Munkalap: {sh}]")
                    for r in list(ws.iter_rows(values_only=True))[:120]:
                        if any(c is not None for c in r): sorok.append(" ; ".join(str(c) if c is not None else "" for c in r))
                szoveg_blokkok.append(f"--- EXCEL TÁBLÁZAT: {nev} ---\n" + "\n".join(sorok)[:16000])
            except Exception as e: szoveg_blokkok.append(f"[XLSX hiba ({nev}): {e}]")
        else:
            for enc in ("utf-8-sig", "cp1250", "latin-1"):
                try:
                    txt = raw.decode(enc)
                    szoveg_blokkok.append(f"--- FÁJL TARTALMA ({nev}) ---\n{txt[:16000]}")
                    break
                except Exception: continue
    return kepek, videok, hangok, "\n\n".join(szoveg_blokkok)
