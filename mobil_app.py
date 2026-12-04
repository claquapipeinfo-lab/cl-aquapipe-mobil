import streamlit as st
import pandas as pd
import os
import re
import json
import base64
import calendar
import importlib
import unicodedata
from datetime import datetime, date, timedelta
import streamlit.components.v1 as components
import fitz
import iranyitoszamok as irsz_mod
import kozos_motor as km

st.set_page_config(page_title="CL-AquaPipe Mobil Központi Elérőegység", page_icon="🔧", layout="centered", initial_sidebar_state="collapsed")
sb = km.get_sb()

logo_b64 = ""
if os.path.exists("logo.png"):
    with open("logo.png", "rb") as lf:
        logo_b64 = base64.b64encode(lf.read()).decode()

st.markdown(f"""
<style>
    header, footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], .viewerBadge_container__1QSob {{ display: none !important; visibility: hidden !important; }}
    .stApp {{
        background-color: #0B2545 !important;
        background-image: url("data:image/png;base64,{logo_b64}") !important;
        background-size: cover !important; background-position: center center !important; background-repeat: no-repeat !important; background-attachment: fixed !important;
    }}
    .block-container {{ padding-top: 0.5rem !important; padding-bottom: 3rem !important; max-width: 760px !important; }}
    h1, h2, h3, h4, h5, [data-testid="stHeadingWithActionElements"] *, [data-testid="stSubheader"] *, summary p, summary span, label, .stMarkdown p, .stMarkdown span, .stCheckbox span, [data-testid="stCaptionContainer"], [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {{
        color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; text-shadow: 0 2px 6px rgba(0, 0, 0, 0.95) !important;
    }}
    [data-testid="stHeadingWithActionElements"], [data-testid="stSubheader"] {{
        background: rgba(11, 37, 69, 0.92) !important; border-left: 5px solid #D4AF37 !important; border-radius: 10px !important; padding: 6px 12px !important; margin-bottom: 8px !important;
    }}
    [data-testid="stMetric"], [data-testid="stExpander"] {{
        background: rgba(11, 37, 69, 0.92) !important; border: 2px solid #D4AF37 !important; border-radius: 12px !important; padding: 8px !important;
    }}
    input, textarea, select, [data-baseweb="select"] > div, [data-baseweb="input"] > div {{
        background-color: #FFFFFF !important; color: #000000 !important; -webkit-text-fill-color: #000000 !important;
        border: 2px solid #D4AF37 !important; border-radius: 10px !important; font-size: 16px !important; font-weight: 600 !important;
    }}
    .kartya-doboz {{ background: rgba(11, 37, 69, 0.94); border: 2px solid #D4AF37; border-radius: 14px; padding: 12px; margin-bottom: 10px; }}
    div.stButton > button {{ border-radius: 12px !important; font-weight: 800 !important; border: 2px solid #D4AF37 !important; }}
    button[kind="primary"] {{ background: linear-gradient(135deg, #D4AF37, #B8860B) !important; color: #0B2545 !important; -webkit-text-fill-color: #0B2545 !important; min-height: 48px !important; }}
    button[kind="secondary"] {{ background: rgba(11, 37, 69, 0.94) !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; min-height: 46px !important; }}
</style>
""", unsafe_allow_html=True)

def biztonsagos_nev(szoveg):
    norm = unicodedata.normalize("NFKD", str(szoveg or "fajl")).encode("ASCII", "ignore").decode("ASCII")
    return re.sub(r"[^A-Za-z0-9_-]", "_", norm).strip("_") or "CL_Fajl"

def felho_fajlok_szinkron():
    for fnev in ["sajat_munkadijak.csv", "anyaglista.csv", "vallalkozo_alairas.png"]:
        try:
            adat = sb.storage.from_(km.BUCKET_NEV).download(f"rendszer/{fnev}")
            if adat:
                with open(fnev, "wb") as fp:
                    fp.write(adat)
        except Exception:
            pass

if "elrejtett_lebegok" not in st.session_state:
    st.session_state.elrejtett_lebegok = set()

aktiv_lebegok = [e for e in km.ertesitesek_lekerdezese(sb) if f"{e['cim']}_{e['szoveg']}" not in st.session_state.elrejtett_lebegok]
if aktiv_lebegok:
    elso_e = aktiv_lebegok[0]
    st.warning(f"🔔 **ÉLŐ ÉRTESÍTÉS ({len(aktiv_lebegok)} db):** {elso_e['cim']} — {elso_e['szoveg']}")
    if st.button("👁️ Értesítés megnyitása / Nyugtázás", key="m_lebego_ok", use_container_width=True):
        st.session_state.elrejtett_lebegok.add(f"{elso_e['cim']}_{elso_e['szoveg']}")
        st.session_state.fo_ablak = "ertesitesek"
        st.rerun()

with st.expander("🤖 Élő Online Épületgépész AI Asszisztens (Automatikusan tanul)", expanded=False):
    ai_k = st.text_input("Kérdezz bármit (szabvány, csőméret, hibaelhárítás):", key="m_ai_q")
    if st.button("🌐 Élő online elemzés", key="m_ai_ask", type="primary", use_container_width=True) and ai_k.strip():
        st.info(km.ai_asszisztens_valasz(ai_k))
def uj_tervezet_init():
    st.session_state.tervezet_fazis = 0
    st.session_state.mentett_fazisok = set()
    st.session_state.munka_mentve_felhobe = False
    st.session_state.kivalasztott_dok = ["1. Árajánlat", "2. Munka Megrendelőlap"]
    st.session_state.ugyfel = {"nev": "", "orszag": "Magyarország", "irsz": "", "varos": "", "utca": "", "hsz": "", "em": "", "ajto": "", "tel": "", "adoszam": "", "email": ""}
    st.session_state.kosar = []
    st.session_state.dok_adatok = {"nyomas_szemrevetelezes": True, "nyomas_tomorsegi": True, "nyomas_minosites": "MEGFELELT", "atadas_eredmeny": "Hiánytalanul átvéve", "atadas_nyilatkozat": True, "atadas_garancia": True, "fizetes": "Készpénz", "megrendelo_helyszin_elfogadva": True, "sos_elzaras": True, "sos_bontas": False, "sos_ideiglenes": False, "sos_vegleges": True, "sos_biztosito": False, "megjegyzes": ""}
    st.session_state.fotok = []
    st.session_state.naptar_foglalas = {"kategoria": "Projektek", "kezdo_datum": date.today(), "kezdo_ora": "08:00-09:00", "veg_datum": date.today(), "veg_ora": "16:00-17:00", "feladat": ""}
    if os.path.exists("ugyfel_alairas_akt.png"): os.remove("ugyfel_alairas_akt.png")

if "fo_ablak" not in st.session_state:
    st.session_state.fo_ablak = "fooldal"
    uj_tervezet_init()
    felho_fajlok_szinkron()

if st.session_state.fo_ablak == "fooldal":
    st.markdown("<div class='kartya-doboz' style='text-align:center;'><h3 style='color:#D4AF37;margin:0;'>🔧 CL-AquaPipe Központi Elérőegység</h3></div>", unsafe_allow_html=True)
    if st.button("🔄 Teljes Felhő Szinkronizáció & Frissítés (Mobil ↔ PC)", type="primary", use_container_width=True):
        felho_fajlok_szinkron()
        st.success(f"✅ Szinkronizálva! ({datetime.now().strftime('%H:%M:%S')})")
    ert_db = len(km.ertesitesek_lekerdezese(sb))
    st.markdown("<style>div[data-testid='column'] button { height: 120px !important; white-space: pre-wrap !important; font-size: 15px !important; }</style>", unsafe_allow_html=True)
    r1c1, r1c2 = st.columns(2)
    if r1c1.button("🧮\n\nÚJ ÁRAJÁNLAT &\nDOKUMENTUMOK", use_container_width=True): uj_tervezet_init(); st.session_state.fo_ablak = "uj_ajanlat"; st.rerun()
    if r1c2.button("📅\n\nMUNKANAPTÁR\n(0–24 ÓRÁS)", use_container_width=True): st.session_state.fo_ablak = "munkanaptar"; st.rerun()
    r2c1, r2c2 = st.columns(2)
    if r2c1.button("📑\n\nMENTETT AJÁNLATOK\n& PDF-EK", use_container_width=True): st.session_state.fo_ablak = "mentett_ajanlatok"; st.rerun()
    if r2c2.button("✉️\n\nE-MAIL\nIRÁNYÍTÓKÖZPONT", use_container_width=True): st.session_state.fo_ablak = "email_kozpont"; st.rerun()
    r3c1, r3c2 = st.columns(2)
    if r3c1.button("🗄️\n\nTÖRZSADATBÁZIS\n(ÜGYFÉL / ANYAGOK)", use_container_width=True): st.session_state.fo_ablak = "torzsadatbazis"; st.rerun()
    if r3c2.button("🌐\n\nONLINE KERESŐ\n(HANGBEVITEL)", use_container_width=True): st.session_state.fo_ablak = "online_kereso"; st.rerun()
    if st.button(f"🔔 ÉRTESÍTÉSEK & RIASZTÁSOK ({ert_db} új)" if ert_db else "🔔 ÉRTESÍTÉSEK & RIASZTÁSOK", use_container_width=True): st.session_state.fo_ablak = "ertesitesek"; st.rerun()
    st.stop()

elif st.session_state.fo_ablak == "email_kozpont":
    st.markdown("<div class='kartya-doboz'><h3>✉️ Mobil E-mail Irányítóközpont</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    felado_em = "claquapipe.info@gmail.com"
    smtp_pw = os.environ.get("SMTP_JELSZO", "")
    em_t1, em_t2 = st.tabs(["📥 Beérkező & Ügyfélválaszok", "✍️ Új e-mail / Dokumentum küldése"])
    with em_t1:
        if st.button("🔄 Beérkező levelek frissítése", type="primary", use_container_width=True):
            try:
                st.session_state["m_levelek"] = km.gmail_szinkron_es_valaszok(felado_em, smtp_pw, sb, limit=12)
                st.success("✅ Frissítve!")
            except Exception as ex: st.error(f"Hiba: {ex}")
        for lv in st.session_state.get("m_levelek", []):
            with st.expander(f"📩 {lv['targy']} — {lv['datum']}"): st.write(lv["szoveg"])
    with em_t2:
        elo = st.session_state.get("email_elokeszites", {})
        uj_cim = st.text_input("Címzett e-mail cím:", value=elo.get("cimzett", ""))
        uj_targy = st.text_input("Tárgy:", value=elo.get("targy", "CL-AquaPipe Dokumentumok"))
        uj_szoveg = st.text_area("Üzenet:", value=elo.get("szoveg", "Tisztelt Ügyfelünk!\n\nMellékelten küldjük a dokumentumokat.\n\nÜdvözlettel:\nCL-AquaPipe"), height=140)
        csat = elo.get("pdfek", [])
        if csat: st.info(f"📎 Csatolt csomag ({len(csat)} fájl): {', '.join([x[0] for x in csat])}")
        if st.button("📤 E-mail küldése (Elfogadás / Elutasítás gombokkal)", type="primary", use_container_width=True):
            try:
                km.email_kuldes_valaszgombokkal(felado_em, smtp_pw, uj_cim.strip(), uj_targy, uj_szoveg, elo.get("sorszam", km.uj_ajanlat_sorszam(sb)), csat)
                st.success("✅ E-mail és a teljes csomag sikeresen elküldve!")
            except Exception as ex: st.error(f"Küldési hiba: {ex}")
    st.stop()

elif st.session_state.fo_ablak == "online_kereso":
    st.markdown("<div class='kartya-doboz'><h3>🌐 Online Anyagkereső & Hangbevitel</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    hang_audio = st.audio_input("🎙️ Nyomd meg a mikrofont a hangrögzítéshez, vagy írd be alább:")
    if hang_audio: st.info("🎙️ Hangrögzítés kész — írd be vagy pontosítsd a keresőmezőben a tétel nevét!")
    mq = st.text_input("Anyag keresése az interneten (pl. Hajdu bojler, sarokszelep):")
    if st.button("🔍 Élő internetes keresés", type="primary", use_container_width=True) and mq.strip():
        st.session_state["m_online_res"] = km.online_anyag_kereses(mq.strip())
    for idx, t in enumerate(st.session_state.get("m_online_res", [])):
        st.info(f"**{t['cim']}**\n\n{t['leiras']}\n\n💰 **Becsült ár:** {t['becsult_ar']:,} HUF")
        if st.button(f"➕ Felvétel a törzs anyaglistába ({t['becsult_ar']:,} HUF)", key=f"m_ok_add_{idx}"):
            uj_s = pd.DataFrame([{"Megnevezes": t["cim"][:70], "Egyseg": "db", "Ar": t["becsult_ar"] or 5000}])
            df_r = pd.read_csv("anyaglista.csv", sep=";", encoding="utf-8-sig") if os.path.exists("anyaglista.csv") else pd.DataFrame(km.ALAP_ANYAGOK)
            pd.concat([df_r, uj_s], ignore_index=True).to_csv("anyaglista.csv", sep=";", index=False, encoding="utf-8-sig")
            sb.storage.from_(km.BUCKET_NEV).upload("rendszer/anyaglista.csv", open("anyaglista.csv", "rb").read(), {"x-upsert": "true"})
            st.success("✅ Hozzáadva és szinkronizálva a PC-vel!")
    st.stop()

elif st.session_state.fo_ablak == "torzsadatbazis":
    st.markdown("<div class='kartya-doboz'><h3>🗄️ Törzsadatbázis</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    mt1, mt2 = st.tabs(["👥 Ügyféltörzs", "📦 Anyaglista & Online Kereső"])
    with mt1:
        with st.expander("➕ Új ügyfél felvitele"):
            un = st.text_input("Név:"); uc = st.text_input("Cím:"); ut = st.text_input("Telefon:"); ue = st.text_input("E-mail:")
            if st.button("💾 Mentés", type="primary", use_container_width=True) and un.strip():
                sb.table("ugyfelek").insert({"nev": un.strip(), "cim": uc.strip(), "telefon": ut.strip(), "email": ue.strip(), "ingatlan": "Családi ház", "letrehozva": datetime.now().strftime("%Y.%m.%d.")}).execute(); st.rerun()
        for u in (sb.table("ugyfelek").select("*").order("nev").execute().data or []):
            uid = u.get("id")
            c1, c2, c3 = st.columns([3.5, 0.8, 0.7])
            c1.info(f"👤 **{u.get('nev')}** | {u.get('cim')} | 📞 {u.get('telefon')}")
            if c2.button("✏️", key=f"m_ued_{uid}"): st.session_state["m_suid"] = uid; st.rerun()
            if c3.button("🗑️", key=f"m_udl_{uid}"): sb.table("ugyfelek").delete().eq("id", uid).execute(); st.rerun()
            if st.session_state.get("m_suid") == uid:
                sn = st.text_input("Név:", value=u.get("nev", ""), key=f"msn_{uid}")
                sc = st.text_input("Cím:", value=u.get("cim", ""), key=f"msc_{uid}")
                sp = st.text_input("Telefon:", value=u.get("telefon", ""), key=f"msp_{uid}")
                se = st.text_input("E-mail:", value=u.get("email", ""), key=f"mse_{uid}")
                if st.button("💾 Módosítás mentése", key=f"mssv_{uid}", type="primary"):
                    sb.table("ugyfelek").update({"nev": sn, "cim": sc, "telefon": sp, "email": se}).eq("id", uid).execute()
                    st.session_state["m_suid"] = None; st.rerun()
    with mt2:
        mo_q = st.text_input("🔍 Anyag keresése (helyi + internet):", key="mt2_q")
        if st.button("🌐 Internetes keresés", key="mt2_btn", type="primary") and mo_q.strip():
            st.session_state["mt2_res"] = km.online_anyag_kereses(mo_q.strip())
        for idx, t in enumerate(st.session_state.get("mt2_res", [])):
            st.info(f"**{t['cim']}** — 💰 {t['becsult_ar']:,} HUF")
            if st.button(f"➕ Anyaglistába ({t['becsult_ar']:,} HUF)", key=f"mt2_add_{idx}"):
                uj_s = pd.DataFrame([{"Megnevezes": t["cim"][:70], "Egyseg": "db", "Ar": t["becsult_ar"] or 5000}])
                df_r = pd.read_csv("anyaglista.csv", sep=";", encoding="utf-8-sig") if os.path.exists("anyaglista.csv") else pd.DataFrame(km.ALAP_ANYAGOK)
                pd.concat([df_r, uj_s], ignore_index=True).to_csv("anyaglista.csv", sep=";", index=False, encoding="utf-8-sig")
    st.stop()

elif st.session_state.fo_ablak == "munkanaptar":
    st.markdown("<div class='kartya-doboz'><h3>📅 Interaktív Munkanaptár</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()
    ma = date.today()
    if "m_cal_ev" not in st.session_state:
        st.session_state.m_cal_ev = ma.year
    if "m_cal_ho" not in st.session_state:
        st.session_state.m_cal_ho = ma.month
    ho_nevek = ["Január", "Február", "Március", "Április", "Május", "Június", "Július", "Augusztus", "Szeptember", "Október", "November", "December"]
    n1, n2, n3, n4 = st.columns([0.8, 1.3, 1.3, 0.8])
    if n1.button("◀", use_container_width=True):
        st.session_state.m_cal_ho = 12 if st.session_state.m_cal_ho == 1 else st.session_state.m_cal_ho - 1
        if st.session_state.m_cal_ho == 12:
            st.session_state.m_cal_ev -= 1
        st.rerun()
    st.session_state.m_cal_ev = n2.selectbox("Év:", list(range(ma.year - 2, ma.year + 4)), index=list(range(ma.year - 2, ma.year + 4)).index(st.session_state.m_cal_ev))
    st.session_state.m_cal_ho = n3.selectbox("Hónap:", list(range(1, 13)), index=st.session_state.m_cal_ho - 1, format_func=lambda x: ho_nevek[x - 1])
    if n4.button("▶", use_container_width=True):
        st.session_state.m_cal_ho = 1 if st.session_state.m_cal_ho == 12 else st.session_state.m_cal_ho + 1
        if st.session_state.m_cal_ho == 1:
            st.session_state.m_cal_ev += 1
        st.rerun()
    osszes_nap = sb.table("naptar").select("*").execute().data or []
    kn = st.date_input("Nap kiválasztása:", value=ma, key="m_cal_ed")
    kn_str = str(kn)
    ns = [x for x in osszes_nap if str(x.get("datum")) == kn_str]
    zar = any(bool(x.get("nap_zarolva")) for x in ns)
    zk = st.toggle("🔴 Nap zárolása / feloldása (Nem tervezhető)", value=zar)
    if zk != zar:
        if zk:
            sb.table("naptar").insert({"datum": kn_str, "idosav": "00:00-24:00", "ugyfel": "ZÁROLT NAP", "helyszin": "-", "feladat": "Nem tervezhető nap", "tipus": "Zárolás", "statusz": "🔴 ZÁROLT NAP", "nap_zarolva": True}).execute()
        else:
            sb.table("naptar").delete().eq("datum", kn_str).eq("nap_zarolva", True).execute()
        st.rerun()
    uj_ora = st.selectbox("Órasáv (0–24):", [f"{h:02d}:00-{h+1:02d}:00" if h < 23 else "23:00-24:00" for h in range(24)])
    uj_u = st.text_input("Ügyfél / Teendő:")
    if st.button("💾 Mentés a felhőbe", type="primary", use_container_width=True) and uj_u.strip():
        sb.table("naptar").insert({"datum": kn_str, "idosav": uj_ora, "ugyfel": uj_u.strip(), "helyszin": "-", "feladat": uj_u.strip(), "tipus": "Tervezett munka", "statusz": "Ütemezve", "nap_zarolva": False}).execute()
        st.success("✅ Mentve!")
        st.rerun()
    st.stop()

elif st.session_state.fo_ablak == "mentett_ajanlatok":
    st.markdown("<div class='kartya-doboz'><h3>📑 Mentett Ajánlatok & PDF-ek</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()
    if st.session_state.get("m_crm_pdf"):
        fn_p, b_p = st.session_state["m_crm_pdf"]
        if st.button("❌ Oldalnézet bezárása", type="primary", use_container_width=True):
            st.session_state["m_crm_pdf"] = None
            st.rerun()
        doc_v = fitz.open(stream=b_p, filetype="pdf")
        for pi in range(len(doc_v)):
            st.image(doc_v.load_page(pi).get_pixmap(dpi=200).tobytes("png"), use_container_width=True)
        doc_v.close()
        st.stop()
    ajanlatok = sb.table("ajanlatok").select("*").order("id", desc=True).execute().data or []
    pdf_f = sb.storage.from_(km.BUCKET_NEV).list("pdf") or []
    for a in ajanlatok:
        aid = a.get("id")
        ssz = a.get("sorszam") or f"CLA-{aid}"
        st_akt = str(a.get("statusz", "📝 Kiküldve / Függőben"))
        ikon = "✅" if "elfogadva" in st_akt.lower() else ("❌" if "elutasítva" in st_akt.lower() else ("💰" if "kifizetve" in st_akt.lower() else ("🛠️" if "elvégezve" in st_akt.lower() else "📝")))
        st.write(f"{ikon} **{ssz}** — **{a.get('ugyfel')}** ({km.szam_tisztit(a.get('vegosszeg')):,} HUF) | *{st_akt}*")
        c1, c2, c3, c4 = st.columns([1.2, 2.3, 0.9, 0.7])
        ep = next((f["name"] for f in pdf_f if ssz in str(f.get("name", ""))), None)
        if ep and c1.button("👁️", key=f"m_rd_{aid}"):
            st.session_state["m_crm_pdf"] = (ep, sb.storage.from_(km.BUCKET_NEV).download(f"pdf/{ep}"))
            st.rerun()
        sst = c2.selectbox("Állapot:", ["📝 Kiküldve / Függőben", "🛠️ Munka elvégezve", "💰 Kifizetve"], key=f"m_ss_{aid}")
        if c3.button("💾", key=f"m_sv_{aid}"):
            sb.table("ajanlatok").update({"statusz": sst}).eq("id", aid).execute()
            st.rerun()
        if c4.button("🗑️", key=f"m_dl_{aid}"):
            sb.table("ajanlatok").delete().eq("id", aid).execute()
            st.rerun()
    st.stop()

elif st.session_state.fo_ablak == "ertesitesek":
    st.markdown("<div class='kartya-doboz'><h3>🔔 Értesítések</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()
    for idx, e in enumerate(km.ertesitesek_lekerdezese(sb)):
        st.info(f"**{e['cim']}** — {e['szoveg']}")
        c1, c2, c3 = st.columns(3)
        if c1.button("📅 Naptár", key=f"mem_{idx}"):
            st.session_state.fo_ablak = "munkanaptar"
            st.rerun()
        if c2.button("📑 Ajánlat", key=f"mea_{idx}"):
            st.session_state.fo_ablak = "mentett_ajanlatok"
            st.rerun()
        if c3.button("✅ Kész", key=f"med_{idx}"):
            st.session_state.elrejtett_lebegok.add(f"{e['cim']}_{e['szoveg']}")
            st.rerun()
    st.stop()
elif st.session_state.fo_ablak == "uj_ajanlat":
    if st.button("❌ Új árajánlat ablak bezárása", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()
    FAZ = ["1. Ügyfél", "2. Árajánlat", "3. Űrlap [X]", "4. Kamera", "5. Naptár", "6. Aláírás", "7. Összesítő"]
    fc = st.columns(len(FAZ))
    for i, fn in enumerate(FAZ):
        if fc[i].button(f"🟡 {fn}" if i == st.session_state.tervezet_fazis else fn, key=f"mf_{i}", use_container_width=True):
            st.session_state.tervezet_fazis = i
            st.rerun()

    if st.session_state.tervezet_fazis == 0:
        dok_op = ["1. Árajánlat", "2. Munka Megrendelőlap", "3. Vállalkozási Szerződés", "4. Pótmunka-megrendelő", "5. Nyomáspróba Jegyzőkönyv (MSZ EN 806-4)", "6. Műszaki Átadás-átvételi Jegyzőkönyv", "7. SOS Kármentési Megbízás és Munkalap"]
        st.session_state.kivalasztott_dok = [d for d in dok_op if st.checkbox(d, value=(d in st.session_state.kivalasztott_dok), key=f"mkd_{d}")]
        u = st.session_state.ugyfel
        u["nev"] = st.text_input("Ügyfél neve *:", value=u["nev"])
        u["irsz"] = st.text_input("Irányítószám:", value=u["irsz"], max_chars=4)
        if len(u["irsz"]) == 4 and not u["varos"]:
            u["varos"] = irsz_mod.varos_keres(u["irsz"])
        u["varos"] = st.text_input("Város:", value=u["varos"])
        u["utca"] = st.text_input("Utca, házszám:", value=u["utca"])
        u["tel"] = st.text_input("Telefon:", value=u["tel"])
        u["email"] = st.text_input("E-mail:", value=u["email"])
        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True) and u["nev"].strip():
            st.session_state.mentett_fazisok.add(0)
            st.success("✅ Mentve!")
        if b2.button("➡️ TOVÁBB", disabled=(0 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 1
            st.rerun()

    elif st.session_state.tervezet_fazis == 1:
        if os.path.exists("sajat_munkadijak.csv"):
            df_m = pd.read_csv("sajat_munkadijak.csv", sep=";", encoding="utf-8-sig")
            tn = st.selectbox("Munkadíj:", df_m["Megnevezes"].tolist())
            sor = df_m[df_m["Megnevezes"] == tn].iloc[0]
            ar = st.number_input("Munkadíj egységár (HUF):", min_value=0, value=km.szam_tisztit(sor["Tol"]), step=500)
            mn = st.number_input("Mennyiség:", min_value=1, value=1)
            if st.button("➕ Munkadíj hozzáadása", type="primary", use_container_width=True):
                st.session_state.kosar.append({"Típus": "Munkadíj", "Megnevezés": tn, "Mennyiség": mn, "Egységár": ar, "Összesen": ar * mn})
                st.rerun()
        df_a = pd.read_csv("anyaglista.csv", sep=";", encoding="utf-8-sig") if os.path.exists("anyaglista.csv") else pd.DataFrame(km.ALAP_ANYAGOK)
        nc = next((c for c in df_a.columns if "nev" in c.lower() or "megnevez" in c.lower()), df_a.columns[0])
        ac = next((c for c in df_a.columns if "ar" in c.lower() or "ár" in c.lower()), df_a.columns[-1])
        ker_m = st.text_input("🔍 Intelligens anyagkereső (helyi + internet):")
        if ker_m.strip() and st.button("🌐 Internetes keresés erre az anyagra", key="m_ar_on"):
            for ot in km.online_anyag_kereses(ker_m.strip())[:4]:
                st.info(f"🌐 **{ot['cim']}** — 💰 {ot['becsult_ar']:,} HUF")
                if st.button(f"➕ Ajánlatba ({ot['becsult_ar']:,} HUF)", key=f"m_on_add_{ot['cim'][:20]}"):
                    st.session_state.kosar.append({"Típus": "Anyag", "Megnevezés": ot["cim"][:60], "Mennyiség": 1, "Egységár": ot["becsult_ar"] or 5000, "Összesen": ot["becsult_ar"] or 5000})
                    st.rerun()
        sza = df_a[df_a[nc].astype(str).str.lower().str.contains(ker_m.lower(), na=False)] if ker_m else df_a
        aop = {f"{r[nc]} — {km.szam_tisztit(r[ac]):,} HUF": (str(r[nc]), km.szam_tisztit(r[ac])) for _, r in sza.head(100).iterrows()}
        if aop:
            va = st.selectbox("Anyagkészlet (árakkal):", list(aop.keys()))
            am = st.number_input("Anyag db:", min_value=1, value=1)
            if st.button("➕ Anyag hozzáadása", use_container_width=True):
                an, ea = aop[va]
                st.session_state.kosar.append({"Típus": "Anyag", "Megnevezés": an, "Mennyiség": am, "Egységár": ea, "Összesen": ea * am})
                st.rerun()
        for i, it in enumerate(st.session_state.kosar):
            c1, c2 = st.columns([4.5, 0.7])
            c1.write(f"**{i+1}.** {it['Megnevezés']} = **{it['Összesen']:,} HUF**")
            if c2.button("🗑️", key=f"mdk_{i}"):
                st.session_state.kosar.pop(i)
                st.rerun()
        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(1)
        if b2.button("➡️ TOVÁBB", disabled=(1 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 2
            st.rerun()

    elif st.session_state.tervezet_fazis == 2:
        da = st.session_state.dok_adatok
        da["nyomas_szemrevetelezes"] = st.checkbox("[ X ] Kötések szemrevételezése hibátlan", value=da["nyomas_szemrevetelezes"])
        da["nyomas_tomorsegi"] = st.checkbox("[ X ] Műszeres tömörségi próba teljesült", value=da["nyomas_tomorsegi"])
        da["atadas_nyilatkozat"] = st.checkbox("[ X ] Kezelés és karbantartás ismertetve", value=da["atadas_nyilatkozat"])
        da["sos_elzaras"] = st.checkbox("[ X ] SOS azonnali vízelzárás / szakaszolás elvégezve", value=da["sos_elzaras"])
        da["sos_vegleges"] = st.checkbox("[ X ] SOS végleges javítás és nyomáspróba elvégezve", value=da["sos_vegleges"])
        da["megjegyzes"] = st.text_area("Megjegyzés:", value=da["megjegyzes"])
        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(2)
        if b2.button("➡️ TOVÁBB", disabled=(2 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 3
            st.rerun()

    elif st.session_state.tervezet_fazis == 3:
        if "kam_sz" not in st.session_state:
            st.session_state.kam_sz = 0
        kam = st.camera_input("📸 Helyszíni fotó készítése:", key=f"mkam_{st.session_state.kam_sz}")
        if kam:
            st.session_state.fotok.append({"nev": f"Foto_{len(st.session_state.fotok)+1}", "bytes": kam.getvalue(), "idopont": datetime.now().strftime("%Y%m%d_%H%M%S")})
            st.session_state.kam_sz += 1
            st.rerun()
        for idx, fk in enumerate(list(st.session_state.fotok)):
            c1, c2, c3 = st.columns([1, 3, 0.7])
            c1.image(fk["bytes"], width=65)
            fk["nev"] = c2.text_input("Név:", value=fk["nev"], key=f"mfn_{idx}")
            if c3.button("🗑️", key=f"mfd_{idx}"):
                st.session_state.fotok.pop(idx)
                st.rerun()
        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(3)
        if b2.button("➡️ TOVÁBB", disabled=(3 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 4
            st.rerun()

    elif st.session_state.tervezet_fazis == 4:
        nf = st.session_state.naptar_foglalas
        nf["kezdo_datum"] = st.date_input("Dátum:", value=nf["kezdo_datum"])
        nf["feladat"] = st.text_input("Feladat:", value=nf["feladat"])
        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(4)
        if b2.button("➡️ TOVÁBB", disabled=(4 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 5
            st.rerun()

    elif st.session_state.tervezet_fazis == 5:
        components.html("""<div style="border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:6px;"><canvas id="mp" width="380" height="160" style="width:100%;height:160px;touch-action:none;"></canvas><button type="button" onclick="var d=document.getElementById('mp').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='M_AL'){Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));break;}" style="width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;">✍️ Aláírás rögzítése</button></div><script>var c=document.getElementById('mp'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>""", height=220)
        mb = st.text_area("M_AL", height=1, label_visibility="collapsed")
        if mb and mb.startswith("data:image/png;base64,"):
            open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(mb.split(",")[1]))
            st.success("✅ Rögzítve!")
        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(5)
        if b2.button("➡️ TOVÁBB", disabled=(5 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 6
            st.rerun()

    elif st.session_state.tervezet_fazis == 6:
        import dokumentumok as dok
        importlib.reload(dok)
        u = st.session_state.ugyfel
        da = st.session_state.dok_adatok
        nf = st.session_state.naptar_foglalas
        tk = km.terc_kalkulacio(st.session_state.kosar)
        tcim = f"{u['irsz']} {u['varos']}, {u['utca']}".strip()
        urlap = "\n".join([
            dok.jelolonegyzet_szoveg(da["nyomas_szemrevetelezes"], "Szemrevételezés hibátlan"),
            dok.jelolonegyzet_szoveg(da["nyomas_tomorsegi"], "Tömörségi próba teljesült"),
            dok.jelolonegyzet_szoveg(da["sos_elzaras"], "SOS vízelzárás elvégezve")
        ])
        tsz = "\n".join([f"- {x['Megnevezés']}: {x['Összesen']:,} Ft" for x in st.session_state.kosar]) + f"\n\n{urlap}\n{da['megjegyzes']}"
        vk = os.path.abspath("vallalkozo_alairas.png") if os.path.exists("vallalkozo_alairas.png") else ""
        uk = os.path.abspath("ugyfel_alairas_akt.png") if os.path.exists("ugyfel_alairas_akt.png") else ""
        pdfs = []
        for idx, dt in enumerate(list(st.session_state.kivalasztott_dok)):
            cs = {
                "sorszam": datetime.now().strftime("%Y-%m%d"),
                "ugyfel_nev": u["nev"], "ugyfel_cim": tcim, "ugyfel_tel": u["tel"], "ugyfel_email": u["email"],
                "kezdes": str(nf["kezdo_datum"]), "befejezes": str(nf["kezdo_datum"]), "fizetes": "Készpénz",
                "leiras": tsz, "munka_ar": str(tk["munkadij"]), "anyag_ar": str(tk["anyag"]), "vegosszeg": str(tk["vegosszeg"]),
                "bal_alairas_kep": uk, "jobb_alairas_kep": vk,
                "sos_elzaras": da["sos_elzaras"], "sos_vegleges": da["sos_vegleges"]
            }
            pb = dok.general_sos_karmentesi_munkalap(cs) if dt.startswith("7.") else dok.general_megrendelolap(cs)
            fn = f"CL_AquaPipe_{biztonsagos_nev(dt)}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            pdfs.append((fn, pb.getvalue(), dt))
            st.write(f"📄 **{dt}** — {u['nev']}")

        if st.session_state.fotok:
            pdf_fb = dok.general_fotodokumentacio_pdf({"ugyfel_nev": u["nev"], "ugyfel_cim": tcim, "kezdes": str(nf["kezdo_datum"])}, st.session_state.fotok).getvalue()
            pdfs.append((f"CL_AquaPipe_Fotodokumentacio_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf", pdf_fb, "Fotódokumentáció"))
            if st.button(f"📁 Fotók mappa megnyitása ({len(st.session_state.fotok)} db kép)", use_container_width=True):
                st.session_state["m_gal_open"] = not st.session_state.get("m_gal_open", False)
                st.rerun()
            if st.session_state.get("m_gal_open"):
                gi = st.session_state.get("m_gal_i", 0) % len(st.session_state.fotok)
                st.image(st.session_state.fotok[gi]["bytes"], caption=f"{gi+1}/{len(st.session_state.fotok)} — {st.session_state.fotok[gi]['nev']}", use_container_width=True)
                g1, g2 = st.columns(2)
                if g1.button("◀ Előző", use_container_width=True):
                    st.session_state["m_gal_i"] = (gi - 1) % len(st.session_state.fotok)
                    st.rerun()
                if g2.button("Következő ▶", use_container_width=True):
                    st.session_state["m_gal_i"] = (gi + 1) % len(st.session_state.fotok)
                    st.rerun()
        if st.button("☁️ Mentés közös felhőbe & Mentett ajánlatokba", type="primary", use_container_width=True):
            ut_ssz = ""
            for fn, fb, dn in pdfs:
                ssz = km.uj_ajanlat_sorszam(sb)
                ut_ssz = ssz
                sb.storage.from_(km.BUCKET_NEV).upload(f"pdf/{ssz}_{fn}", fb, {"content-type": "application/pdf", "x-upsert": "true"})
                sb.table("ajanlatok").insert({
                    "sorszam": ssz, "datum": datetime.now().strftime("%Y.%m.%d."),
                    "ugyfel": u["nev"] or "Ügyfél", "cim": tcim, "vegosszeg": str(tk["vegosszeg"]),
                    "statusz": f"📝 Kiküldve / Függőben ({dn})", "tetelek": tsz[:500]
                }).execute()
            for fk in st.session_state.fotok:
                f_nev = f"{biztonsagos_nev(u['nev'] or 'Ugyfel')}_{biztonsagos_nev(fk['nev'])}_{fk['idopont']}.jpg"
                sb.storage.from_(km.BUCKET_NEV).upload(f"fotok/{f_nev}", fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
            st.session_state["m_ut_ssz"] = ut_ssz
            st.success("✅ Teljes PDF + Fotók csomag elmentve a közös felhőbe!")

        if st.button("✉️ Küldés E-mail Irányítóközpontban (PDF + Fotók csomag)", use_container_width=True):
            csomag_fajlok = [(fn, fb) for fn, fb, _ in pdfs] + [(f"{biztonsagos_nev(fk['nev'])}.jpg", fk["bytes"]) for fk in st.session_state.fotok]
            st.session_state["email_elokeszites"] = {
                "cimzett": u["email"],
                "targy": f"CL-AquaPipe Dokumentumok & Fotók — {u['nev']}",
                "szoveg": f"Tisztelt {u['nev']}!\n\n{tsz}",
                "sorszam": st.session_state.get("m_ut_ssz", km.uj_ajanlat_sorszam(sb)),
                "pdfek": csomag_fajlok
            }
            st.session_state.fo_ablak = "email_kozpont"
            st.rerun()
