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

@st.cache_data
def get_logo_b64():
    if os.path.exists("logo.png"):
        with open("logo.png", "rb") as lf:
            return base64.b64encode(lf.read()).decode()
    return ""

@st.cache_data(ttl=60)
def betolt_ugyfelek():
    return sb.table("ugyfelek").select("*").order("nev").execute().data or []

@st.cache_data(ttl=60)
def betolt_ajanlatok():
    return sb.table("ajanlatok").select("*").order("id", desc=True).execute().data or []

@st.cache_data(ttl=60)
def betolt_naptar():
    return sb.table("naptar").select("*").execute().data or []

def cache_urites():
    betolt_ugyfelek.clear()
    betolt_ajanlatok.clear()
    betolt_naptar.clear()

st.markdown(f"""
<style>
    header, footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], .viewerBadge_container__1QSob {{ display: none !important; visibility: hidden !important; }}
    .stApp {{ background-color: #0B2545 !important; background-image: url("data:image/png;base64,{get_logo_b64()}") !important; background-size: cover !important; background-position: center !important; background-attachment: fixed !important; }}
    .block-container {{ padding-top: 0.5rem !important; padding-bottom: 2.5rem !important; max-width: 760px !important; }}
    h1, h2, h3, h4, h5, [data-testid="stHeadingWithActionElements"] *, [data-testid="stSubheader"] *, summary p, summary span, label, .stMarkdown p, .stMarkdown span, .stCheckbox span, [data-testid="stCaptionContainer"], [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {{ color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; text-shadow: 0 2px 6px rgba(0,0,0,0.95) !important; }}
    [data-testid="stHeadingWithActionElements"], [data-testid="stSubheader"], [data-testid="stMetric"], [data-testid="stExpander"] {{ background: rgba(11, 37, 69, 0.92) !important; border: 2px solid #D4AF37 !important; border-radius: 12px !important; padding: 8px !important; }}
    input, textarea, select, [data-baseweb="select"] > div, [data-baseweb="input"] > div {{ background-color: #FFFFFF !important; color: #000000 !important; -webkit-text-fill-color: #000000 !important; border: 2px solid #D4AF37 !important; border-radius: 10px !important; font-size: 16px !important; font-weight: 600 !important; }}
    .kartya-doboz {{ background: rgba(11, 37, 69, 0.94); border: 2px solid #D4AF37; border-radius: 14px; padding: 12px; margin-bottom: 10px; }}
    div.stButton > button {{ border-radius: 12px !important; font-weight: 800 !important; border: 2px solid #D4AF37 !important; }}
    button[kind="primary"] {{ background: linear-gradient(135deg, #D4AF37, #B8860B) !important; color: #0B2545 !important; -webkit-text-fill-color: #0B2545 !important; min-height: 46px !important; }}
    button[kind="secondary"] {{ background: rgba(11, 37, 69, 0.94) !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; min-height: 44px !important; }}
</style>
""", unsafe_allow_html=True)

def biztonsagos_nev(szoveg):
    norm = unicodedata.normalize("NFKD", str(szoveg or "fajl")).encode("ASCII", "ignore").decode("ASCII")
    return re.sub(r"[^A-Za-z0-9_-]", "_", norm).strip("_") or "CL_Fajl"
def uj_tervezet_init():
    st.session_state.tervezet_fazis = 0
    st.session_state.mentett_fazisok = set()
    st.session_state.kivalasztott_dok = ["1. Árajánlat", "2. Munka Megrendelőlap"]
    st.session_state.ugyfel = {"nev": "", "orszag": "Magyarország", "irsz": "", "varos": "", "utca": "", "hsz": "", "tel": "", "adoszam": "", "email": ""}
    st.session_state.kosar = []
    st.session_state.dok_adatok = {"nyomas_szemrevetelezes": True, "nyomas_tomorsegi": True, "atadas_nyilatkozat": True, "sos_elzaras": True, "sos_vegleges": True, "megjegyzes": ""}
    st.session_state.fotok = []
    st.session_state.naptar_foglalas = {"kezdo_datum": date.today(), "feladat": ""}
    if os.path.exists("ugyfel_alairas_akt.png"):
        os.remove("ugyfel_alairas_akt.png")

if "fo_ablak" not in st.session_state:
    st.session_state.fo_ablak = "fooldal"
    uj_tervezet_init()

if st.session_state.fo_ablak == "fooldal":
    st.markdown("<div class='kartya-doboz' style='text-align:center;'><h3 style='color:#D4AF37;margin:0;'>🔧 CL-AquaPipe Mobil Központ</h3></div>", unsafe_allow_html=True)
    c_s1, c_s2 = st.columns([2, 1.3])
    if c_s1.button("🔄 Szinkronizálás (Mobil ↔ PC)", type="primary", use_container_width=True):
        cache_urites()
        for fnev in ["sajat_munkadijak.csv", "anyaglista.csv", "vallalkozo_alairas.png"]:
            try:
                ad = sb.storage.from_(km.BUCKET_NEV).download(f"rendszer/{fnev}")
                if ad: open(fnev, "wb").write(ad)
            except Exception:
                pass
        st.success(f"✅ Frissítve! ({datetime.now().strftime('%H:%M:%S')})")
    with c_s2:
        with st.popover("🤖 AI Asszisztens", use_container_width=True):
            ai_k = st.text_input("Kérdezz (TERC 2026, szabvány):", key="m_ai_q")
            if st.button("🌐 Élő keresés", key="m_ai_go", type="primary") and ai_k.strip():
                st.info(km.ai_asszisztens_valasz(ai_k))

    ert_db = len(km.ertesitesek_lekerdezese(sb))
    st.markdown("<style>div[data-testid='column'] button { height: 115px !important; white-space: pre-wrap !important; font-size: 15px !important; }</style>", unsafe_allow_html=True)
    r1c1, r1c2 = st.columns(2)
    if r1c1.button("🧮\n\nÚJ ÁRAJÁNLAT &\nDOKUMENTUMOK", use_container_width=True): uj_tervezet_init(); st.session_state.fo_ablak = "uj_ajanlat"; st.rerun()
    if r1c2.button("📅\n\nMUNKANAPTÁR\n(HAVI NÉZET)", use_container_width=True): st.session_state.fo_ablak = "munkanaptar"; st.rerun()
    r2c1, r2c2 = st.columns(2)
    if r2c1.button("📑\n\nMENTETT AJÁNLATOK\n& PDF-EK", use_container_width=True): st.session_state.fo_ablak = "mentett_ajanlatok"; st.rerun()
    if r2c2.button("✉️\n\nE-MAIL\nIRÁNYÍTÓKÖZPONT", use_container_width=True): st.session_state.fo_ablak = "email_kozpont"; st.rerun()
    r3c1, r3c2 = st.columns(2)
    if r3c1.button("🗄️\n\nTÖRZSADATBÁZIS\n(ÜGYFÉL / TERC)", use_container_width=True): st.session_state.fo_ablak = "torzsadatbazis"; st.rerun()
    if r3c2.button("🌐\n\nONLINE KERESŐ\n(ANYAG / TERC 2026)", use_container_width=True): st.session_state.fo_ablak = "online_kereso"; st.rerun()
    if st.button(f"🔔 ÉRTESÍTÉSEK ({ert_db} új)" if ert_db else "🔔 ÉRTESÍTÉSEK", use_container_width=True): st.session_state.fo_ablak = "ertesitesek"; st.rerun()
    st.stop()

elif st.session_state.fo_ablak == "email_kozpont":
    st.markdown("<div class='kartya-doboz'><h3>✉️ Mobil E-mail Irányítóközpont</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    fiok = km.gmail_fiok_betolt(sb)
    if not fiok.get("email") or not fiok.get("jelszo"):
        st.warning("🔐 Google fiók egyszeri csatlakoztatása (16 betűs Alkalmazásjelszóval):")
        ge = st.text_input("Google e-mail cím:", value=fiok.get("email", ""))
        gp = st.text_input("16 betűs Google Alkalmazásjelszó:", type="password")
        if st.button("💾 Fiók mentése (PC + Mobil)", type="primary", use_container_width=True) and ge.strip() and gp.strip():
            km.gmail_fiok_ment(sb, ge, gp); st.success("✅ Mentve!"); st.rerun()
        st.stop()
    em_t1, em_t2, em_t3 = st.tabs(["📥 Beérkező", "✍️ Küldés", "⚙️ Fiók"])
    with em_t1:
        if st.button("🔄 Frissítés", type="primary", use_container_width=True):
            try:
                st.session_state["m_lev"] = km.gmail_szinkron_es_valaszok(fiok["email"], fiok["jelszo"], sb, limit=10)
                cache_urites(); st.success("✅ Frissítve!")
            except Exception as ex: st.error(f"Hiba: {ex}")
        for lv in st.session_state.get("m_lev", []):
            with st.expander(f"📩 {lv['targy']}"): st.write(lv["szoveg"])
    with em_t2:
        elo = st.session_state.get("email_elokeszites", {})
        uc = st.text_input("Címzett:", value=elo.get("cimzett", ""))
        ut = st.text_input("Tárgy:", value=elo.get("targy", "CL-AquaPipe Dokumentumok"))
        us = st.text_area("Üzenet:", value=elo.get("szoveg", "Tisztelt Ügyfelünk!\n\nMellékelten küldjük a dokumentumokat."), height=130)
        cs = elo.get("pdfek", [])
        if st.button("📤 E-mail küldése (Elfogadás/Elutasítás gombokkal)", type="primary", use_container_width=True):
            try:
                km.email_kuldes_valaszgombokkal(fiok["email"], fiok["jelszo"], uc.strip(), ut, us, elo.get("sorszam", km.uj_ajanlat_sorszam(sb)), cs)
                st.success("✅ Elküldve!")
            except Exception as ex: st.error(f"Hiba: {ex}")
    with em_t3:
        st.info(f"Fiók: **{fiok['email']}**")
        if st.button("🔓 Fiók módosítása"):
            if os.path.exists("gmail_fiok.json"): os.remove("gmail_fiok.json")
            km.gmail_fiok_ment(sb, "", ""); st.rerun()
    st.stop()
elif st.session_state.fo_ablak == "online_kereso":
    st.markdown("<div class='kartya-doboz'><h3>🌐 Élő Online Anyag- & TERC 2026 Kereső</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    kt1, kt2 = st.tabs(["📦 Anyagok", "📐 TERC / Normagyűjtemény 2026"])
    with kt1:
        mq = st.text_input("Anyag keresése (pl. Hajdu bojler, cső):")
        if st.button("🔍 Keresés", key="m_oa_b", type="primary", use_container_width=True) and mq.strip():
            st.session_state["m_oa_r"] = km.online_anyag_kereses(mq.strip())
        for idx, t in enumerate(st.session_state.get("m_oa_r", [])):
            st.info(f"**{t['cim']}** — 💰 {t['ar']:,} HUF")
            if st.button(f"💾 Mentés anyaglistába ({t['ar']:,} HUF)", key=f"m_oa_s_{idx}"):
                uj_s = pd.DataFrame([{"Megnevezes": t["cim"][:70], "Egyseg": "db", "Ar": t["ar"] or 5000}])
                df_r = pd.read_csv("anyaglista.csv", sep=";", encoding="utf-8-sig") if os.path.exists("anyaglista.csv") else pd.DataFrame(columns=["Megnevezes", "Egyseg", "Ar"])
                pd.concat([df_r, uj_s], ignore_index=True).to_csv("anyaglista.csv", sep=";", index=False, encoding="utf-8-sig")
                sb.storage.from_(km.BUCKET_NEV).upload("rendszer/anyaglista.csv", open("anyaglista.csv", "rb").read(), {"x-upsert": "true"})
                st.success("✅ Elmentve!")
    with kt2:
        tq = st.text_input("Munkanem / ÖN-26 kód:")
        if st.button("🔍 TERC 2026 keresés", key="m_tc_b", type="primary", use_container_width=True) and tq.strip():
            st.session_state["m_tc_r"] = km.online_terc_2026_kereses(tq.strip())
        for tr in st.session_state.get("m_tc_r", []):
            st.info(f"**{tr['cim']}**\n\n{tr['leiras']}")
    st.stop()

elif st.session_state.fo_ablak == "munkanaptar":
    st.markdown("<div class='kartya-doboz'><h3>📅 Interaktív Munkanaptár (Havi nézet)</h3></div>", unsafe_allow_html=True)
    c_n1, c_n2 = st.columns([2, 1.3])
    if c_n1.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    if c_n2.button("🔄 Szinkron", type="primary", use_container_width=True): betolt_naptar.clear(); st.rerun()

    ma = date.today()
    if "m_cal_ev" not in st.session_state: st.session_state.m_cal_ev = ma.year
    if "m_cal_ho" not in st.session_state: st.session_state.m_cal_ho = ma.month
    ho_nevek = ["Január", "Február", "Március", "Április", "Május", "Június", "Július", "Augusztus", "Szeptember", "Október", "November", "December"]
    n1, n2, n3, n4 = st.columns([0.7, 1.3, 1.4, 0.7])
    if n1.button("◀", use_container_width=True):
        st.session_state.m_cal_ho = 12 if st.session_state.m_cal_ho == 1 else st.session_state.m_cal_ho - 1
        if st.session_state.m_cal_ho == 12: st.session_state.m_cal_ev -= 1
        st.rerun()
    st.session_state.m_cal_ev = n2.selectbox("Év:", list(range(ma.year - 2, ma.year + 4)), index=list(range(ma.year - 2, ma.year + 4)).index(st.session_state.m_cal_ev))
    st.session_state.m_cal_ho = n3.selectbox("Hó:", list(range(1, 13)), index=st.session_state.m_cal_ho - 1, format_func=lambda x: ho_nevek[x - 1])
    if n4.button("▶", use_container_width=True):
        st.session_state.m_cal_ho = 1 if st.session_state.m_cal_ho == 12 else st.session_state.m_cal_ho + 1
        if st.session_state.m_cal_ho == 1: st.session_state.m_cal_ev += 1
        st.rerun()

    osszes_nap = betolt_naptar()
    het_napok = ["H", "K", "Sze", "Cs", "P", "Szo", "V"]
    fejlec = "".join([f"<div style='text-align:center;color:#D4AF37;font-weight:bold;font-size:12px;'>{h}</div>" for h in het_napok])
    cellak, n_json = "", {}
    for het in calendar.monthcalendar(st.session_state.m_cal_ev, st.session_state.m_cal_ho):
        for nap in het:
            if nap == 0:
                cellak += "<div></div>"
            else:
                ds = f"{st.session_state.m_cal_ev}-{st.session_state.m_cal_ho:02d}-{nap:02d}"
                ns = [x for x in osszes_nap if str(x.get("datum")) == ds]
                zar = any(bool(x.get("nap_zarolva")) for x in ns)
                potty = "🔴" if zar else ("🟡" if ns else "🟢")
                n_json[ds] = "<b>🔴 ZÁROLT NAP</b>" if zar else ("<br>".join([f"• <b>{r.get('idosav')}</b>: {r.get('ugyfel')} ({r.get('feladat')})" for r in ns]) if ns else "<b>🟢 Szabad nap</b>")
                cellak += f"<div onclick=\"nyit('{ds}')\" style='background:#FFF;border-radius:8px;height:48px;display:flex;flex-direction:column;align-items:center;justify-content:center;cursor:pointer;border:1px solid #CBD5E1;'><b style='color:#0B2545;font-size:14px;'>{nap}</b><span style='font-size:11px;'>{potty}</span></div>"
    components.html(f"<div style='display:grid;grid-template-columns:repeat(7,1fr);gap:4px;background:rgba(11,37,69,0.94);padding:8px;border-radius:12px;border:2px solid #D4AF37;'>{fejlec}{cellak}</div><div id='m' onclick='this.style.display=\"none\"' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.6);align-items:center;justify-content:center;'><div onclick='event.stopPropagation()' style='background:#FFF;color:#0B2545;border:3px solid #D4AF37;border-radius:12px;padding:14px;width:90%;max-width:340px;font-family:sans-serif;'><h4 id='md' style='margin:0 0 8px 0;'></h4><div id='mt'></div></div></div><script>var a={json.dumps(n_json,ensure_ascii=False)};function nyit(d){{document.getElementById('md').innerText='📅 '+d;document.getElementById('mt').innerHTML=a[d];document.getElementById('m').style.display='flex';}}</script>", height=375)

    kn = st.date_input("Nap szerkesztése:", value=ma, key="m_ced")
    kns = str(kn)
    ns = [x for x in osszes_nap if str(x.get("datum")) == kns]
    zar = any(bool(x.get("nap_zarolva")) for x in ns)
    zk = st.toggle("🔴 Nap zárolása / feloldása", value=zar)
    if zk != zar:
        if zk: sb.table("naptar").insert({"datum": kns, "idosav": "00:00-24:00", "ugyfel": "ZÁROLT NAP", "helyszin": "-", "feladat": "Zárolva", "tipus": "Zárolás", "statusz": "🔴 ZÁROLT", "nap_zarolva": True}).execute()
        else: sb.table("naptar").delete().eq("datum", kns).eq("nap_zarolva", True).execute()
        betolt_naptar.clear(); st.rerun()
    ora = st.selectbox("Órasáv (0–24):", [f"{h:02d}:00-{h+1:02d}:00" if h < 23 else "23:00-24:00" for h in range(24)])
    uj_u = st.text_input("Ügyfél / Teendő:")
    if st.button("💾 Mentés a felhőbe", type="primary", use_container_width=True) and uj_u.strip():
        sb.table("naptar").insert({"datum": kns, "idosav": ora, "ugyfel": uj_u.strip(), "helyszin": "-", "feladat": uj_u.strip(), "tipus": "Tervezett", "statusz": "Ütemezve", "nap_zarolva": False}).execute()
        betolt_naptar.clear(); st.success("✅ Elmentve!"); st.rerun()
    for r in ns:
        if not r.get("nap_zarolva"):
            c1, c2 = st.columns([4, 0.8])
            c1.info(f"🟡 **{r.get('idosav')}** — {r.get('ugyfel')}")
            if c2.button("🗑️", key=f"m_nd_{r.get('id')}"):
                sb.table("naptar").delete().eq("id", r.get("id")).execute(); betolt_naptar.clear(); st.rerun()
    st.stop()
elif st.session_state.fo_ablak == "mentett_ajanlatok":
    st.markdown("<div class='kartya-doboz'><h3>📑 Mentett Ajánlatok & PDF-ek</h3></div>", unsafe_allow_html=True)
    c_m1, c_m2 = st.columns([2, 1.3])
    if c_m1.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    if c_m2.button("🔄 Szinkron", type="primary", use_container_width=True): betolt_ajanlatok.clear(); st.rerun()
    if st.session_state.get("m_crm_pdf"):
        fn_p, b_p = st.session_state["m_crm_pdf"]
        if st.button("❌ Oldalnézet bezárása", type="primary", use_container_width=True): st.session_state["m_crm_pdf"] = None; st.rerun()
        doc_v = fitz.open(stream=b_p, filetype="pdf")
        for pi in range(len(doc_v)): st.image(doc_v.load_page(pi).get_pixmap(dpi=200).tobytes("png"), use_container_width=True)
        doc_v.close(); st.stop()
    ajanlatok = betolt_ajanlatok()
    pdf_f = sb.storage.from_(km.BUCKET_NEV).list("pdf") or []
    for a in ajanlatok:
        aid = a.get("id"); ssz = a.get("sorszam") or f"CLA-{aid}"; st_akt = str(a.get("statusz", ""))
        ikon = "✅" if "elfogadva" in st_akt.lower() else ("❌" if "elutasítva" in st_akt.lower() else ("💰" if "kifizetve" in st_akt.lower() else ("🛠️" if "elvégezve" in st_akt.lower() else "📝")))
        st.write(f"{ikon} **{ssz}** — **{a.get('ugyfel')}** ({km.szam_tisztit(a.get('vegosszeg')):,} HUF) | *{st_akt}*")
        c1, c2, c3, c4 = st.columns([1.2, 2.3, 0.9, 0.7])
        ep = next((f["name"] for f in pdf_f if ssz in str(f.get("name", ""))), None)
        if ep and c1.button("👁️", key=f"m_rd_{aid}"): st.session_state["m_crm_pdf"] = (ep, sb.storage.from_(km.BUCKET_NEV).download(f"pdf/{ep}")); st.rerun()
        sst = c2.selectbox("Állapot:", ["📝 Kiküldve / Függőben", "🛠️ Munka elvégezve", "💰 Kifizetve"], key=f"m_ss_{aid}")
        if c3.button("💾", key=f"m_sv_{aid}"): sb.table("ajanlatok").update({"statusz": sst}).eq("id", aid).execute(); betolt_ajanlatok.clear(); st.rerun()
        if c4.button("🗑️", key=f"m_dl_{aid}"):
            sb.table("ajanlatok").delete().eq("id", aid).execute()
            if ep: sb.storage.from_(km.BUCKET_NEV).remove([f"pdf/{ep}"])
            betolt_ajanlatok.clear(); st.rerun()
    st.stop()

elif st.session_state.fo_ablak == "torzsadatbazis":
    st.markdown("<div class='kartya-doboz'><h3>🗄️ Törzsadatbázis</h3></div>", unsafe_allow_html=True)
    c_t1, c_t2 = st.columns([2, 1.3])
    if c_t1.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    if c_t2.button("🔄 Szinkron", type="primary", use_container_width=True): betolt_ugyfelek.clear(); st.rerun()
    mt1, mt2 = st.tabs(["👥 Ügyfelek", "📐 TERC 2026 & Anyagok"])
    with mt1:
        with st.expander("➕ Új ügyfél"):
            un = st.text_input("Név:"); uc = st.text_input("Cím:"); ut = st.text_input("Telefon:"); ue = st.text_input("E-mail:")
            if st.button("💾 Mentés", type="primary", use_container_width=True) and un.strip():
                sb.table("ugyfelek").insert({"nev": un.strip(), "cim": uc.strip(), "telefon": ut.strip(), "email": ue.strip(), "ingatlan": "Családi ház", "letrehozva": datetime.now().strftime("%Y.%m.%d.")}).execute()
                betolt_ugyfelek.clear(); st.rerun()
        for u in betolt_ugyfelek():
            uid = u.get("id")
            c1, c2, c3 = st.columns([3.5, 0.8, 0.7])
            c1.info(f"👤 **{u.get('nev')}** | {u.get('cim')} | 📞 {u.get('telefon')}")
            if c2.button("✏️", key=f"m_ued_{uid}"): st.session_state["m_suid"] = uid; st.rerun()
            if c3.button("🗑️", key=f"m_udl_{uid}"): sb.table("ugyfelek").delete().eq("id", uid).execute(); betolt_ugyfelek.clear(); st.rerun()
            if st.session_state.get("m_suid") == uid:
                sn = st.text_input("Név:", value=u.get("nev", ""), key=f"msn_{uid}")
                sc = st.text_input("Cím:", value=u.get("cim", ""), key=f"msc_{uid}")
                sp = st.text_input("Telefon:", value=u.get("telefon", ""), key=f"msp_{uid}")
                se = st.text_input("E-mail:", value=u.get("email", ""), key=f"mse_{uid}")
                if st.button("💾 Módosítás mentése", key=f"mssv_{uid}", type="primary"):
                    sb.table("ugyfelek").update({"nev": sn, "cim": sc, "telefon": sp, "email": se}).eq("id", uid).execute()
                    st.session_state["m_suid"] = None; betolt_ugyfelek.clear(); st.rerun()
    with mt2:
        st.dataframe(pd.DataFrame(km.TERC_2026_NORMA_TETELEK), use_container_width=True)
    st.stop()

elif st.session_state.fo_ablak == "ertesitesek":
    st.markdown("<div class='kartya-doboz'><h3>🔔 Értesítések</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Vissza a főoldalra", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    for e in km.ertesitesek_lekerdezese(sb):
        st.info(f"**{e['cim']}** — {e['szoveg']}")
    st.stop()
elif st.session_state.fo_ablak == "uj_ajanlat":
    if st.button("❌ Bezárás (Vissza a főoldalra)", use_container_width=True): st.session_state.fo_ablak = "fooldal"; st.rerun()
    FAZ = ["1. Ügyfél", "2. Árajánlat", "3. Űrlap [X]", "4. Kamera", "5. Naptár", "6. Aláírás", "7. Összesítő"]
    r1 = st.columns(4)
    for i in range(4):
        if r1[i].button(f"🟡 {FAZ[i]}" if i == st.session_state.tervezet_fazis else FAZ[i], key=f"mf_{i}", use_container_width=True): st.session_state.tervezet_fazis = i; st.rerun()
    r2 = st.columns(3)
    for i in range(4, 7):
        if r2[i - 4].button(f"🟡 {FAZ[i]}" if i == st.session_state.tervezet_fazis else FAZ[i], key=f"mf_{i}", use_container_width=True): st.session_state.tervezet_fazis = i; st.rerun()

    if st.session_state.tervezet_fazis == 0:
        dok_op = ["1. Árajánlat", "2. Munka Megrendelőlap", "3. Vállalkozási Szerződés", "4. Pótmunka-megrendelő", "5. Nyomáspróba Jegyzőkönyv (MSZ EN 806-4)", "6. Műszaki Átadás-átvételi Jegyzőkönyv", "7. SOS Kármentési Megbízás és Munkalap"]
        st.session_state.kivalasztott_dok = [d for d in dok_op if st.checkbox(d, value=(d in st.session_state.kivalasztott_dok), key=f"mkd_{d}")]
        u = st.session_state.ugyfel
        u["nev"] = st.text_input("Ügyfél neve *:", value=u["nev"])
        u["irsz"] = st.text_input("Irányítószám:", value=u["irsz"], max_chars=4)
        if len(u["irsz"]) == 4 and not u["varos"]: u["varos"] = irsz_mod.varos_keres(u["irsz"])
        u["varos"] = st.text_input("Város:", value=u["varos"])
        u["utca"] = st.text_input("Utca, házszám:", value=u["utca"])
        u["tel"] = st.text_input("Telefon:", value=u["tel"])
        u["email"] = st.text_input("E-mail:", value=u["email"])
        b1, b2 = st.columns(2)
        if b1.button("💾 MENTÉS", type="primary", use_container_width=True) and u["nev"].strip(): st.session_state.mentett_fazisok.add(0); st.success("✅ Mentve!")
        if b2.button("➡️ TOVÁBB", disabled=(0 not in st.session_state.mentett_fazisok), use_container_width=True): st.session_state.tervezet_fazis = 1; st.rerun()

    elif st.session_state.tervezet_fazis == 1:
        tq = st.text_input("📐 TERC / Normagyűjtemény 2026 keresés:")
        if tq.strip() and st.button("🔍 Élő TERC 2026 keresés", key="m_tb"): st.session_state["m_tr"] = km.online_terc_2026_kereses(tq.strip())
        for idx, tr in enumerate(st.session_state.get("m_tr", [])[:4]):
            st.info(f"**{tr['cim']}** — 💰 {tr['ar']:,} HUF")
            if st.button(f"➕ Munkadíj ({tr['ar']:,} HUF)", key=f"m_ta_{idx}"):
                st.session_state.kosar.append({"Típus": "Munkadíj", "Megnevezés": tr["cim"][:60], "Mennyiség": 1, "Egységár": tr["ar"] or 10800, "Összesen": tr["ar"] or 10800}); st.rerun()
        aq = st.text_input("📦 Élő Online Anyagkereső:")
        if aq.strip() and st.button("🔍 Élő internetes keresés", key="m_ab"): st.session_state["m_ar"] = km.online_anyag_kereses(aq.strip())
        for idx, ar_it in enumerate(st.session_state.get("m_ar", [])[:4]):
            st.info(f"**{ar_it['cim']}** — 💰 {ar_it['ar']:,} HUF")
            if st.button(f"➕ Anyag ({ar_it['ar']:,} HUF)", key=f"m_aa_{idx}"):
                st.session_state.kosar.append({"Típus": "Anyag", "Megnevezés": ar_it["cim"][:60], "Mennyiség": 1, "Egységár": ar_it["ar"] or 5000, "Összesen": ar_it["ar"] or 5000}); st.rerun()
        for i, it in enumerate(st.session_state.kosar):
            c1, c2 = st.columns([4.5, 0.7])
            c1.write(f"**{i+1}.** {it['Megnevezés']} = **{it['Összesen']:,} HUF**")
            if c2.button("🗑️", key=f"mdk_{i}"): st.session_state.kosar.pop(i); st.rerun()
        b1, b2 = st.columns(2)
        if b1.button("💾 MENTÉS", type="primary", use_container_width=True): st.session_state.mentett_fazisok.add(1)
        if b2.button("➡️ TOVÁBB", disabled=(1 not in st.session_state.mentett_fazisok), use_container_width=True): st.session_state.tervezet_fazis = 2; st.rerun()

    elif st.session_state.tervezet_fazis == 2:
        da = st.session_state.dok_adatok
        da["nyomas_szemrevetelezes"] = st.checkbox("[ X ] Kötések szemrevételezése hibátlan", value=da["nyomas_szemrevetelezes"])
        da["nyomas_tomorsegi"] = st.checkbox("[ X ] Műszeres tömörségi próba teljesült", value=da["nyomas_tomorsegi"])
        da["sos_elzaras"] = st.checkbox("[ X ] SOS azonnali vízelzárás elvégezve", value=da["sos_elzaras"])
        da["sos_vegleges"] = st.checkbox("[ X ] SOS végleges javítás elvégezve", value=da["sos_vegleges"])
        da["megjegyzes"] = st.text_area("Megjegyzés:", value=da["megjegyzes"])
        b1, b2 = st.columns(2)
        if b1.button("💾 MENTÉS", type="primary", use_container_width=True): st.session_state.mentett_fazisok.add(2)
        if b2.button("➡️ TOVÁBB", disabled=(2 not in st.session_state.mentett_fazisok), use_container_width=True): st.session_state.tervezet_fazis = 3; st.rerun()

    elif st.session_state.tervezet_fazis == 3:
        if "kam_sz" not in st.session_state: st.session_state.kam_sz = 0
        kam = st.camera_input("📸 Fotó készítése:", key=f"mkam_{st.session_state.kam_sz}")
        if kam:
            st.session_state.fotok.append({"nev": f"Foto_{len(st.session_state.fotok)+1}", "bytes": kam.getvalue(), "idopont": datetime.now().strftime("%Y%m%d_%H%M%S")})
            st.session_state.kam_sz += 1; st.rerun()
        for idx, fk in enumerate(list(st.session_state.fotok)):
            c1, c2, c3 = st.columns([1, 3, 0.7])
            c1.image(fk["bytes"], width=65)
            fk["nev"] = c2.text_input("Név:", value=fk["nev"], key=f"mfn_{idx}")
            if c3.button("🗑️", key=f"mfd_{idx}"): st.session_state.fotok.pop(idx); st.rerun()
        b1, b2 = st.columns(2)
        if b1.button("💾 MENTÉS", type="primary", use_container_width=True): st.session_state.mentett_fazisok.add(3)
        if b2.button("➡️ TOVÁBB", disabled=(3 not in st.session_state.mentett_fazisok), use_container_width=True): st.session_state.tervezet_fazis = 4; st.rerun()

    elif st.session_state.tervezet_fazis == 4:
        nf = st.session_state.naptar_foglalas
        nf["kezdo_datum"] = st.date_input("Dátum:", value=nf["kezdo_datum"])
        nf["feladat"] = st.text_input("Feladat:", value=nf["feladat"])
        b1, b2 = st.columns(2)
        if b1.button("💾 MENTÉS", type="primary", use_container_width=True): st.session_state.mentett_fazisok.add(4)
        if b2.button("➡️ TOVÁBB", disabled=(4 not in st.session_state.mentett_fazisok), use_container_width=True): st.session_state.tervezet_fazis = 5; st.rerun()

    elif st.session_state.tervezet_fazis == 5:
        components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:6px;'><canvas id='mp' width='380' height='150' style='width:100%;height:150px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('mp').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='M_AL'){Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));break;}\" style='width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;'>✍️ Aláírás rögzítése</button></div><script>var c=document.getElementById('mp'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=210)
        mb = st.text_area("M_AL", height=1, label_visibility="collapsed")
        if mb and mb.startswith("data:image/png;base64,"):
            open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(mb.split(",")[1])); st.success("✅ Rögzítve!")
        b1, b2 = st.columns(2)
        if b1.button("💾 MENTÉS", type="primary", use_container_width=True): st.session_state.mentett_fazisok.add(5)
        if b2.button("➡️ TOVÁBB", disabled=(5 not in st.session_state.mentett_fazisok), use_container_width=True): st.session_state.tervezet_fazis = 6; st.rerun()

    elif st.session_state.tervezet_fazis == 6:
        import dokumentumok as dok
        importlib.reload(dok)
        u, da, nf = st.session_state.ugyfel, st.session_state.dok_adatok, st.session_state.naptar_foglalas
        tk = km.terc_kalkulacio(st.session_state.kosar)
        tcim = f"{u['irsz']} {u['varos']}, {u['utca']}".strip()
        tsz = "\n".join([f"- {x['Megnevezés']}: {x['Összesen']:,} Ft" for x in st.session_state.kosar]) + f"\n{da['megjegyzes']}"
        vk = os.path.abspath("vallalkozo_alairas.png") if os.path.exists("vallalkozo_alairas.png") else ""
        uk = os.path.abspath("ugyfel_alairas_akt.png") if os.path.exists("ugyfel_alairas_akt.png") else ""
        pdfs = []
        for idx, dt in enumerate(list(st.session_state.kivalasztott_dok)):
            cs = {"sorszam": datetime.now().strftime("%Y-%m%d"), "ugyfel_nev": u["nev"], "ugyfel_cim": tcim, "ugyfel_tel": u["tel"], "ugyfel_email": u["email"], "kezdes": str(nf["kezdo_datum"]), "befejezes": str(nf["kezdo_datum"]), "fizetes": "Készpénz", "leiras": tsz, "munka_ar": str(tk["munkadij"]), "anyag_ar": str(tk["anyag"]), "vegosszeg": str(tk["vegosszeg"]), "bal_alairas_kep": uk, "jobb_alairas_kep": vk, "sos_elzaras": da["sos_elzaras"], "sos_vegleges": da["sos_vegleges"]}
            pb = dok.general_sos_karmentesi_munkalap(cs) if dt.startswith("7.") else dok.general_megrendelolap(cs)
            fn = f"CL_AquaPipe_{biztonsagos_nev(dt)}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            pdfs.append((fn, pb.getvalue(), dt))
            st.write(f"📄 **{dt}** — {u['nev']}")

        if st.session_state.fotok:
            pdf_fb = dok.general_fotodokumentacio_pdf({"ugyfel_nev": u["nev"], "ugyfel_cim": tcim, "kezdes": str(nf["kezdo_datum"])}, st.session_state.fotok).getvalue()
            pdfs.append((f"CL_AquaPipe_Fotodokumentacio_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf", pdf_fb, "Fotódokumentáció"))
            if st.button(f"📁 Fotók mappa megnyitása ({len(st.session_state.fotok)} db kép)", use_container_width=True):
                st.session_state["m_go"] = not st.session_state.get("m_go", False)
                st.rerun()
            if st.session_state.get("m_go"):
                gi = st.session_state.get("m_gi", 0) % len(st.session_state.fotok)
                st.image(st.session_state.fotok[gi]["bytes"], caption=f"{gi+1}/{len(st.session_state.fotok)} — {st.session_state.fotok[gi]['nev']}", use_container_width=True)
                g1, g2 = st.columns(2)
                if g1.button("◀ Előző", use_container_width=True):
                    st.session_state["m_gi"] = (gi - 1) % len(st.session_state.fotok)
                    st.rerun()
                if g2.button("Következő ▶", use_container_width=True):
                    st.session_state["m_gi"] = (gi + 1) % len(st.session_state.fotok)
                    st.rerun()
        if st.button("💾 Mentés közös felhőbe & Mentett ajánlatokba", type="primary", use_container_width=True):
            ut_ssz = ""
            for fn, fb, dn in pdfs:
                ssz = km.uj_ajanlat_sorszam(sb)
                ut_ssz = ssz
                sb.storage.from_(km.BUCKET_NEV).upload(f"pdf/{ssz}_{fn}", fb, {"content-type": "application/pdf", "x-upsert": "true"})
                sb.table("ajanlatok").insert({
                    "sorszam": ssz,
                    "datum": datetime.now().strftime("%Y.%m.%d."),
                    "ugyfel": u["nev"] or "Ügyfél",
                    "cim": tcim,
                    "vegosszeg": str(tk["vegosszeg"]),
                    "statusz": f"📝 Kiküldve / Függőben ({dn})",
                    "tetelek": tsz[:500]
                }).execute()
            cache_urites()
            st.session_state["m_ut_ssz"] = ut_ssz
            st.success("✅ Mentve a közös felhőbe!")

        if st.button("✉️ Küldés E-mail Irányítóközpontban", use_container_width=True):
            csomag = [(fn, fb) for fn, fb, _ in pdfs] + [(f"{biztonsagos_nev(fk['nev'])}.jpg", fk["bytes"]) for fk in st.session_state.fotok]
            st.session_state["email_elokeszites"] = {
                "cimzett": u["email"],
                "targy": f"CL-AquaPipe Dokumentumok — {u['nev']}",
                "szoveg": f"Tisztelt {u['nev']}!\n\n{tsz}",
                "sorszam": st.session_state.get("m_ut_ssz", km.uj_ajanlat_sorszam(sb)),
                "pdfek": csomag
            }
            st.session_state.fo_ablak = "email_kozpont"
            st.rerun()
