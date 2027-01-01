# -*- coding: utf-8 -*-
import json, os, sqlite3
from datetime import datetime
import streamlit as st

MAIN_DB = "cl_aquapipe.db"
RK_DB = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")

def _aktiv_ceg_kod() -> str:
    if os.path.exists("rendszer_kapcsolat.json"):
        try:
            with open("rendszer_kapcsolat.json", "r", encoding="utf-8") as f:
                k = str(json.load(f).get("ceg_kod", "")).strip().upper()
                if k:
                    return k
        except Exception:
            pass
    return str(st.session_state.get("aktiv_ceg_kod", "CLAQUAPIPE-01")).strip().upper()


def _felho_raktar_es_flotta_szinkron():
    try:
        if "felho_rk_szinkron_kesz" not in st.session_state:
            st.session_state["felho_rk_szinkron_kesz"] = True
            import raktar_felho_szinkron as _rfs
            _rfs.raktar_le_felhobol()
    except Exception:
        pass
    try:
        import kozos_motor as _km, json as _js
        sb = _km.get_sb()
        ck = _aktiv_ceg_kod()
        nyers = sb.storage.from_(_km.BUCKET_NEV).download(f"flotta_autok_{ck}.json")
        lista = _js.loads(nyers.decode("utf-8"))
        if isinstance(lista, list) and lista:
            conn = sqlite3.connect(MAIN_DB, timeout=15.0)
            conn.execute("""CREATE TABLE IF NOT EXISTS szervizautok (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ceg_kod TEXT, auto_kod TEXT,
                megnevezes TEXT, rendszam TEXT, sofor_nev TEXT, pin_kod TEXT, aktiv INTEGER DEFAULT 1, letrehozva TEXT
            )""")
            for a in lista:
                ak = str(a.get("auto_kod", "")).strip()
                if ak:
                    van = conn.execute("SELECT id FROM szervizautok WHERE auto_kod=? AND ceg_kod=?", (ak, ck)).fetchone()
                    if van:
                        conn.execute("UPDATE szervizautok SET megnevezes=?, rendszam=?, sofor_nev=?, pin_kod=?, aktiv=1 WHERE id=?",
                            (a.get("megnevezes",""), a.get("rendszam",""), a.get("sofor",""), a.get("pin_kod","1234"), van[0]))
                    else:
                        conn.execute("INSERT INTO szervizautok (ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod, aktiv, letrehozva) VALUES (?,?,?,?,?,?,1,?)",
                            (ck, ak, a.get("megnevezes",""), a.get("rendszam",""), a.get("sofor",""), a.get("pin_kod","1234"), "felho"))
            conn.commit()
            conn.close()
    except Exception:
        pass

def szervizautok_lista() -> list:
    _felho_raktar_es_flotta_szinkron()
    autok = []
    ceg_kod = _aktiv_ceg_kod()
    if os.path.exists(MAIN_DB):
        try:
            conn = sqlite3.connect(MAIN_DB, timeout=15.0)
            rows = conn.execute(
                "SELECT id, ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod FROM szervizautok WHERE aktiv = 1 AND ceg_kod = ? ORDER BY id ASC",
                (ceg_kod,),
            ).fetchall()
            if not rows:
                rows = conn.execute(
                    "SELECT id, ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod FROM szervizautok WHERE aktiv = 1 ORDER BY id ASC"
                ).fetchall()
            conn.close()
            for idx, (aid, ck, akod, ameg, arend, asof, apin) in enumerate(rows):
                hely_kod = "szervizauto" if idx == 0 else f"auto_{akod}"
                cimke = f"🚐 {ameg} [{arend or '-'}] — Sofőr: {asof or '-'} | Kód: {akod} | PIN: {apin or '-'}"
                autok.append({
                    "id": aid,
                    "ceg_kod": ck,
                    "auto_kod": akod,
                    "megnevezes": ameg,
                    "rendszam": arend or "",
                    "sofor": asof or "",
                    "pin_kod": apin or "",
                    "hely_kod": hely_kod,
                    "cimke": cimke,
                })
        except Exception:
            pass
    if not autok:
        autok.append({
            "id": 0,
            "ceg_kod": ceg_kod,
            "auto_kod": "AUTO-ALAP",
            "megnevezes": "Alapértelmezett Szervizautó",
            "rendszam": "-",
            "sofor": "",
            "pin_kod": "1234",
            "hely_kod": "szervizauto",
            "cimke": "🚐 Alapértelmezett Szervizautó (AUTO-ALAP | PIN: 1234)",
        })
    return autok

def biztosits_auto_raktar_helyet(hely_kod: str):
    if hely_kod == "szervizauto" or not os.path.exists(RK_DB):
        return
    try:
        conn = sqlite3.connect(RK_DB, timeout=15.0)
        van = conn.execute("SELECT COUNT(*) FROM raktar_tetelek WHERE hely = ?", (hely_kod,)).fetchone()[0]
        if van == 0:
            conn.execute("""
                INSERT INTO raktar_tetelek (hely, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, keszlet, min_keszlet, beszerzesi_ar, arres_szazalek, frissitve)
                SELECT ?, cikkszam, gyarto, megnevezes, fokategoria, anyag, jeloles, meret, egyseg, 0, min_keszlet, beszerzesi_ar, arres_szazalek, frissitve
                FROM raktar_tetelek WHERE hely = 'kozponti_raktar'
            """, (hely_kod,))
            conn.commit()
        conn.close()
    except Exception:
        pass

def aktiv_szervizauto_valaszto(key_prefix: str = "rk_auto_sel", raktar_szerkesztes: bool = False) -> dict:
    autok = szervizautok_lista()
    if "aktiv_szervizauto_hely" not in st.session_state:
        st.session_state["aktiv_szervizauto_hely"] = autok[0]["hely_kod"]
    alap_idx = 0
    for i, a in enumerate(autok):
        if a["hely_kod"] == st.session_state["aktiv_szervizauto_hely"]:
            alap_idx = i
            break
    val_idx = st.selectbox(
        "🚐 Aktív Szervizautó kiválasztása (valós idejű készlet, PIN és csatorna):",
        range(len(autok)),
        index=alap_idx,
        format_func=lambda i: autok[i]["cimke"],
        key=f"{key_prefix}_box",
    )
    kiv = autok[val_idx]
    st.session_state["aktiv_szervizauto_hely"] = kiv["hely_kod"]
    st.session_state["aktiv_szervizauto_nev"] = kiv["cimke"]
    st.session_state["aktiv_auto_kod"] = kiv["auto_kod"]
    biztosits_auto_raktar_helyet(kiv["hely_kod"])

    if raktar_szerkesztes:
        st.info(
            f"🚐 **Kiválasztott jármű:** {kiv['megnevezes']} | **Rendszám:** {kiv['rendszam'] or '-'} | "
            f"**Sofőr:** {kiv['sofor'] or '-'} | **Autókód:** `{kiv['auto_kod']}` | **Mobil PIN-kód:** `{kiv['pin_kod']}` | **Csatorna:** `{kiv['ceg_kod']}`"
        )
        with st.expander("➕ Új Szervizautó regisztrálása / Adatok & Mobil PIN szerkesztése (2-irányú szinkron)", expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Kiválasztott autó adatainak & PIN-kódjának módosítása:**")
                m_nev = st.text_input("Megnevezés:", value=kiv["megnevezes"], key=f"{key_prefix}_mnev")
                m_rsz = st.text_input("Rendszám:", value=kiv["rendszam"], key=f"{key_prefix}_mrsz")
                m_sof = st.text_input("Sofőr / Szerelő neve:", value=kiv["sofor"], key=f"{key_prefix}_msof")
                m_pin = st.text_input("Mobil PIN-kód:", value=kiv["pin_kod"], max_chars=8, key=f"{key_prefix}_mpin")
                if st.button("💾 Jármű & Mobil PIN mentése", key=f"{key_prefix}_msave", use_container_width=True):
                    conn = sqlite3.connect(MAIN_DB, timeout=15.0)
                    conn.execute(
                        "UPDATE szervizautok SET megnevezes=?, rendszam=?, sofor_nev=?, pin_kod=? WHERE id=?",
                        (m_nev.strip(), m_rsz.strip().upper(), m_sof.strip(), m_pin.strip(), kiv["id"]),
                    )
                    conn.commit()
                    conn.close()
                    st.success("✅ Szervizautó és Mobil PIN frissítve a Központi Raktárban és a Flottában is!")
                    st.rerun()
            with c2:
                st.markdown("**Új Szervizautó felvétele (azonnal megjelenik a Flottában is):**")
                u_nev = st.text_input("Új autó neve:", placeholder="pl. 02-es Szervizautó", key=f"{key_prefix}_unev")
                u_rsz = st.text_input("Rendszám:", placeholder="pl. XYZ-987", key=f"{key_prefix}_ursz")
                u_sof = st.text_input("Sofőr / Szerelő:", placeholder="pl. Kiss Péter", key=f"{key_prefix}_usof")
                u_pin = st.text_input("Mobil PIN-kód:", value="2468", max_chars=8, key=f"{key_prefix}_upin")
                if st.button("➕ Új Szervizautó rögzítése", type="primary", key=f"{key_prefix}_uadd", use_container_width=True):
                    if u_nev.strip() and u_pin.strip():
                        uj_akod = f"AUTO-{u_rsz.strip().upper() or int(datetime.now().timestamp())}"
                        conn = sqlite3.connect(MAIN_DB, timeout=15.0)
                        conn.execute(
                            "INSERT INTO szervizautok (ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod, aktiv, letrehozva) VALUES (?,?,?,?,?,?,1,?)",
                            (_aktiv_ceg_kod(), uj_akod, u_nev.strip(), u_rsz.strip().upper(), u_sof.strip(), u_pin.strip(), datetime.now().strftime("%Y-%m-%d")),
                        )
                        conn.commit()
                        conn.close()
                        biztosits_auto_raktar_helyet(f"auto_{uj_akod}")
                        st.success(f"✅ Új szervizautó rögzítve ({uj_akod} | PIN: {u_pin.strip()})!")
                        st.rerun()
                    else:
                        st.warning("Add meg az új autó nevét és Mobil PIN-kódját!")
    return kiv
