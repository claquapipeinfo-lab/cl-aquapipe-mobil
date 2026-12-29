# -*- coding: utf-8 -*-
import streamlit as st
import json, os
from datetime import datetime

FAJL = os.path.join("Helyi_Adatbazis", "helyszini_felmeresek.json")

def _betolt():
    if os.path.exists(FAJL):
        try:
            d = json.loads(open(FAJL, encoding="utf-8").read())
            if isinstance(d, list): return d
        except Exception: pass
    return []

def _ment(lista):
    os.makedirs("Helyi_Adatbazis", exist_ok=True)
    open(FAJL, "w", encoding="utf-8").write(json.dumps(lista, ensure_ascii=False, indent=2))

def render_felmeres_atadas(sb, km, pu):
    if pu.get("lepes") != 2: return
    with st.expander("\U0001f4cb Helysz\u00edni Felm\u00e9r\u00e9s \u00e9s Kor\u00e1bbi Csomagok \u00c1tv\u00e9tele - Szerkeszt\u00e9s", expanded=False):
        csomagok = km.csomagok_betolt(sb)
        sajat_felm = _betolt()
        forras_op = ["-- V\u00e1lassz mentett felm\u00e9r\u00e9st / csomagot --"]
        for f in sajat_felm: forras_op.append(f"[Felm\u00e9r\u00e9s] {f.get('datum','')} - {f.get('ugyfel_nev','N\u00e9vtelen')} ({len(f.get('tetelek',[]))} t\u00e9tel)")
        for c in csomagok:
            if c.get("tetelek"): forras_op.append(f"[Csomag] {c.get('sorszam','')} - {c.get('ugyfel',{}).get('nev','')} ({c.get('dok_tipus','')})")
        c1, c2 = st.columns([3, 1])
        val = c1.selectbox("\U0001f4c2 Forr\u00e1s kiv\u00e1laszt\u00e1sa:", forras_op, key="fam_forras_sel")
        if c2.button("\u2795 \u00daj felm\u00e9r\u00e9s r\u00f6gz\u00edt\u00e9se", use_container_width=True, key="fam_uj_btn"):
            sajat_felm.insert(0, {"id": datetime.now().strftime("%Y%m%d%H%M%S"), "datum": datetime.now().strftime("%Y.%m.%d."), "ugyfel_nev": pu.get("ugyfel", {}).get("nev", "\u00daj \u00fcgyf\u00e9l"), "megjegyzes": "", "tetelek": [{"T\u00edpus": "Anyag", "Megnevez\u00e9s": "5 r\u00e9teg\u0171 alubet\u00e9tes cs\u0151 20x2", "Mennyis\u00e9g": 10, "Egys\u00e9g": "fm", "Egys\u00e9g\u00e1r": 1200, "\u00d6sszesen": 12000}]}); _ment(sajat_felm); st.rerun()
        if val.startswith("[Felm\u00e9r\u00e9s]"):
            idx = forras_op.index(val) - 1; akt = sajat_felm[idx]
            fc1, fc2, fc3 = st.columns([2, 2, 1])
            uj_unev = fc1.text_input("\u00dcgyf\u00e9l / Helysz\u00edn neve:", value=akt.get("ugyfel_nev", ""), key=f"fam_un_{akt['id']}")
            uj_megj = fc2.text_input("Megjegyz\u00e9s:", value=akt.get("megjegyzes", ""), key=f"fam_mj_{akt['id']}")
            if fc3.button("\U0001f5d1\ufe0f T\u00f6rl\u00e9s", use_container_width=True, key=f"fam_del_{akt['id']}"): sajat_felm.pop(idx); _ment(sajat_felm); st.rerun()
            tetelek = akt.get("tetelek", [])
            for ti, t in enumerate(tetelek):
                tc1, tc2, tc3, tc4, tc5 = st.columns([1.2, 3, 1, 1.2, 0.6])
                tip_l = ["Anyag", "Munkad\u00edj", "Kisz\u00e1ll\u00e1s"]
                t["T\u00edpus"] = tc1.selectbox("T", tip_l, index=tip_l.index(t.get("T\u00edpus", "Anyag")) if t.get("T\u00edpus", "Anyag") in tip_l else 0, key=f"fam_tt_{akt['id']}_{ti}", label_visibility="collapsed")
                t["Megnevez\u00e9s"] = tc2.text_input("N", value=str(t.get("Megnevez\u00e9s", "")), key=f"fam_tn_{akt['id']}_{ti}", label_visibility="collapsed")
                t["Mennyis\u00e9g"] = tc3.number_input("M", min_value=0.1, value=float(t.get("Mennyis\u00e9g", 1)), step=1.0, key=f"fam_tm_{akt['id']}_{ti}", label_visibility="collapsed")
                t["Egys\u00e9g\u00e1r"] = tc4.number_input("A", min_value=0, value=int(km.szam_tisztit(t.get("Egys\u00e9g\u00e1r", 0))), step=100, key=f"fam_ta_{akt['id']}_{ti}", label_visibility="collapsed")
                t["\u00d6sszesen"] = int(round(float(t["Mennyis\u00e9g"]) * int(t["Egys\u00e9g\u00e1r"])))
                if tc5.button("\u274c", key=f"fam_td_{akt['id']}_{ti}"): tetelek.pop(ti); _ment(sajat_felm); st.rerun()
            b1, b2, b3 = st.columns([1, 1, 1.5])
            if b1.button("\u2795 \u00daj sor", use_container_width=True, key=f"fam_addt_{akt['id']}"): tetelek.append({"T\u00edpus": "Anyag", "Megnevez\u00e9s": "\u00daj t\u00e9tel", "Mennyis\u00e9g": 1, "Egys\u00e9g": "db", "Egys\u00e9g\u00e1r": 0, "\u00d6sszesen": 0}); _ment(sajat_felm); st.rerun()
            if b2.button("\U0001f4be Ment\u00e9s", use_container_width=True, key=f"fam_sav_{akt['id']}"): akt["ugyfel_nev"] = uj_unev; akt["megjegyzes"] = uj_megj; akt["tetelek"] = tetelek; _ment(sajat_felm); st.success("\u2705 Elmentve!")
            if b3.button("\U0001f4e5 \u00c1tv\u00e9tel az \u00c1raj\u00e1nlatba", type="primary", use_container_width=True, key=f"fam_push_{akt['id']}"):
                for t in tetelek: pu.setdefault("tetelek", []).append(dict(t))
                if uj_unev and not pu.get("ugyfel", {}).get("nev"): pu.setdefault("ugyfel", {})["nev"] = uj_unev
                st.success(f"\u2705 {len(tetelek)} db t\u00e9tel \u00e1tadva!"); st.rerun()
        elif val.startswith("[Csomag]"):
            cs_idx = forras_op.index(val) - 1 - len(sajat_felm); cs_lista = [c for c in csomagok if c.get("tetelek")]
            if 0 <= cs_idx < len(cs_lista):
                cs_kiv = cs_lista[cs_idx]
                if st.button("\U0001f4e5 Csomag t\u00e9teleinek m\u00e1sol\u00e1sa", type="primary", use_container_width=True, key="fam_push_cs"):
                    for t in cs_kiv.get("tetelek", []): pu.setdefault("tetelek", []).append(dict(t))
                    st.success(f"\u2705 {len(cs_kiv.get('tetelek', []))} db t\u00e9tel \u00e1tm\u00e1solva!"); st.rerun()
