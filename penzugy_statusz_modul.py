# -*- coding: utf-8 -*-
import streamlit as st
import json, os
from datetime import datetime

FAJL = os.path.join("Helyi_Adatbazis", "uzleti_statuszok.json")
ST_OP = ["\U0001f4dd Kik\u00fcldve / F\u00fcgg\u0151ben", "\u2705 Megrendelve / Kivitelez\u00e9s alatt", "\U0001f3c1 Teljes\u00edtve / Sz\u00e1ml\u00e1zva", "\U0001f4b0 Kifizetve / Lez\u00e1rva", "\u274c Elutas\u00edtva"]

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

def render_statusz_panel(sb, km, telj_nezet=False):
    csomagok = [c for c in km.csomagok_betolt(sb) if "SZTORN\u00d3" not in str(c.get("statusz", "")).upper()]
    if not csomagok: return
    st_adat = _betolt()
    with st.expander("\U0001f4ca \u00c1raj\u00e1nlat - Megrendel\u00e9s St\u00e1tuszk\u00f6vet\u0151 \u00e9s Bev\u00e9teli \u00c1ttekint\u0151 (Szerkeszt\u00e9s / T\u00f6rl\u00e9s)", expanded=telj_nezet):
        ossz_megrend = sum(km.szam_tisztit(c.get("vegosszeg", 0)) for c in csomagok if st_adat.get(c.get("sorszam",""), {}).get("allapot", ST_OP[0]).startswith(("\u2705", "\U0001f3c1", "\U0001f4b0")))
        ossz_kifiz = sum(int(st_adat.get(c.get("sorszam",""), {}).get("befizetve", 0)) for c in csomagok)
        ossz_fugg = sum(km.szam_tisztit(c.get("vegosszeg", 0)) for c in csomagok if st_adat.get(c.get("sorszam",""), {}).get("allapot", ST_OP[0]).startswith("\U0001f4dd"))
        m1, m2, m3 = st.columns(3)
        m1.metric("\u2705 Megrendelt munk\u00e1k (Nett\u00f3)", f"{ossz_megrend:,} Ft")
        m2.metric("\U0001f4b0 R\u00f6gz\u00edtett befizet\u00e9s", f"{ossz_kifiz:,} Ft")
        m3.metric("\U0001f4dd F\u00fcgg\u0151 aj\u00e1nlatok", f"{ossz_fugg:,} Ft")
        op = [f"{c.get('sorszam','')} - {c.get('ugyfel',{}).get('nev','')} ({km.szam_tisztit(c.get('vegosszeg',0)):,} Ft) [{st_adat.get(c.get('sorszam',''), {}).get('allapot', ST_OP[0])}]" for c in csomagok]
        val = st.selectbox("\U0001f50d V\u00e1lassz csomagot a st\u00e1tusz szerkeszt\u00e9s\u00e9hez:", op, key=f"psm_sel_{telj_nezet}")
        c_kiv = csomagok[op.index(val)]
        ssz = c_kiv.get("sorszam", "")
        akt = st_adat.get(ssz, {"allapot": ST_OP[0], "befizetve": 0, "hatarido": "", "megjegyzes": ""})
        c1, c2, c3 = st.columns([2, 1, 1])
        uj_all = c1.selectbox("Munka \u00e1llapota:", ST_OP, index=ST_OP.index(akt.get("allapot", ST_OP[0])) if akt.get("allapot", ST_OP[0]) in ST_OP else 0, key=f"psm_al_{ssz}_{telj_nezet}")
        uj_bef = c2.number_input("Befizetett \u00f6sszeg (Ft):", min_value=0, value=int(akt.get("befizetve", 0)), step=5000, key=f"psm_bf_{ssz}_{telj_nezet}")
        uj_hat = c3.text_input("Hat\u00e1rid\u0151:", value=str(akt.get("hatarido", "")), key=f"psm_ht_{ssz}_{telj_nezet}")
        uj_mj = st.text_input("P\u00e9nz\u00fcgyi / kivitelez\u00e9si megjegyz\u00e9s:", value=str(akt.get("megjegyzes", "")), key=f"psm_mj_{ssz}_{telj_nezet}")
        b1, b2 = st.columns([2, 1])
        if b1.button("\U0001f4be St\u00e1tusz \u00e9s befizet\u00e9s ment\u00e9se", type="primary", use_container_width=True, key=f"psm_sv_{ssz}_{telj_nezet}"):
            st_adat[ssz] = {"allapot": uj_all, "befizetve": int(uj_bef), "hatarido": uj_hat, "megjegyzes": uj_mj, "frissitve": datetime.now().strftime("%Y.%m.%d.")}
            _ment(st_adat); st.success("\u2705 St\u00e1tusz elmentve!"); st.rerun()
        if ssz in st_adat and b2.button("\U0001f5d1\ufe0f St\u00e1tusz t\u00f6rl\u00e9se", use_container_width=True, key=f"psm_dl_{ssz}_{telj_nezet}"):
            del st_adat[ssz]; _ment(st_adat); st.rerun()
        if telj_nezet:
            sorok = [{"Sorsz\u00e1m": c.get("sorszam",""), "\u00dcgyf\u00e9l": c.get("ugyfel",{}).get("nev",""), "Nett\u00f3 (Ft)": f"{km.szam_tisztit(c.get('vegosszeg',0)):,}", "\u00c1llapot": st_adat.get(c.get("sorszam",""), {}).get("allapot", ST_OP[0]), "Befizetve (Ft)": f"{int(st_adat.get(c.get('sorszam',''), {}).get('befizetve', 0)):,}", "Hat\u00e1rid\u0151": st_adat.get(c.get("sorszam",""), {}).get("hatarido", "")} for c in csomagok]
            st.dataframe(sorok, use_container_width=True)
