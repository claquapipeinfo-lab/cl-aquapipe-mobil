# -*- coding: utf-8 -*-
import json, os, sqlite3
from datetime import datetime
import streamlit as st

KAPCSOLAT_FAJL = "mobil_auto_kapcsolat.json"
MAIN_DB = "cl_aquapipe.db"

def _mentett_auto_betolt() -> dict:
    if os.path.exists(KAPCSOLAT_FAJL):
        try:
            with open(KAPCSOLAT_FAJL, "r", encoding="utf-8") as f:
                adat = json.load(f)
                if adat.get("auto_kod") and adat.get("ceg_kod"):
                    return adat
        except Exception:
            pass
    return {}

def _mentett_auto_ment(adat: dict):
    with open(KAPCSOLAT_FAJL, "w", encoding="utf-8") as f:
        json.dump(adat, f, ensure_ascii=False, indent=2)

def ellenoriz_mobil_auto_kapcsolatot():
    mentett = _mentett_auto_betolt()
    if mentett:
        st.session_state["aktiv_ceg_kod"] = mentett["ceg_kod"]
        st.session_state["aktiv_auto_kod"] = mentett["auto_kod"]
        st.session_state["aktiv_szervizauto_hely"] = mentett["hely_kod"]
        st.session_state["aktiv_szervizauto_nev"] = f"🚐 {mentett['megnevezes']} [{mentett['rendszam']}]"
        return mentett

    st.markdown(
        "<div style='background:#0E294B;border:2px solid #D4AF37;border-radius:14px;padding:18px;margin-bottom:14px;'>"
        "<h2 style='color:#D4AF37;margin-top:0;'>🚐 Terepi Szervizautó Csatlakoztatása</h2>"
        "<p style='color:#FFFFFF;font-size:14px;'>Adja meg a vállalati kódot és a központban ehhez a szervizautóhoz rendelt <b>Mobil PIN-kódot</b>. "
        "A készülék ezt követően valós időben csak ennek az autónak a saját raktárkészletét, munkalapjait és csatornáját kezeli.</p></div>",
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2)
    ck = c1.text_input("🏢 Vállalati Kód (CEG_KOD):", value="CLAQUAPIPE-01", key="mob_kapu_ceg").strip().upper()
    pin = c2.text_input("🔐 Szervizautó Mobil PIN-kód:", type="password", placeholder="pl. 199009", key="mob_kapu_pin").strip()

    if st.button("🚀 Szervizautó Összekapcsolása Valós Időben", type="primary", use_container_width=True, key="mob_kapu_btn"):
        if os.path.exists(MAIN_DB):
            conn = sqlite3.connect(MAIN_DB, timeout=15.0)
            osszes = conn.execute(
                "SELECT id, ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod FROM szervizautok WHERE aktiv = 1 AND ceg_kod = ? ORDER BY id ASC",
                (ck,),
            ).fetchall()
            conn.close()
            talalt = None
            for idx, r in enumerate(osszes):
                if str(r[6] or "").strip() == pin:
                    hely_k = "szervizauto" if idx == 0 else f"auto_{r[2]}"
                    talalt = {
                        "ceg_kod": r[1],
                        "auto_kod": r[2],
                        "megnevezes": r[3],
                        "rendszam": r[4] or "-",
                        "sofor_nev": r[5] or "-",
                        "pin_kod": r[6],
                        "hely_kod": hely_k,
                        "csatlakoztatva": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }
                    break
            if talalt:
                _mentett_auto_ment(talalt)
                st.success(f"✅ Sikeres csatlakozás: {talalt['megnevezes']} [{talalt['rendszam']}] ({talalt['auto_kod']})!")
                st.rerun()
            else:
                st.error("❌ Hibás Cégkód vagy Szervizautó Mobil PIN-kód! Ellenőrizze a PC Központban / Központi Raktárban rögzített PIN-kódot.")
    st.stop()
