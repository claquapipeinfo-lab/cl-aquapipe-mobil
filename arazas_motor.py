import kiszallas_kozponti as kk
import pandas as pd
import streamlit as st
from datetime import datetime
from adatbazis import _kapcs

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
