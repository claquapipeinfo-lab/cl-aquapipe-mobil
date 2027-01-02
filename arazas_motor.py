import kiszallas_kozponti as kk
import pandas as pd
import streamlit as st
from datetime import datetime
from adatbazis import _kapcs

def _biztosit_arazas_es_torzs_tablak():
    import csv as _csv, os as _os_ab, re as _re_ab
    conn = _kapcs()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS arlistak (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nev TEXT UNIQUE NOT NULL,
        arres_szazalek REAL DEFAULT 35.0,
        forras_fajl TEXT DEFAULT '',
        frissitve TEXT DEFAULT ''
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS anyagok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        arlista_id INTEGER NOT NULL,
        cikkszam TEXT DEFAULT '',
        nev TEXT NOT NULL,
        egyseg TEXT DEFAULT 'db',
        beszerzesi_netto_ar REAL DEFAULT 0,
        kategoria TEXT DEFAULT 'Nagykereskedelmi'
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS munkadijak (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipus TEXT DEFAULT 'Munkadij',
        kategoria TEXT DEFAULT 'Altalanos',
        nev TEXT NOT NULL,
        egyseg TEXT DEFAULT 'db',
        normal_ar REAL DEFAULT 0,
        sos_ar REAL DEFAULT 0,
        aktiv INTEGER DEFAULT 1
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS dijszabas_beallitasok (
        id INTEGER PRIMARY KEY,
        alap_kiszallas_ft REAL DEFAULT 8000.0,
        ingyenes_km_hatar REAL DEFAULT 15.0,
        km_dij_ft REAL DEFAULT 380.0,
        oda_vissza INTEGER DEFAULT 1,
        sos_szorzo REAL DEFAULT 1.5
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS szervizautok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT DEFAULT 'CLAQUAPIPE-01',
        auto_kod TEXT DEFAULT '',
        megnevezes TEXT DEFAULT '',
        rendszam TEXT DEFAULT '',
        sofor_nev TEXT DEFAULT '',
        pin_kod TEXT DEFAULT '1234',
        aktiv INTEGER DEFAULT 1,
        letrehozva TEXT DEFAULT ''
    )""")
    cur.execute("INSERT OR IGNORE INTO dijszabas_beallitasok (id, alap_kiszallas_ft, ingyenes_km_hatar, km_dij_ft, oda_vissza, sos_szorzo) VALUES (1, 8000.0, 15.0, 380.0, 1, 1.5)")
    conn.commit()

    if cur.execute("SELECT COUNT(*) FROM anyagok").fetchone()[0] == 0:
        betoltve = False
        try:
            import kozponti_torzs_es_ar_hid as _kt
            if hasattr(_kt, "kozponti_arlista_lekeres"):
                df_k = _kt.kozponti_arlista_lekeres()
                if df_k is not None and len(df_k) > 0:
                    cur.execute("INSERT OR IGNORE INTO arlistak (nev, arres_szazalek, forras_fajl, frissitve) VALUES ('Kozponti Torzslista', 35.0, 'felho_szinkron', 'auto')")
                    lid = cur.execute("SELECT id FROM arlistak WHERE nev='Kozponti Torzslista'").fetchone()[0]
                    sorok = []
                    for _, r in df_k.iterrows():
                        nv = str(r.get("megnevezes", r.get("nev", ""))).strip()
                        if nv:
                            sorok.append((lid, str(r.get("cikkszam", "")), nv, str(r.get("egyseg", "db") or "db"), float(r.get("beszerzesi_ar", r.get("netto_ar", 0)) or 0), str(r.get("kategoria", "Kozponti"))))
                    if sorok:
                        cur.executemany("INSERT INTO anyagok (arlista_id, cikkszam, nev, egyseg, beszerzesi_netto_ar, kategoria) VALUES (?,?,?,?,?,?)", sorok)
                        conn.commit()
                        betoltve = True
        except Exception:
            pass

        if not betoltve and _os_ab.path.exists("anyaglista.csv"):
            try:
                cur.execute("INSERT OR IGNORE INTO arlistak (nev, arres_szazalek, forras_fajl, frissitve) VALUES ('Kozponti Anyaglista', 35.0, 'anyaglista.csv', 'auto')")
                lid = cur.execute("SELECT id FROM arlistak WHERE nev='Kozponti Anyaglista'").fetchone()[0]
                with open("anyaglista.csv", "r", encoding="utf-8-sig", errors="ignore") as _f:
                    _rd = _csv.DictReader(_f, delimiter=";")
                    sorok = []
                    for r in _rd:
                        nv = str(r.get("Megnevezés") or r.get("nev") or r.get("Megnevezes") or "").strip()
                        if nv:
                            ar_raw = str(r.get("Nettó ár") or r.get("beszerzesi_netto_ar") or r.get("Ar") or "0").replace(" ", "").replace(",", ".")
                            try:
                                ar_v = float(_re_ab.sub(r"[^0-9.]", "", ar_raw) or 0)
                            except Exception:
                                ar_v = 0.0
                            sorok.append((lid, str(r.get("Cikkszám", r.get("cikkszam", ""))), nv, str(r.get("Egység", r.get("egyseg", "db")) or "db"), ar_v, str(r.get("Kategória", "Nagykereskedelmi"))))
                    if sorok:
                        cur.executemany("INSERT INTO anyagok (arlista_id, cikkszam, nev, egyseg, beszerzesi_netto_ar, kategoria) VALUES (?,?,?,?,?,?)", sorok)
                        conn.commit()
            except Exception:
                pass

    if cur.execute("SELECT COUNT(*) FROM munkadijak").fetchone()[0] == 0:
        alap_md = [
            ("Munkadij", "SOS Elharitas", "SOS Hibaelharitas es Kiszallas (1. ora)", "ora", 18000.0, 27000.0, 1),
            ("Munkadij", "SOS Elharitas", "SOS Csotores Szakaszolas es Ideiglenes Zarolas", "db", 22000.0, 33000.0, 1),
            ("Munkadij", "Dugulaselharitas", "Gepi Spiralos Dugulaselharitas (D32-D110)", "alkalom", 25000.0, 36000.0, 1),
            ("Munkadij", "Vizszereles", "Sarokszelep / Flexibilis Cso Csere", "db", 8500.0, 12500.0, 1),
            ("Munkadij", "Vizszereles", "Csaptelep Leszereles es Uj Felszereles", "db", 14000.0, 21000.0, 1),
            ("Munkadij", "Futes", "Keringeto Szivattyu / Biztonsagi Szelep Csere", "db", 19000.0, 28500.0, 1),
            ("Munkadij", "Diagnosztika", "Muszeres Nyomasproba es Szivargas-kereses", "alkalom", 24000.0, 34000.0, 1)
        ]
        cur.executemany("INSERT INTO munkadijak (tipus, kategoria, nev, egyseg, normal_ar, sos_ar, aktiv) VALUES (?,?,?,?,?,?,?)", alap_md)
        conn.commit()
    conn.close()


def arlista_mentes(nev: str, arres_szazalek: float, forras_fajl: str, tetelek_df: pd.DataFrame) -> int:
    conn = _kapcs()
    cur = conn.cursor()
    most = datetime.now().strftime("%Y.%m.%d. %H:%M")
    cur.execute(
        "INSERT INTO arlistak (nev, arres_szazalek, forras_fajl, frissitve) VALUES (?,?,?,?) "
        "ON CONFLICT(nev) DO UPDATE SET arres_szazalek=excluded.arres_szazalek, forras_fajl=excluded.forras_fajl, frissitve=excluded.frissitve",
        (nev.strip(), float(arres_szazalek), forras_fajl, most)
    )
    cur.execute("SELECT id FROM arlistak WHERE nev=?", (nev.strip(),))
    arlista_id = cur.fetchone()[0]
    cur.execute("DELETE FROM anyagok WHERE arlista_id=?", (arlista_id,))
    sorok = []
    for _, r in tetelek_df.iterrows():
        t_nev = str(r.get("nev", "")).strip()
        if not t_nev:
            continue
        sorok.append((
            arlista_id,
            str(r.get("cikkszam", "")).strip(),
            t_nev,
            str(r.get("egyseg", "db")).strip() or "db",
            float(r.get("beszerzesi_netto_ar", 0) or 0),
            str(r.get("kategoria", "Nagykereskedelmi")).strip()
        ))
    cur.executemany(
        "INSERT INTO anyagok (arlista_id, cikkszam, nev, egyseg, beszerzesi_netto_ar, kategoria) VALUES (?,?,?,?,?,?)",
        sorok
    )
    conn.commit()
    conn.close()
    return len(sorok)

def varazslo_anyagok_lekerdez(kereses: str = "") -> list:
    _biztosit_arazas_es_torzs_tablak()
    """KIZÁRÓLAG az árréssel növelt eladási árat adja vissza a varázslóknak. A beszerzési ár rejtve marad."""
    conn = _kapcs()
    cur = conn.cursor()
    sql = """
        SELECT a.id, a.cikkszam, a.nev, a.egyseg, a.beszerzesi_netto_ar, l.arres_szazalek, l.nev
        FROM anyagok a
        JOIN arlistak l ON a.arlista_id = l.id
    """
    params = []
    if kereses.strip():
        sql += " WHERE a.nev LIKE ? OR a.cikkszam LIKE ?"
        params = [f"%{kereses.strip()}%", f"%{kereses.strip()}%"]
    sql += " ORDER BY a.nev ASC LIMIT 300"
    sorok = cur.execute(sql, params).fetchall()
    conn.close()
    eredmeny = []
    for aid, cikk, nev, egyseg, besz_ar, arres, lista_nev in sorok:
        eladasi_ar = round(float(besz_ar) * (1.0 + float(arres) / 100.0))
        eredmeny.append({
            "id": aid,
            "cikkszam": cikk,
            "nev": nev,
            "egyseg": egyseg,
            "eladasi_netto_ar": eladasi_ar,
            "lista_nev": lista_nev
        })
    return eredmeny

def varazslo_munkadijak_lekerdez(sos_mod: bool = False) -> list:
    _biztosit_arazas_es_torzs_tablak()
    conn = _kapcs()
    sorok = conn.execute(
        "SELECT id, tipus, kategoria, nev, egyseg, normal_ar, sos_ar FROM munkadijak WHERE aktiv=1 ORDER BY tipus DESC, kategoria ASC, nev ASC"
    ).fetchall()
    conn.close()
    return [{
        "id": r[0], "tipus": r[1], "kategoria": r[2], "nev": r[3], "egyseg": r[4],
        "egysegar": float(r[6] if sos_mod else r[5])
    } for r in sorok]

def dijszabas_lekerdez() -> dict:
    _biztosit_arazas_es_torzs_tablak()
    conn = _kapcs()
    r = conn.execute("SELECT alap_kiszallas_ft, ingyenes_km_hatar, km_dij_ft, oda_vissza, sos_szorzo FROM dijszabas_beallitasok WHERE id=1").fetchone()
    conn.close()
    if not r:
        return {"alap_kiszallas_ft": 8000.0, "ingyenes_km_hatar": 15.0, "km_dij_ft": 380.0, "oda_vissza": 1, "sos_szorzo": 1.5}
    return {"alap_kiszallas_ft": float(r[0]), "ingyenes_km_hatar": float(r[1]), "km_dij_ft": float(r[2]), "oda_vissza": int(r[3]), "sos_szorzo": float(r[4])}

def kiszallasi_dij_szamol(tavolsag_km: float, sos_mod: bool = False) -> dict:
    d = dijszabas_lekerdez()
    szorzo_ut = 2 if d["oda_vissza"] == 1 else 1
    szamolt_km = round(float(tavolsag_km) * szorzo_ut, 1)
    if float(tavolsag_km) <= d["ingyenes_km_hatar"]:
        osszeg = d["alap_kiszallas_ft"]
    else:
        extra_km = max(0.0, float(tavolsag_km) - d["ingyenes_km_hatar"]) * szorzo_ut
        osszeg = d["alap_kiszallas_ft"] + (extra_km * d["km_dij_ft"])
    if sos_mod:
        osszeg *= d["sos_szorzo"]
    return {"osszeg_netto": round(osszeg), "szamolt_km": szamolt_km, "km_dij_ft": d["km_dij_ft"]}

def kozponti_dijszabas_oldal():
    st.markdown("<h2 style='color:#D4AF37;'>⚙️ Központi Munkadíj, Rezsióradíj és Kiszállási Díjszabás</h2>", unsafe_allow_html=True)
    st.caption("Az itt elmentett díjakat minden varázsló (Ajánlat, Szerződés, SOS, Pótmunka) azonnal, automatikusan átveszi.")
    f1, f2 = st.tabs(["🛠️ Saját Munkadíjak & Rezsióradíjak", "🚚 Kiszállási és Km-díj Központ"])

    with f1:
        conn = _kapcs()
        df = pd.read_sql_query("SELECT id, tipus AS Típus, kategoria AS Kategória, nev AS Megnevezés, egyseg AS Egység, normal_ar AS [Normál díj (Ft)], sos_ar AS [SOS díj (Ft)] FROM munkadijak WHERE aktiv=1 ORDER BY tipus DESC, kategoria, nev", conn)
        conn.close()
        szerk_df = st.data_editor(df, num_rows="dynamic", use_container_width=True, hide_index=True, column_config={"id": None})
        if st.button("💾 Munkadíjak és Rezsióradíjak mentése", type="primary", use_container_width=True):
            conn = _kapcs()
            cur = conn.cursor()
            cur.execute("DELETE FROM munkadijak")
            for _, r in szerk_df.iterrows():
                if str(r.get("Megnevezés", "")).strip():
                    cur.execute(
                        "INSERT INTO munkadijak (tipus, kategoria, nev, egyseg, normal_ar, sos_ar, aktiv) VALUES (?,?,?,?,?,?,1)",
                        (str("eljaras" if pd.isna(r.get("Típus")) or not str(r.get("Típus")).strip() else r.get("Típus")), str("Vízszerelés" if pd.isna(r.get("Kategória")) or not str(r.get("Kategória")).strip() else r.get("Kategória")), str(r["Megnevezés"]).strip(),
                         str("db" if pd.isna(r.get("Egység")) or not str(r.get("Egység")).strip() else r.get("Egység")), float(0 if pd.isna(r.get("Normál díj (Ft)")) else r.get("Normál díj (Ft)")), float(0 if pd.isna(r.get("SOS díj (Ft)")) else r.get("SOS díj (Ft)")))
                    )
            conn.commit()
            conn.close()
            st.success("✅ Minden saját munkadíj és rezsióradíj elmentve! A varázslók mostantól ezekkel dolgoznak.")
            st.rerun()

    with f2:
        d = dijszabas_lekerdez()
        c1, c2, c3 = st.columns(3)
        alap = c1.number_input("Alap kiszállási díj (Ft, nettó):", value=int(d["alap_kiszallas_ft"]), step=500)
        hatar = c2.number_input("Alapdíjban foglalt távolság (km-ig):", value=float(d["ingyenes_km_hatar"]), step=1.0)
        kmdij = c3.number_input("Mindenkori Km díj határ felett (Ft/km):", value=int(d["km_dij_ft"]), step=10)
        c4, c5 = st.columns(2)
        odavissza = c4.checkbox("Oda-vissza útra számolja a km díjat (2x km)", value=(d["oda_vissza"] == 1))
        sosszorzo = c5.number_input("SOS sürgősségi kiszállási szorzó:", value=float(d["sos_szorzo"]), step=0.1, format="%.1f")
        if st.button("💾 Kiszállási és Km-díj paraméterek mentése", type="primary", use_container_width=True):
            conn = _kapcs()
            conn.execute(
                "UPDATE dijszabas_beallitasok SET alap_kiszallas_ft=?, ingyenes_km_hatar=?, km_dij_ft=?, oda_vissza=?, sos_szorzo=?, frissitve=? WHERE id=1",
                (alap, hatar, kmdij, 1 if odavissza else 0, sosszorzo, datetime.now().strftime("%Y.%m.%d. %H:%M"))
            )
            conn.commit()
            conn.close()
            st.success("✅ A mindenkori kiszállási és km-díj frissítve!")
    import sos_sablon_motor as _ssm; _ssm.render_sos_sablon_szerkeszto()
def nagyker_beszerzesi_adat_keres(tetel_nev: str) -> dict:
    conn = _kapcs()
    sor = conn.execute(
        "SELECT a.cikkszam, a.beszerzesi_netto_ar, l.nev FROM anyagok a JOIN arlistak l ON a.arlista_id = l.id WHERE a.nev = ? LIMIT 1",
        (str(tetel_nev or "").strip(),)
    ).fetchone()
    conn.close()
    if sor:
        return {"cikkszam": sor[0] or "-", "beszerzesi_netto_ar": float(sor[1] or 0), "beszallito": sor[2] or "Általános"}
    return {"cikkszam": "-", "beszerzesi_netto_ar": 0.0, "beszallito": "Egyedi / Raktári"}


def projekt_anyagok_beszerzesbe(sorszam, ugyfel_nev, tetelek):
    import json, os
    from datetime import datetime
    if not isinstance(tetelek, list) or not tetelek:
        return 0
    besz_fajl = 'nagyker_beszerzes_lista.json'
    lista = []
    if os.path.exists(besz_fajl):
        try:
            lista = json.load(open(besz_fajl, encoding='utf-8'))
        except Exception:
            lista = []
    db_uj = 0
    for t in tetelek:
        if not isinstance(t, dict):
            continue
        nev = str(t.get('Megnevezés', t.get('nev', ''))).strip()
        if not nev:
            continue
        lista.append({
            'datum': datetime.now().strftime('%Y.%m.%d %H:%M'),
            'sorszam': str(sorszam),
            'ugyfel': str(ugyfel_nev),
            'megnevezes': nev,
            'mennyiseg': t.get('Mennyiség', t.get('mennyiseg', 1)),
            'egyseg': str(t.get('Egység', t.get('egyseg', 'db'))),
            'egysegar': t.get('Egységár', t.get('egysegar', 0)),
            'statusz': 'Beszerzendő'
        })
        db_uj += 1
    if db_uj > 0:
        json.dump(lista, open(besz_fajl, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    return db_uj
