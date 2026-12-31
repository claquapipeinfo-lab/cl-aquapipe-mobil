# -*- coding: utf-8 -*-
import json, os, sqlite3
import streamlit as st

_MENTETT_AUTO_FAJL = ".aktiv_szervizauto_cache.json"

def _biztosit_tabla(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS szervizautok (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ceg_kod TEXT DEFAULT 'CLAQUAPIPE-01',
            auto_kod TEXT,
            megnevezes TEXT,
            rendszam TEXT,
            sofor_nev TEXT,
            pin_kod TEXT,
            aktiv INTEGER DEFAULT 1
        )
    """)
    if conn.execute("SELECT COUNT(*) FROM szervizautok").fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO szervizautok (ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod, aktiv) VALUES (?, ?, ?, ?, ?, ?, 1)",
            ("CLAQUAPIPE-01", "AUTO-PIC-107", "Saját kocsi", "PIC-107", "Szabó László", "199009"),
        )
    conn.commit()

def _mentett_auto_betolt():
    if os.path.exists(_MENTETT_AUTO_FAJL):
        try:
            return json.load(open(_MENTETT_AUTO_FAJL, encoding="utf-8"))
        except Exception:
            return None
    return None

def _mentett_auto_ment(auto_obj):
    try:
        json.dump(auto_obj, open(_MENTETT_AUTO_FAJL, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass

def ellenoriz_mobil_auto_kapcsolatot():
    if st.session_state.get("mobil_aktiv_auto"):
        return st.session_state["mobil_aktiv_auto"]

    mentett = _mentett_auto_betolt()
    if mentett and mentett.get("pin_kod"):
        st.session_state["mobil_aktiv_auto"] = mentett
        return mentett

    st.markdown(
        "<div style='background:#0E294B;border:2px solid #D4AF37;border-radius:14px;padding:18px;margin-bottom:14px;'>"
        "<h2 style='color:#D4AF37;margin:0 0 6px 0;'>🚐 Terepi Szervizautó Csatlakoztatása</h2>"
        "<p style='color:#FFFFFF;margin:0;font-size:14px;'>Adja meg a <b>Vállalati Kódot</b> és a szervizautó <b>Mobil PIN-kódját</b>. "
        "A készülék ezt követően megjegyzi a járművet és valós időben szinkronizál a központtal.</p></div>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        ck = st.text_input("🏢 Vállalati Kód (CEG_KOD):", value="CLAQUAPIPE-01", key="mob_kapu_ceg")
    with c2:
        pin = st.text_input("🔐 Szervizautó Mobil PIN-kód:", type="password", placeholder="Pl. 199009", key="mob_kapu_pin")

    if st.button("🔗 Szervizautó Összekapcsolása Valós Időben", type="primary", use_container_width=True):
        conn = sqlite3.connect("cl_aquapipe.db")
        _biztosit_tabla(conn)
        sorok = conn.execute(
            "SELECT id, ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod FROM szervizautok WHERE aktiv = 1 AND ceg_kod = ?",
            (ck.strip().upper(),),
        ).fetchall()
        conn.close()
        talalat = next((r for r in sorok if str(r[6]).strip() == str(pin).strip()), None)
        if talalat:
            auto_obj = {
                "id": talalat[0], "ceg_kod": talalat[1], "auto_kod": talalat[2],
                "megnevezes": talalat[3], "rendszam": talalat[4], "sofor_nev": talalat[5], "pin_kod": talalat[6],
            }
            _mentett_auto_ment(auto_obj)
            st.session_state["mobil_aktiv_auto"] = auto_obj
            st.rerun()
        else:
            st.error("❌ Hibás Vállalati Kód vagy Mobil PIN-kód! (Alapértelmezett: CLAQUAPIPE-01 / 199009)")

    st.stop()
