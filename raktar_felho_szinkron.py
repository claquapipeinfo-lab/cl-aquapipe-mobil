# -*- coding: utf-8 -*-
import os
import json
import sqlite3
from datetime import datetime
import kozos_motor as km

DB_UTVONAL = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
FELHO_FAJL = "raktar_sqlite_szinkron.json"

def _db_biztosit():
    os.makedirs("Helyi_Adatbazis", exist_ok=True)
    conn = sqlite3.connect(DB_UTVONAL, timeout=15)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS raktar_tetelek (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hely TEXT NOT NULL DEFAULT 'Központi Raktár',
            kategoria TEXT DEFAULT 'Általános szerelvény',
            cikkszam TEXT DEFAULT '',
            nev TEXT NOT NULL,
            megnevezes TEXT DEFAULT '',
            egyseg TEXT DEFAULT 'db',
            mennyiseg REAL DEFAULT 0,
            keszlet REAL DEFAULT 0,
            min_keszlet REAL DEFAULT 2,
            beszerzesi_ar REAL DEFAULT 0,
            eladasi_ar REAL DEFAULT 0,
            megjegyzes TEXT DEFAULT '',
            frissitve TEXT DEFAULT ''
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS raktar_mozgasok (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datum TEXT,
            tipus TEXT,
            forras_hely TEXT,
            cel_hely TEXT,
            cikkszam TEXT,
            tetel_nev TEXT,
            mennyiseg REAL,
            hivatkozas TEXT
        )
    """)
    conn.commit()
    return conn

def raktar_fel_felhobe(sb=None) -> tuple:
    try:
        if sb is None:
            sb = km.get_sb()
        conn = _db_biztosit()
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        tetelek = [dict(r) for r in cur.execute("SELECT * FROM raktar_tetelek").fetchall()]
        mozgasok = [dict(r) for r in cur.execute("SELECT * FROM raktar_mozgasok ORDER BY id DESC LIMIT 500").fetchall()]
        conn.close()
        csomag = {
            "frissitve": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tetelek": tetelek,
            "mozgasok": mozgasok,
        }
        nyers = json.dumps(csomag, ensure_ascii=False).encode("utf-8")
        sb.storage.from_(km.BUCKET_NEV).upload(
            FELHO_FAJL,
            nyers,
            {"content-type": "application/json", "x-upsert": "true"},
        )
        return True, f"Raktár felküldve a felhőbe ({len(tetelek)} tétel)."
    except Exception as e:
        return False, f"Felhő feltöltési hiba: {e}"

def raktar_le_felhobol(sb=None) -> tuple:
    try:
        if sb is None:
            sb = km.get_sb()
        nyers = sb.storage.from_(km.BUCKET_NEV).download(FELHO_FAJL)
        csomag = json.loads(nyers.decode("utf-8"))
        tetelek = csomag.get("tetelek", [])
        mozgasok = csomag.get("mozgasok", [])
        if not tetelek:
            return False, "A felhőben még nincs feltöltött SQLite raktármentés."
        conn = _db_biztosit()
        cur = conn.cursor()
        for _col in ("megnevezes TEXT DEFAULT ''", "keszlet REAL DEFAULT 0"):
            try:
                cur.execute(f"ALTER TABLE raktar_tetelek ADD COLUMN {_col}")
            except Exception:
                pass
        cur.execute("DELETE FROM raktar_tetelek")
        for t in tetelek:
            cur.execute(
                """INSERT INTO raktar_tetelek
                (hely, kategoria, cikkszam, nev, megnevezes, egyseg, mennyiseg, keszlet, min_keszlet, beszerzesi_ar, eladasi_ar, megjegyzes, frissitve)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    t.get("hely", "Központi Raktár"),
                    t.get("kategoria", "Általános szerelvény"),
                    t.get("cikkszam", ""),
                    t.get("nev") or t.get("megnevezes", ""),
                    t.get("megnevezes") or t.get("nev", ""),
                    t.get("egyseg", "db"),
                    float(t.get("mennyiseg", t.get("keszlet", 0)) or 0),
                    float(t.get("keszlet", t.get("mennyiseg", 0)) or 0),
                    float(t.get("min_keszlet", 2)),
                    float(t.get("beszerzesi_ar", 0)),
                    float(t.get("eladasi_ar", 0)),
                    t.get("megjegyzes", ""),
                    t.get("frissitve", ""),
                ),
            )
        if mozgasok:
            cur.execute("DELETE FROM raktar_mozgasok")
            for m in reversed(mozgasok):
                cur.execute(
                    """INSERT INTO raktar_mozgasok
                    (datum, tipus, forras_hely, cel_hely, cikkszam, tetel_nev, mennyiseg, hivatkozas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        m.get("datum", ""),
                        m.get("tipus", ""),
                        m.get("forras_hely", ""),
                        m.get("cel_hely", ""),
                        m.get("cikkszam", ""),
                        m.get("tetel_nev", ""),
                        float(m.get("mennyiseg", 0)),
                        m.get("hivatkozas", ""),
                    ),
                )
        conn.commit()
        conn.close()
        return True, f"Raktár szinkronizálva a felhőből ({len(tetelek)} tétel, {csomag.get('frissitve', '')})."
    except Exception as e:
        return False, f"Felhő letöltési hiba: {e}"
