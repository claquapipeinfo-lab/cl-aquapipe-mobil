# -*- coding: utf-8 -*-
import streamlit as st
import json, os
from datetime import datetime

FAJL = os.path.join("Helyi_Adatbazis", "ugyfel_jegyzetek.json")

def _betolt():
    if os.path.exists(FAJL):
        try:
            d = json.loads(open(FAJL, encoding="utf-8").read())
            if isinstance(d, dict): return d
        except Exception: pass
    return {}

def _ment(adat):
    os.makedirs("Helyi_Adatbazis", exist_ok=True)
    open(FAJL, "w", encoding="utf-8").write(json.dumps(adat, ensure_ascii=False, indent=2))

def render_ugyfelkarton(sb, km, ugyfel_lista):
    st.markdown("---")
    st.markdown("<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>\U0001f5c2\ufe0f \u00dcgyf\u00e9lkarton \u00e9s Teljes Munkael\u0151zm\u00e9ny (M\u0171szaki Jegyzetek Szerkeszt\u00e9se / T\u00f6rl\u00e9se)</h4></div>", unsafe_allow_html=True)
    if not ugyfel_lista:
        st.info("M\u00e9g nincs r\u00f6gz\u00edtett \u00fcgyf\u00e9l az \u00fcgyf\u00e9lkartonhoz.")
        return
    op = [f"{u.get('nev', 'N\u00e9vtelen')} ({u.get('cim', 'Nincs c\u00edm')})" for u in ugyfel_lista]
    val = st.selectbox("\U0001f464 V\u00e1lassz \u00fcgyfelet a karton megnyit\u00e1s\u00e1hoz:", op, key="ukm_sel")
    u_kiv = ugyfel_lista[op.index(val)]
    u_nev = str(u_kiv.get("nev", "")).strip()
    u_kulcs = str(u_kiv.get("id") or u_nev)
    jegyzetek = _betolt()
    akt_j = jegyzetek.get(u_kulcs, {"muszaki": "", "kapucsengo": "", "kazan": ""})

    csomagok = [c for c in km.csomagok_betolt(sb) if u_nev and u_nev.lower() in str(c.get("ugyfel", {}).get("nev", "")).lower()]
    naptar = [n for n in km.naptar_betolt(sb) if u_nev and u_nev.lower() in str(n.get("ugyfel", "")).lower()]
    ossz_ert = sum(km.szam_tisztit(c.get("vegosszeg", 0)) for c in csomagok if "SZTORN\u00d3" not in str(c.get("statusz", "")).upper())

    m1, m2, m3 = st.columns(3)
    m1.metric("\U0001f4c1 \u00d6sszes dokumentumcsomag", f"{len(csomagok)} db")
    m2.metric("\U0001f4c5 Napt\u00e1r bejegyz\u00e9s", f"{len(naptar)} db")
    m3.metric("\U0001f4b0 \u00d6sszesített forgalom (Nett\u00f3)", f"{ossz_ert:,} Ft")

    jc1, jc2 = st.columns(2)
    uj_kap = jc1.text_input("Kapucseng\u0151 / Kulcssz\u00e9f / Bejut\u00e1s:", value=str(akt_j.get("kapucsengo", "")), key=f"ukm_kp_{u_kulcs}")
    uj_kaz = jc2.text_input("Kaz\u00e1n / V\u00edzl\u00e1gy\u00edt\u00f3 / Rendszer t\u00edpusa:", value=str(akt_j.get("kazan", "")), key=f"ukm_kz_{u_kulcs}")
    uj_musz = st.text_area("Helysz\u00edni m\u0171szaki jegyzetek (v\u00edz\u00f3ra helye, cs\u0151m\u00e9retek, parkol\u00e1s, egyedi ig\u00e9nyek):", value=str(akt_j.get("muszaki", "")), height=90, key=f"ukm_ms_{u_kulcs}")
    b1, b2 = st.columns([2, 1])
    if b1.button("\U0001f4be \u00dcgyf\u00e9l m\u0171szaki jegyzetek ment\u00e9se", type="primary", use_container_width=True, key=f"ukm_sv_{u_kulcs}"):
        jegyzetek[u_kulcs] = {"kapucsengo": uj_kap, "kazan": uj_kaz, "muszaki": uj_musz, "frissitve": datetime.now().strftime("%Y.%m.%d.")}
        _ment(jegyzetek); st.success("\u2705 \u00dcgyf\u00e9lkarton jegyzetek elmentve!")
    if u_kulcs in jegyzetek and b2.button("\U0001f5d1\ufe0f Jegyzetek t\u00f6rl\u00e9se", use_container_width=True, key=f"ukm_dl_{u_kulcs}"):
        del jegyzetek[u_kulcs]; _ment(jegyzetek); st.rerun()

    if csomagok:
        st.markdown("**\U0001f4cb Kor\u00e1bbi dokumentumcsomagok \u00e9s munkalapok:**")
        st.dataframe([{"Sorsz\u00e1m": c.get("sorszam",""), "D\u00e1tum": c.get("datum",""), "T\u00edpus": c.get("dok_tipus",""), "Nett\u00f3 (Ft)": f"{km.szam_tisztit(c.get('vegosszeg',0)):,}", "St\u00e1tusz": c.get("statusz","")} for c in csomagok], use_container_width=True)
    if naptar:
        st.markdown("**\U0001f4c5 Id\u0151pontok \u00e9s helysz\u00edni kisz\u00e1ll\u00e1sok:**")
        st.dataframe([{"D\u00e1tum": n.get("datum",""), "Id\u0151s\u00e1v": n.get("idosav",""), "Feladat": n.get("feladat",""), "St\u00e1tusz": n.get("statusz","")} for n in naptar], use_container_width=True)
