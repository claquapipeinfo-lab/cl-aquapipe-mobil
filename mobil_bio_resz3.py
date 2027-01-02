# -*- coding: utf-8 -*-
import sqlite3
from datetime import datetime
import streamlit as st

def ellenoriz_mobil_auto_kapcsolatot_pro() -> dict:
    from mobil_biometria_pin_modul import _auto_hitelesit, _keszulek_tarolo_hid
    from mobil_bio_resz2 import render_biometria_szenzor_gomb

    qp = st.query_params
    reg_ck = str(qp.get("reg_ck", "") or qp.get("ck", "")).strip().upper()
    reg_ak = str(qp.get("reg_ak", "") or qp.get("ak", "")).strip().upper()
    reg_pk = str(qp.get("reg_pk", "") or qp.get("pk", "")).strip()
    bio_ok = str(qp.get("bio_ok", "")).strip() == "1"

    if st.session_state.get("mobil_belepett") and st.session_state.get("mobil_auto_adat"):
        adat = st.session_state["mobil_auto_adat"]
        b1, b2 = st.columns([4.5, 1.5])
        b1.caption(f"🏢 Csatorna: **{adat.get('ceg_kod','-')}** | 🚐 Aktív jármű: **{adat.get('megnevezes','-')}** (`{adat.get('auto_kod','-')}`)")
        if b2.button("🔒 Zárolás / Kilépés", key="m_kapu_logout_pro", use_container_width=True):
            st.session_state["mobil_belepett"] = False
            if "bio_ok" in st.query_params:
                del st.query_params["bio_ok"]
            st.rerun()
        return adat

    if not (reg_ck and reg_ak):
        _keszulek_tarolo_hid(csak_ujratolt=True)

    if reg_ck and reg_ak:
        if bio_ok:
            res = _auto_hitelesit(reg_ck, reg_ak, reg_pk)
            if res.get("ok"):
                st.session_state["mobil_belepett"] = True
                st.session_state["mobil_auto_adat"] = res
                st.session_state["aktiv_ceg_kod"] = res["ceg_kod"]
                st.session_state["aktiv_auto_kod"] = res["auto_kod"]
                st.session_state["aktiv_szervizauto_hely"] = res["hely_kod"]
                return res
            else:
                st.error(res.get("hiba", "❌ A Mobil PIN-kód megváltozott! Add meg az új PIN-t."))

        st.markdown(
            f"<div style='max-width:480px;margin:20px auto;padding:22px;border-radius:16px;background:#0F2E54;border:2px solid #D4AF37;text-align:center;'>"
            f"<h2 style='color:#D4AF37;margin-top:0;'>👆 CL-AquaPipe Biometrikus Belépés</h2>"
            f"<p style='color:#E2E8F0;font-size:14px;'>Regisztrált készülék: <b>{reg_ck}</b> | Szervizautó: <b>{reg_ak}</b></p></div>",
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns([1, 2, 1])
        with c2:
            render_biometria_szenzor_gomb(reg_ak)
            with st.expander("🔑 Gyors PIN-kódos feloldás / Másik szervizautó", expanded=False):
                gyors_pin = st.text_input("🔐 Aktuális Mobil PIN-kód:", type="password", max_chars=8, key="m_bio_gyors_pin")
                if st.button("🔓 Feloldás PIN-kóddal", type="primary", use_container_width=True, key="m_bio_pin_btn"):
                    res = _auto_hitelesit(reg_ck, reg_ak, gyors_pin)
                    if res.get("ok"):
                        st.session_state["mobil_belepett"] = True
                        st.session_state["mobil_auto_adat"] = res
                        st.session_state["aktiv_ceg_kod"] = res["ceg_kod"]
                        st.session_state["aktiv_auto_kod"] = res["auto_kod"]
                        st.session_state["aktiv_szervizauto_hely"] = res["hely_kod"]
                        _keszulek_tarolo_hid({"ceg_kod": reg_ck, "auto_kod": reg_ak, "pin_kod": gyors_pin.strip()})
                        st.rerun()
                    else:
                        st.error(res.get("hiba", "Hibás PIN-kód!"))
                if st.button("🔄 Másik cégkód / szervizautó regisztrálása", use_container_width=True, key="m_bio_reset_btn"):
                    _keszulek_tarolo_hid(torles=True)
                    st.query_params.clear()
                    st.rerun()
        st.stop()

    st.markdown(
        "<div style='max-width:480px;margin:20px auto;padding:22px;border-radius:16px;background:#0F2E54;border:2px solid #D4AF37;text-align:center;'>"
        "<h2 style='color:#D4AF37;margin-top:0;'>🚐 CL-AquaPipe Terepi Belépés</h2>"
        "<p style='color:#E2E8F0;font-size:14px;'>Első belépés: add meg egyszer az adatokat. Ezután a készülék már csak az <b>ujjlenyomatodat</b> kéri!</p></div>",
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        be_ck = st.text_input("🏢 Cégkód / Csatorna:", value="CLAQUAPIPE-01", key="m_kapu_ck_pro")
        be_ak = st.text_input("🚐 Szervizautó kód vagy rendszám:", placeholder="pl. PIC-107 vagy AUTO-01", key="m_kapu_ak_pro")
        be_pk = st.text_input("🔐 Mobil PIN-kód:", type="password", max_chars=8, key="m_kapu_pk_pro")
        if st.button("🔓 BEJELENTKEZÉS ÉS KÉSZÜLÉK REGISZTRÁLÁSA", type="primary", use_container_width=True, key="m_kapu_btn_pro"):
            res = _auto_hitelesit(be_ck, be_ak, be_pk)
            if res.get("ok"):
                st.session_state["mobil_belepett"] = True
                st.session_state["mobil_auto_adat"] = res
                st.session_state["aktiv_ceg_kod"] = res["ceg_kod"]
                st.session_state["aktiv_auto_kod"] = res["auto_kod"]
                st.session_state["aktiv_szervizauto_hely"] = res["hely_kod"]
                _keszulek_tarolo_hid({"ceg_kod": res["ceg_kod"], "auto_kod": res["auto_kod"], "pin_kod": be_pk.strip()})
                st.rerun()
            else:
                st.error(res.get("hiba", "Sikertelen belépés!"))
    st.stop()

def render_admin_mobil_pin_panel(key_prefix: str = "adm_pin"):
    from mobil_biometria_pin_modul import MAIN_DB, _aktiv_ceg_kod_leker, flotta_szinkron_felhobe

    st.divider()
    with st.expander("🔐 Szervizautók & Mobil PIN-kódok Kezelése (Azonnali 2-irányú PC ↔ Mobil Szinkron)", expanded=False):
        st.caption("A Mobil PIN-kód azonosítja a terepi szervizautót, elkülöníti a saját raktárkészletét és védi a céges csatornát. Mentés után azonnal az új PIN lép érvénybe!")
        ck = _aktiv_ceg_kod_leker()
        conn = sqlite3.connect(MAIN_DB, timeout=15.0)
        conn.execute("""CREATE TABLE IF NOT EXISTS szervizautok (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ceg_kod TEXT, auto_kod TEXT,
            megnevezes TEXT, rendszam TEXT, sofor_nev TEXT, pin_kod TEXT, aktiv INTEGER DEFAULT 1, letrehozva TEXT
        )""")
        rows = conn.execute(
            "SELECT id, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod FROM szervizautok WHERE aktiv = 1 AND ceg_kod = ? ORDER BY id ASC",
            (ck,),
        ).fetchall()
        conn.close()

        for r in rows:
            aid, akod, ameg, arend, asof, apin = r
            with st.container(border=True):
                c1, c2, c3, c4, c5 = st.columns([1.8, 1.3, 1.5, 1.2, 1.2])
                n_meg = c1.text_input("Jármű neve:", value=str(ameg or ""), key=f"{key_prefix}_meg_{aid}")
                n_rsz = c2.text_input("Rendszám:", value=str(arend or ""), key=f"{key_prefix}_rsz_{aid}")
                n_sof = c3.text_input("Sofőr:", value=str(asof or ""), key=f"{key_prefix}_sof_{aid}")
                n_pin = c4.text_input("Mobil PIN:", value=str(apin or ""), max_chars=8, key=f"{key_prefix}_pin_{aid}")
                c5.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                if c5.button("💾 PIN Mentése", key=f"{key_prefix}_save_{aid}", type="primary", use_container_width=True):
                    if not n_pin.strip():
                        st.error("A Mobil PIN-kód nem lehet üres!")
                    else:
                        c_u = sqlite3.connect(MAIN_DB, timeout=15.0)
                        c_u.execute(
                            "UPDATE szervizautok SET megnevezes=?, rendszam=?, sofor_nev=?, pin_kod=? WHERE id=?",
                            (n_meg.strip(), n_rsz.strip().upper(), n_sof.strip(), n_pin.strip(), aid),
                        )
                        c_u.commit()
                        c_u.close()
                        flotta_szinkron_felhobe(ck)
                        st.success(f"✅ {n_meg.strip()} új Mobil PIN-kódja ({n_pin.strip()}) azonnal érvénybe lépett!")
                        st.rerun()

        st.markdown("**➕ Új Szervizautó & Mobil PIN hozzáadása (üres raktárkészlettel indul):**")
        u1, u2, u3, u4, u5 = st.columns([1.8, 1.3, 1.5, 1.2, 1.2])
        u_meg = u1.text_input("Új jármű neve:", placeholder="pl. 02-es Szervizautó", key=f"{key_prefix}_umeg")
        u_rsz = u2.text_input("Rendszám:", placeholder="pl. XYZ-987", key=f"{key_prefix}_ursz")
        u_sof = u3.text_input("Sofőr neve:", placeholder="pl. Kiss Péter", key=f"{key_prefix}_usof")
        u_pin = u4.text_input("Mobil PIN:", value="2468", max_chars=8, key=f"{key_prefix}_upin")
        u5.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
        if u5.button("➕ Hozzáadás", key=f"{key_prefix}_uadd", use_container_width=True):
            if u_meg.strip() and u_pin.strip():
                uj_akod = f"AUTO-{u_rsz.strip().upper() or int(datetime.now().timestamp())}"
                c_i = sqlite3.connect(MAIN_DB, timeout=15.0)
                c_i.execute(
                    "INSERT INTO szervizautok (ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod, aktiv, letrehozva) VALUES (?,?,?,?,?,?,1,?)",
                    (ck, uj_akod, u_meg.strip(), u_rsz.strip().upper(), u_sof.strip(), u_pin.strip(), datetime.now().strftime("%Y-%m-%d")),
                )
                c_i.commit()
                c_i.close()
                flotta_szinkron_felhobe(ck)
                st.success(f"✅ Új szervizautó rögzítve ({uj_akod} | PIN: {u_pin.strip()}) üres raktárkészlettel!")
                st.rerun()
            else:
                st.warning("Add meg az új jármű nevét és a Mobil PIN-kódját!")
