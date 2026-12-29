# -*- coding: utf-8 -*-
import streamlit as st
import json, os
from datetime import datetime, date, timedelta

FAJL = os.path.join("Helyi_Adatbazis", "karbantartasi_naplo.json")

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

def render_karbantartas_naplo(sb, km):
    st.markdown("---")
    st.markdown("<div class='kartya-doboz'><h4 style='color:#D4AF37;margin:0;'>\U0001f6e0\ufe0f Egyedi Karbantart\u00e1si Napl\u00f3 \u00e9s Garanci\u00e1lis Eml\u00e9keztet\u0151 (Szerkeszt\u00e9s / T\u00f6rl\u00e9s)</h4></div>", unsafe_allow_html=True)
    lista = _betolt()
    ma = date.today()
    esedekes_db = 0
    for x in lista:
        try:
            d_obj = date.fromisoformat(str(x.get("esedekes", ""))[:10])
            if (d_obj - ma).days <= 30 and x.get("allapot", "Akt\u00edv") == "Akt\u00edv": esedekes_db += 1
        except Exception: pass
    c1, c2 = st.columns([2, 1])
    c1.metric("\U0001f514 30 napon bel\u00fcl esed\u00e9kes / lej\u00e1rt karbantart\u00e1s", f"{esedekes_db} db")
    if c2.button("\u2795 \u00daj berendez\u00e9s / karbantart\u00e1s r\u00f6gz\u00edt\u00e9se", use_container_width=True, key="krm_uj_btn"):
        kov = (ma + timedelta(days=365)).isoformat()
        lista.insert(0, {"id": datetime.now().strftime("%Y%m%d%H%M%S"), "ugyfel": "\u00daj \u00fcgyf\u00e9l", "email": "", "telefon": "", "cim": "", "berendezes": "Kondenz\u00e1ci\u00f3s g\u00e1zkaz\u00e1n / V\u00edzl\u00e1gy\u00edt\u00f3", "esedekes": kov, "allapot": "Akt\u00edv", "megjegyzes": ""})
        _ment(lista); st.rerun()
    if not lista:
        st.info("M\u00e9g nincs egyedi berendez\u00e9s r\u00f6gz\u00edtve a karbantart\u00e1si napl\u00f3ban.")
        return
    op = [f"{x.get('esedekes','')} - {x.get('ugyfel','')} ({x.get('berendezes','')}) [{x.get('allapot','Akt\u00edv')}]" for x in lista]
    val = st.selectbox("\U0001f4cb V\u00e1lassz t\u00e9telt a szerkeszt\u00e9shez / t\u00f6rl\u00e9shez:", op, key="krm_sel")
    idx = op.index(val); akt = lista[idx]
    r1c1, r1c2, r1c3 = st.columns([2, 1.5, 1.5])
    u_nev = r1c1.text_input("\u00dcgyf\u00e9l neve:", value=str(akt.get("ugyfel", "")), key=f"krm_un_{akt['id']}")
    u_em = r1c2.text_input("E-mail c\u00edm:", value=str(akt.get("email", "")), key=f"krm_em_{akt['id']}")
    u_tel = r1c3.text_input("Telefon:", value=str(akt.get("telefon", "")), key=f"krm_tl_{akt['id']}")
    r2c1, r2c2, r2c3, r2c4 = st.columns([2, 1.5, 1.2, 1.2])
    u_ber = r2c1.text_input("Berendez\u00e9s / Rendszer:", value=str(akt.get("berendezes", "")), key=f"krm_br_{akt['id']}")
    u_cim = r2c2.text_input("Helysz\u00edn c\u00edme:", value=str(akt.get("cim", "")), key=f"krm_cm_{akt['id']}")
    u_esd = r2c3.text_input("Esed\u00e9kes (\u00c9\u00c9\u00c9\u00c9-HH-NN):", value=str(akt.get("esedekes", "")), key=f"krm_es_{akt['id']}")
    all_op = ["Akt\u00edv", "Elv\u00e9gezve", "Lez\u00e1rva"]
    u_all = r2c4.selectbox("\u00c1llapot:", all_op, index=all_op.index(akt.get("allapot", "Akt\u00edv")) if akt.get("allapot", "Akt\u00edv") in all_op else 0, key=f"krm_al_{akt['id']}")
    u_mj = st.text_input("Szakmai megjegyz\u00e9s / alkatr\u00e9szig\u00e9ny:", value=str(akt.get("megjegyzes", "")), key=f"krm_mj_{akt['id']}")
    b1, b2, b3 = st.columns([1.2, 1.3, 0.8])
    if b1.button("\U0001f4be M\u00f3dos\u00edt\u00e1s ment\u00e9se", type="primary", use_container_width=True, key=f"krm_sv_{akt['id']}"):
        akt.update({"ugyfel": u_nev, "email": u_em, "telefon": u_tel, "berendezes": u_ber, "cim": u_cim, "esedekes": u_esd, "allapot": u_all, "megjegyzes": u_mj})
        _ment(lista); st.success("\u2705 Karbantart\u00e1si t\u00e9tel elmentve!"); st.rerun()
    if b2.button("\U0001f4e7 Eml\u00e9keztet\u0151 lev\u00e9l el\u0151k\u00e9sz\u00edt\u00e9se", use_container_width=True, key=f"krm_ml_{akt['id']}"):
        st.session_state["em_valasz_cim"] = u_em
        st.session_state["em_valasz_trg"] = f"\u00c9ves garanci\u00e1lis karbantart\u00e1s eml\u00e9keztet\u0151 - {u_ber}"
        st.session_state.pop("_em_prev_sig", None)
        st.info("\u2705 E-mail c\u00edm \u00e9s t\u00e1rgy el\u0151t\u00f6ltve! Nyisd meg a F\u0151men\u00fcb\u0151l az E-mail \u00e9s Dokumentumk\u00fcld\u0151 modult.")
    if b3.button("\U0001f5d1\ufe0f T\u00f6rl\u00e9s", use_container_width=True, key=f"krm_dl_{akt['id']}"):
        lista.pop(idx); _ment(lista); st.rerun()
