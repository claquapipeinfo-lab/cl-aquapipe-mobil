import kiszallas_kozponti as kk
import os
import json
import shutil
import ast
import operator
import webbrowser
from datetime import datetime
import streamlit as st
import kozos_motor as km

KONFIG_FAJL = "pc_mester_konfig.json"
MENTES_MAPPA = "konfig_mentesek"

ALAP_KONFIG = {
    "meta": {"verzio": "1.0", "utolso_modositas": ""},
    "cimsorok_mezok": {
        "fo_cim": "CL-AquaPipe Központi Elérőegység",
        "al_cim": "Ipari Épületgépészeti Ügyviteli, Kalkulációs és Dokumentációs Rendszer",
        "elokeszitesi_munkak": list(getattr(km, "ELOKESZITESI_MUNKAK", ["Bontás", "Csőárok ásás", "Falhorony vágás", "Födémáttörés"])),
        "fizetesi_modok": ["Készpénz", "Azonnali banki átutalás", "Átutalás (8 napos fizetési határidő)", "50% anyagelőleg + 50% átadáskor"],
        "szabvanyok": ["MSZ EN 806-4 Ivóvízhálózat nyomáspróba jegyzőkönyv", "Fűtési és padlófűtési rendszer nyomáspróba jegyzőkönyv", "MBSZ Gázhálózati tömörségi és szilárdsági jegyzőkönyv"],
        "epuletgepeszeti_kategoriak": ["Vízellátás & Csatorna", "Fűtéstechnika & Padlófűtés", "Hőszivattyú & Megújuló", "Gázellátás", "SOS Hibaelhárítás & Duguláselhárítás"]
    },
    "kalkulacio": {
        "alap_rezsioradij_netto": 14500,
        "sos_rezsioradij_netto": 22000,
        "kiszallasi_dij_helyi": 12000,
        "kiszallasi_dij_videk_km": 380,
        "anyag_arres_szorzo": 1.15,
        "alapertelmezett_afa": 27,
        "kepletek": [
            {"nev": "Tétel összesen (Nettó)", "azonosito": "tetel_netto", "keplet": "(anyag_ar * anyag_szorzo * mennyiseg) + (normaido * rezsioradij * mennyiseg)", "leiras": "Anyagköltség árréssel + Normaidő alapú munkadíj"},
            {"nev": "Kiszállási díj kalkuláció", "azonosito": "kiszallas_osszeg", "keplet": "alap_kiszallas + (tavolsag_km * km_dij)", "leiras": "Alap kiszállás + oda-vissza km díj"},
            {"nev": "Hőigény becslés (W)", "azonosito": "hoigeny_w", "keplet": "alapterulet_m2 * belmagassag_m * fajlagos_w_m3", "leiras": "Helyiség térfogat alapú gyors hőigény (pl. 35-55 W/m3)"}
        ]
    },
    "dokumentum_arculat": {
        "elsodleges_szin": "#0B2545",
        "kiemelo_szin": "#D4AF37",
        "logo_szelesseg_mm": 42,
        "fejlec_szoveg": "CL-AquaPipe Épületgépészet — Minőségi kivitelezés garanciával",
        "lablec_szoveg": "Dokumentum készült a CL-AquaPipe Ipari Rendszerrel | Minden jog fenntartva.",
        "ajanlat_zaradek": "Jelen árajánlat a kiállítástól számított 15 naptári napig érvényes.",
        "garancia_szoveg": "Elvégzett épületgépészeti munkáinkra 24 hónap, beépített rendszerelemekre gyártói garancia vonatkozik.",
        "sablon_beallitasok": {
            "Árajánlat": {"mutat_logo": True, "mutat_qr": True, "mutat_alairas": True, "mutat_zaradek": True},
            "Vállalkozási szerződés": {"mutat_logo": True, "mutat_qr": False, "mutat_alairas": True, "mutat_zaradek": True},
            "Nyomáspróba jegyzőkönyv": {"mutat_logo": True, "mutat_qr": True, "mutat_alairas": True, "mutat_zaradek": True},
            "SOS Munkalap": {"mutat_logo": True, "mutat_qr": True, "mutat_alairas": True, "mutat_zaradek": True}
        }
    },
    "egyedi_gombok": [],
    "kapcsolatok_szamlazas": {
        "smtp_szerver": "", "smtp_port": 465, "smtp_felhasznalo": "", "smtp_jelszo": "", "ertesitesi_email": "",
        "email_sablon_ajanlat": "Tisztelt {ugyfel_nev}!\n\nMellékelten küldjük a kért árajánlatot ({sorszam}).\n\nÜdvözlettel,\nCL-AquaPipe",
        "sms_whatsapp_sablon": "Tisztelt {ugyfel_nev}! A(z) {sorszam} számú munkával kapcsolatban keressük. CL-AquaPipe",
        "szamlazo_rendszer": "Nincs összekötve (Csak PDF)", "szamlazo_api_kulcs": ""
    },
    "utokovetes_bi": {
        "eves_karbantartas_honap": 11, "auto_emlekezteto_aktiv": True,
        "szervizauto_min_keszlet_riasztas": True, "havi_arbevetel_cel_ft": 4500000
    }
}

def _deep_merge(alap: dict, betoltott: dict) -> dict:
    eredmeny = dict(alap)
    for k, v in betoltott.items():
        if k in eredmeny and isinstance(eredmeny[k], dict) and isinstance(v, dict):
            eredmeny[k] = _deep_merge(eredmeny[k], v)
        else:
            eredmeny[k] = v
    return eredmeny

def konfig_betolt() -> dict:
    if os.path.exists(KONFIG_FAJL):
        try:
            with open(KONFIG_FAJL, "r", encoding="utf-8") as f:
                return _deep_merge(ALAP_KONFIG, json.load(f))
        except Exception:
            pass
    return json.loads(json.dumps(ALAP_KONFIG))

def konfig_ment(konfig: dict):
    os.makedirs(MENTES_MAPPA, exist_ok=True)
    if os.path.exists(KONFIG_FAJL):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            shutil.copy2(KONFIG_FAJL, os.path.join(MENTES_MAPPA, f"konfig_backup_{ts}.json"))
        except Exception:
            pass
    konfig.setdefault("meta", {})["utolso_modositas"] = datetime.now().strftime("%Y.%m.%d. %H:%M:%S")
    with open(KONFIG_FAJL, "w", encoding="utf-8") as f:
        json.dump(konfig, f, ensure_ascii=False, indent=2)
    st.session_state["pc_mester_konfig"] = konfig

_BIZT_OP = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}

def biztonsagos_keplet_szamol(keplet: str, valtozok: dict) -> float:
    def _ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in valtozok:
            return float(valtozok[node.id])
        if isinstance(node, ast.BinOp) and type(node.op) in _BIZT_OP:
            return _BIZT_OP[type(node.op)](_ev(node.left), _ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _BIZT_OP:
            return _BIZT_OP[type(node.op)](_ev(node.operand))
        raise ValueError("Hibás vagy ismeretlen kifejezés a képletben")
    return round(_ev(ast.parse(keplet.strip(), mode="eval").body), 2)

def dinamikus_gombok_megjelenit(aktualis_oldal: str):
    kfg = st.session_state.get("pc_mester_konfig") or konfig_betolt()
    gombok = [g for g in kfg.get("egyedi_gombok", []) if g.get("aktiv", True) and g.get("oldal") in ("Minden oldal", aktualis_oldal)]
    if not gombok:
        return
    cols = st.columns(min(len(gombok), 3))
    for idx, g in enumerate(gombok):
        col = cols[idx % len(cols)]
        if col.button(g.get("felirat", "Művelet"), key=f"dyn_{aktualis_oldal}_{idx}", type="primary" if g.get("stilus") == "primary" else "secondary", use_container_width=True):
            muv, param = g.get("muvelet", ""), g.get("parameter", "")
            if muv == "url_megnyitas" and param:
                webbrowser.open(param)
            elif muv == "oldal_valtas" and param:
                st.session_state["aktiv_oldal"] = param
                st.rerun()
            elif muv == "uzenet_mutat":
                st.info(param or "Művelet végrehajtva.")


def _rs_fulek_1_3(kfg: dict, f1, f2, f3):
    with f1:
        st.subheader("Címsorok, fejlécek és legördülő listák szerkesztése")
        cm = kfg["cimsorok_mezok"]
        cm["fo_cim"] = st.text_input("Program főcíme:", value=cm.get("fo_cim", ""))
        cm["al_cim"] = st.text_input("Program alcíme:", value=cm.get("al_cim", ""))
        c1, c2 = st.columns(2)
        with c1:
            uj_elok = st.text_area("Előkészítési munkálatok (soronként 1 elem):", value="\n".join(cm.get("elokeszitesi_munkak", [])), height=140)
            cm["elokeszitesi_munkak"] = [x.strip() for x in uj_elok.splitlines() if x.strip()]
            uj_fiz = st.text_area("Fizetési módok (soronként 1 elem):", value="\n".join(cm.get("fizetesi_modok", [])), height=130)
            cm["fizetesi_modok"] = [x.strip() for x in uj_fiz.splitlines() if x.strip()]
        with c2:
            uj_szab = st.text_area("Nyomáspróba / Műszaki szabványok (soronként 1 elem):", value="\n".join(cm.get("szabvanyok", [])), height=140)
            cm["szabvanyok"] = [x.strip() for x in uj_szab.splitlines() if x.strip()]
            uj_kat = st.text_area("Épületgépészeti szakági kategóriák (soronként 1 elem):", value="\n".join(cm.get("epuletgepeszeti_kategoriak", [])), height=130)
            cm["epuletgepeszeti_kategoriak"] = [x.strip() for x in uj_kat.splitlines() if x.strip()]
        if st.button("💾 Címsorok és listák mentése", type="primary", use_container_width=True, key="rs_ment_1"):
            konfig_ment(kfg)
            st.success("✅ Címsorok és legördülő listák elmentve!")

    with f2:
        st.subheader("Alapértelmezett díjszabás és dinamikus képletmotor")
        kl = kfg["kalkulacio"]
        k1, k2, k3 = st.columns(3)
        kl["alap_rezsioradij_netto"] = k1.number_input("Alap rezsióradíj (Ft/óra, nettó):", value=int(kl.get("alap_rezsioradij_netto", 14500)), step=500)
        kl["sos_rezsioradij_netto"] = k2.number_input("SOS rezsióradíj (Ft/óra, nettó):", value=int(kl.get("sos_rezsioradij_netto", 22000)), step=500)
        kl["anyag_arres_szorzo"] = k3.number_input("Anyag árrés szorzó (pl. 1.15):", value=float(kl.get("anyag_arres_szorzo", 1.15)), step=0.01, format="%.2f")
        k4, k5, k6 = st.columns(3)
        kl["kiszallasi_dij_helyi"] = k4.number_input("Helyi kiszállási díj (Ft, nettó):", value=int(kl.get("kiszallasi_dij_helyi", 12000)), step=500)
        kl["kiszallasi_dij_videk_km"] = k5.number_input("Vidéki km díj (Ft/km, nettó):", value=int(kl.get("kiszallasi_dij_videk_km", 380)), step=10)
        afa_lista = [27, 5, 0]
        akt_afa = int(kl.get("alapertelmezett_afa", 27))
        kl["alapertelmezett_afa"] = k6.selectbox("Alapértelmezett ÁFA (%):", afa_lista, index=afa_lista.index(akt_afa) if akt_afa in afa_lista else 0)

        st.markdown("#### 📐 Aktív kalkulációs képletek szerkesztése")
        for idx, kp in enumerate(kl.get("kepletek", [])):
            with st.expander(f"🧮 {kp.get('nev')} ({kp.get('azonosito')})", expanded=(idx == 0)):
                kp["nev"] = st.text_input("Képlet megnevezése:", value=kp.get("nev", ""), key=f"kp_nev_{idx}")
                kp["keplet"] = st.text_input("Matematikai képlet:", value=kp.get("keplet", ""), key=f"kp_expr_{idx}")
                kp["leiras"] = st.text_input("Magyarázat:", value=kp.get("leiras", ""), key=f"kp_desc_{idx}")

        with st.expander("➕ Új egyedi képlet hozzáadása"):
            uj_kp_nev = st.text_input("Új képlet neve:", key="uj_kp_nev")
            uj_kp_id = st.text_input("Azonosító (ékezet nélkül, pl. padlofutes_cso_m):", key="uj_kp_id")
            uj_kp_expr = st.text_input("Képlet (pl. alapterulet_m2 * 6.5):", key="uj_kp_expr")
            if st.button("➕ Képlet hozzáadása", key="uj_kp_btn"):
                if uj_kp_nev and uj_kp_id and uj_kp_expr:
                    kl["kepletek"].append({"nev": uj_kp_nev, "azonosito": uj_kp_id, "keplet": uj_kp_expr, "leiras": "Egyedi mérnöki képlet"})
                    konfig_ment(kfg)
                    st.success("✅ Új képlet hozzáadva!")
                    st.rerun()

        st.markdown("#### 🧪 Élő képlet-tesztelő")
        t1, t2 = st.columns([1.4, 1])
        teszt_keplet = t1.text_input("Tesztelendő képlet:", value="(anyag_ar * anyag_szorzo * mennyiseg) + (normaido * rezsioradij * mennyiseg)")
        teszt_valtozok = t2.text_area("Változók (JSON):", value='{"anyag_ar": 10000, "anyag_szorzo": 1.15, "mennyiseg": 2, "normaido": 1.5, "rezsioradij": 14500}', height=85)
        if st.button("▶️ Képlet kiszámítása", key="teszt_kp_btn"):
            try:
                eredm = biztonsagos_keplet_szamol(teszt_keplet, json.loads(teszt_valtozok))
                st.success(f"✅ Számított eredmény: **{eredm:,.2f}**")
            except Exception as ex:
                st.error(f"❌ Képlethiba: {ex}")

        if st.button("💾 Díjszabás és képletek mentése", type="primary", use_container_width=True, key="rs_ment_2"):
            konfig_ment(kfg)
            st.success("✅ Kalkulációs motor és képletek elmentve!")

    with f3:
        import pdf_arculat_studio as pas
        pas.render_pdf_arculat_studio()


def _rs_fulek_4_6(kfg: dict, f4, f5, f6):
    with f4:
        st.subheader("Egyedi Funkciógombok Hozzáadása és Törlése")
        gombok = kfg.setdefault("egyedi_gombok", [])
        oldalak = ["Minden oldal", "fooldal", "admin_szerkeszto", "uj_projekt", "sos_varazslo", "mentett_csomagok", "torzsadatbazis"]
        for idx, gb in enumerate(gombok):
            g1, g2, g3, g4, g5 = st.columns([2.2, 1.3, 2, 0.7, 0.6])
            gb["felirat"] = g1.text_input("Felirat:", value=gb.get("felirat", ""), key=f"gb_f_{idx}")
            gb["oldal"] = g2.selectbox("Oldal:", oldalak, index=oldalak.index(gb.get("oldal")) if gb.get("oldal") in oldalak else 0, key=f"gb_o_{idx}")
            gb["parameter"] = g3.text_input("Paraméter / URL:", value=gb.get("parameter", ""), key=f"gb_p_{idx}")
            gb["aktiv"] = g4.checkbox("Aktív", value=gb.get("aktiv", True), key=f"gb_a_{idx}")
            if g5.button("🗑️", key=f"gb_del_{idx}"):
                gombok.pop(idx)
                konfig_ment(kfg)
                st.rerun()

        st.markdown("#### ➕ Új funkciógomb létrehozása")
        ng1, ng2 = st.columns(2)
        uj_g_felirat = ng1.text_input("Új gomb felirata (pl. 📐 TERC árkereső):", key="ng_felirat")
        uj_g_oldal = ng2.selectbox("Melyik oldalon jelenjen meg?", oldalak, key="ng_oldal")
        ng3, ng4, ng5 = st.columns([1.3, 2, 1])
        uj_g_muvelet = ng3.selectbox("Funkció:", ["url_megnyitas", "oldal_valtas", "uzenet_mutat"], key="ng_muv")
        uj_g_param = ng4.text_input("Cél URL / Oldal / Üzenet:", key="ng_param")
        uj_g_stilus = ng5.selectbox("Szín:", ["primary", "secondary"], key="ng_stil")
        if st.button("➕ Funkciógomb létrehozása", type="primary", key="ng_add_btn"):
            if uj_g_felirat:
                gombok.append({"id": f"btn_{datetime.now().strftime('%H%M%S')}", "felirat": uj_g_felirat, "oldal": uj_g_oldal, "muvelet": uj_g_muvelet, "parameter": uj_g_param, "stilus": uj_g_stilus, "aktiv": True})
                konfig_ment(kfg)
                st.success("✅ Új funkciógomb létrehozva!")
                st.rerun()

        if st.button("💾 Gomb-beállítások mentése", use_container_width=True, key="rs_ment_4"):
            konfig_ment(kfg)
            st.success("✅ Funkciógombok elmentve!")

    with f5:
        st.subheader("Kapcsolódási rendszer, E-mail, SMS és Számlázó Híd")
        ks = kfg["kapcsolatok_szamlazas"]
        e1, e2 = st.columns(2)
        ks["smtp_szerver"] = e1.text_input("SMTP kiszolgáló (pl. https://gmail.com):", value=ks.get("smtp_szerver", ""))
        ks["smtp_port"] = e2.number_input("SMTP port:", value=int(ks.get("smtp_port", 465)))
        e3, e4 = st.columns(2)
        ks["smtp_felhasznalo"] = e3.text_input("SMTP feladó e-mail:", value=ks.get("smtp_felhasznalo", ""))
        ks["smtp_jelszo"] = e4.text_input("SMTP alkalmazásjelszó:", value=ks.get("smtp_jelszo", ""), type="password")
        ks["ertesitesi_email"] = st.text_input("Központi értesítési e-mail cím:", value=ks.get("ertesitesi_email", ""))
        ks["email_sablon_ajanlat"] = st.text_area("Árajánlat küldő e-mail sablon:", value=ks.get("email_sablon_ajanlat", ""), height=85)
        ks["sms_whatsapp_sablon"] = st.text_area("SMS / WhatsApp gyorsüzenet sablon:", value=ks.get("sms_whatsapp_sablon", ""), height=70)
        sz1, sz2 = st.columns(2)
        sz_op = ["Nincs összekötve (Csak PDF)", "Számlázz.hu Agent API", "Billingo API v3", "NAV Online Számla 3.0 XML"]
        ks["szamlazo_rendszer"] = sz1.selectbox("Számlázó / NAV kapcsolat:", sz_op, index=sz_op.index(ks.get("szamlazo_rendszer")) if ks.get("szamlazo_rendszer") in sz_op else 0)
        ks["szamlazo_api_kulcs"] = sz2.text_input("Számlázó API kulcs:", value=ks.get("szamlazo_api_kulcs", ""), type="password")
        if st.button("💾 Kapcsolati és számlázási adatok mentése", type="primary", use_container_width=True, key="rs_ment_5"):
            konfig_ment(kfg)
            st.success("✅ Kapcsolódási és számlázási beállítások elmentve!")

    with f6:
        st.subheader("Utókövetés, Szervizciklusok, BI Célok és Verziómentés")
        ub = kfg["utokovetes_bi"]
        u1, u2 = st.columns(2)
        ub["eves_karbantartas_honap"] = u1.number_input("Éves karbantartási emlékeztető (hónap):", 1, 24, int(ub.get("eves_karbantartas_honap", 11)))
        ub["havi_arbevetel_cel_ft"] = u2.number_input("Havi vezetői árbevétel cél (Ft):", value=int(ub.get("havi_arbevetel_cel_ft", 4500000)), step=100000)
        ub["auto_emlekezteto_aktiv"] = st.checkbox("Automatikus éves karbantartási emlékeztető figyelése", value=ub.get("auto_emlekezteto_aktiv", True))
        ub["szervizauto_min_keszlet_riasztas"] = st.checkbox("Szervizautó / mozgó raktár minimumkészlet riasztás", value=ub.get("szervizauto_min_keszlet_riasztas", True))
        if st.button("💾 Utókövetési és BI beállítások mentése", type="primary", use_container_width=True, key="rs_ment_6"):
            konfig_ment(kfg)
            st.success("✅ Utókövetési és BI beállítások elmentve!")

        if os.path.exists(MENTES_MAPPA):
            mentesek = sorted([f for f in os.listdir(MENTES_MAPPA) if f.endswith(".json")], reverse=True)
            if mentesek:
                val_m = st.selectbox("Korábbi mentett állapot visszaállítása:", mentesek)
                if st.button("⏪ Kiválasztott mentés visszaállítása", key="rs_restore_btn"):
                    shutil.copy2(os.path.join(MENTES_MAPPA, val_m), KONFIG_FAJL)
                    st.session_state["pc_mester_konfig"] = konfig_betolt()
                    st.success(f"✅ Visszaállítva: {val_m}")
                    st.rerun()

def rendszer_szerkeszto_fulek_megjelenit():
    kfg = konfig_betolt()
    st.markdown("---")
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🛠️ Teljes Rendszer-, Képlet-, Dokumentum- és Ipari ERP/CRM Szerkesztő</h3></div>", unsafe_allow_html=True)
    f1, f2, f3, f4, f5, f6 = st.tabs(["🏷️ Címsorok & Listák", "🧮 Képletek & Kalkulátor", "🎨 PDF & Dokumentum Arculat", "🔘 Funkciógomb-építő", "📡 CRM, E-mail & Számlázó", "📊 Utókövetés & Verziómentés"])
    _rs_fulek_1_3(kfg, f1, f2, f3)
    _rs_fulek_4_6(kfg, f4, f5, f6)