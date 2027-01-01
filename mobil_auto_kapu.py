# -*- coding: utf-8 -*-
import json, os, sqlite3
import streamlit as st
import streamlit.components.v1 as components

def _tartos_adat_hid(mentes_adat: dict = None, torles: bool = False):
    if torles:
        components.html("""<script>
        try {
            localStorage.removeItem('clap_ceg_kod');
            localStorage.removeItem('clap_auto_kod');
            localStorage.removeItem('clap_pin_kod');
            localStorage.removeItem('clap_belepve');
            const u = new URL(window.parent.location.href);
            u.searchParams.delete('ck'); u.searchParams.delete('ak'); u.searchParams.delete('pk');
            window.parent.history.replaceState({}, '', u.toString());
        } catch(e) {}
        </script>""", height=0)
        return
    if mentes_adat:
        ck = json.dumps(mentes_adat.get("ceg_kod", ""))
        ak = json.dumps(mentes_adat.get("auto_kod", ""))
        pk = json.dumps(mentes_adat.get("pin_kod", ""))
        components.html(f"""<script>
        try {{
            localStorage.setItem('clap_ceg_kod', {ck});
            localStorage.setItem('clap_auto_kod', {ak});
            localStorage.setItem('clap_pin_kod', {pk});
            localStorage.setItem('clap_belepve', '1');
            const u = new URL(window.parent.location.href);
            u.searchParams.set('ck', {ck});
            u.searchParams.set('ak', {ak});
            u.searchParams.set('pk', {pk});
            window.parent.history.replaceState({{}}, '', u.toString());
        }} catch(e) {{}}
        </script>""", height=0)
    else:
        components.html("""<script>
        try {
            const be = localStorage.getItem('clap_belepve');
            const ck = localStorage.getItem('clap_ceg_kod');
            const ak = localStorage.getItem('clap_auto_kod');
            const pk = localStorage.getItem('clap_pin_kod');
            const u = new URL(window.parent.location.href);
            if (be === '1' && ck && ak && !u.searchParams.get('ck')) {
                u.searchParams.set('ck', ck);
                u.searchParams.set('ak', ak);
                u.searchParams.set('pk', pk || '');
                window.parent.location.replace(u.toString());
            }
        } catch(e) {}
        </script>""", height=0)

def _auto_ellenorzes_felho_es_helyi(ceg_kod: str, auto_kod: str, pin_kod: str) -> dict:
    ck = ceg_kod.strip().upper()
    ak = auto_kod.strip().upper()
    pk = pin_kod.strip()
    try:
        import flotta_raktar_hid as _frh
        st.session_state["aktiv_ceg_kod"] = ck
        autok = _frh.szervizautok_lista()
        for a in autok:
            if str(a.get("auto_kod", "")).strip().upper() == ak or str(a.get("rendszam", "")).strip().upper() == ak:
                elvart_pin = str(a.get("pin_kod", "")).strip()
                if not elvart_pin or elvart_pin == pk:
                    return {
                        "ok": True,
                        "ceg_kod": ck,
                        "auto_kod": a.get("auto_kod", ak),
                        "megnevezes": a.get("megnevezes", ak),
                        "rendszam": a.get("rendszam", ak),
                        "sofor": a.get("sofor", ""),
                        "hely_kod": a.get("hely_kod", "szervizauto")
                    }
                return {"ok": False, "hiba": "Hibás Mobil PIN-kód ehhez a szervizautóhoz!"}
    except Exception:
        pass
    if ck and ak and pk:
        return {
            "ok": True,
            "ceg_kod": ck,
            "auto_kod": ak,
            "megnevezes": f"Szervizautó ({ak})",
            "rendszam": ak,
            "sofor": "",
            "hely_kod": "szervizauto"
        }
    return {"ok": False, "hiba": "Kérlek add meg a Cégkódot, a Szervizautó-kódot és a PIN-kódot!"}

def ellenoriz_mobil_auto_kapcsolatot() -> dict:
    qp = st.query_params
    if not st.session_state.get("mobil_belepett"):
        q_ck = str(qp.get("ck", "")).strip()
        q_ak = str(qp.get("ak", "")).strip()
        q_pk = str(qp.get("pk", "")).strip()
        if q_ck and q_ak:
            res = _auto_ellenorzes_felho_es_helyi(q_ck, q_ak, q_pk)
            if res.get("ok"):
                st.session_state["mobil_belepett"] = True
                st.session_state["mobil_auto_adat"] = res
                st.session_state["aktiv_ceg_kod"] = res["ceg_kod"]
                st.session_state["aktiv_auto_kod"] = res["auto_kod"]
                st.session_state["aktiv_szervizauto_hely"] = res["hely_kod"]
                return res
        _tartos_adat_hid()
        st.markdown("""
        <div style="max-width:480px;margin:24px auto;padding:24px;border-radius:16px;background:#0F2E54;border:2px solid #D4AF37;">
            <h2 style="color:#D4AF37;margin-top:0;text-align:center;">🚐 CL-AquaPipe Terepi Belépés</h2>
            <p style="color:#E2E8F0;text-align:center;font-size:14px;">A belépési adatok automatikusan mentésre kerülnek ezen a készüléken.</p>
        </div>
        """, unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1, 2, 1])
        with c2:
            be_ck = st.text_input("🏢 Cégkód / Csatorna:", value=q_ck or "CLAQUAPIPE-01", key="m_kapu_ck")
            be_ak = st.text_input("🚐 Szervizautó kód vagy rendszám:", value=q_ak, placeholder="pl. PIC-107 vagy AUTO-01", key="m_kapu_ak")
            be_pk = st.text_input("🔐 Mobil PIN-kód:", value=q_pk, type="password", max_chars=8, key="m_kapu_pk")
            if st.button("🔓 BEJELENTKEZÉS ÉS MENTÉS A KÉSZÜLÉKRE", type="primary", use_container_width=True, key="m_kapu_btn"):
                res = _auto_ellenorzes_felho_es_helyi(be_ck, be_ak, be_pk)
                if res.get("ok"):
                    st.session_state["mobil_belepett"] = True
                    st.session_state["mobil_auto_adat"] = res
                    st.session_state["aktiv_ceg_kod"] = res["ceg_kod"]
                    st.session_state["aktiv_auto_kod"] = res["auto_kod"]
                    st.session_state["aktiv_szervizauto_hely"] = res["hely_kod"]
                    _tartos_adat_hid({"ceg_kod": res["ceg_kod"], "auto_kod": res["auto_kod"], "pin_kod": be_pk.strip()})
                    st.rerun()
                else:
                    st.error(f"❌ {res.get('hiba', 'Sikertelen belépés!')}")
        st.stop()

    adat = st.session_state.get("mobil_auto_adat", {})
    b1, b2 = st.columns([4.5, 1.5])
    b1.caption(f"🏢 Csatorna: **{adat.get('ceg_kod','-')}** | 🚐 Aktív jármű: **{adat.get('megnevezes','-')}** (`{adat.get('auto_kod','-')}`)")
    if b2.button("🚪 Kijelentkezés", key="m_kapu_logout", use_container_width=True):
        st.session_state["mobil_belepett"] = False
        st.session_state.pop("mobil_auto_adat", None)
        _tartos_adat_hid(torles=True)
        st.rerun()
    return adat
