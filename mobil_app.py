import streamlit as st
import pandas as pd
import os
import re
import base64
import calendar
import importlib
from datetime import datetime, date, timedelta
import streamlit.components.v1 as components
import iranyitoszamok as irsz_mod
import kozos_motor as km

st.set_page_config(
    page_title="CL-AquaPipe Központi Elérőegység",
    page_icon="🔧",
    layout="centered",
    initial_sidebar_state="collapsed"
)

sb = km.get_sb()

# --- ÉLÉNK LOGÓ HÁTTÉR + FEHÉR MEZŐK FEKETE BETŰKKEL + KERET ELTÁVOLÍTÁS ---
logo_b64 = ""
if os.path.exists("logo.png"):
    with open("logo.png", "rb") as lf:
        logo_b64 = base64.b64encode(lf.read()).decode()

st.markdown(f"""
<style>
    header, footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], .viewerBadge_container__1QSob {{
        display: none !important;
        visibility: hidden !important;
    }}
    .stApp {{
        background-color: #0B2545 !important;
        background-image: url("data:image/png;base64,{logo_b64}") !important;
        background-size: cover !important;
        background-position: center center !important;
        background-repeat: no-repeat !important;
        background-attachment: fixed !important;
    }}
    .block-container {{
        padding-top: 0.6rem !important;
        padding-bottom: 3rem !important;
        max-width: 760px !important;
    }}
    input, textarea, select, [data-baseweb="select"] > div, [data-baseweb="input"] > div {{
        background-color: #FFFFFF !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        border: 2px solid #D4AF37 !important;
        border-radius: 10px !important;
        font-size: 16px !important;
        font-weight: 600 !important;
    }}
    label, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4, .stCheckbox span {{
        color: #FFFFFF !important;
        text-shadow: 0 1px 4px rgba(0,0,0,0.9) !important;
    }}
    .kartya-doboz {{
        background: rgba(11, 37, 69, 0.88);
        border: 2px solid #D4AF37;
        border-radius: 14px;
        padding: 14px;
        margin-bottom: 12px;
    }}
    /* Négyzet alakú főoldali csempegombok */
    div.stButton > button {{
        border-radius: 14px !important;
        font-weight: 800 !important;
        border: 2px solid #D4AF37 !important;
    }}
    button[kind="primary"] {{
        background: linear-gradient(135deg, #D4AF37, #B8860B) !important;
        color: #0B2545 !important;
        min-height: 50px !important;
        font-size: 16px !important;
    }}
    button[kind="secondary"] {{
        background: rgba(11, 37, 69, 0.92) !important;
        color: #FFFFFF !important;
        min-height: 48px !important;
        font-size: 15px !important;
    }}
</style>
""", unsafe_allow_html=True)

def felho_fajlok_szinkron():
    for fnev in ["sajat_munkadijak.csv", "anyaglista.csv", "vallalkozo_alairas.png"]:
        try:
            adat = sb.storage.from_(km.BUCKET_NEV).download(f"rendszer/{fnev}")
            if adat:
                with open(fnev, "wb") as fp:
                    fp.write(adat)
        except Exception:
            pass

def uj_tervezet_init():
    st.session_state.tervezet_fazis = 0
    st.session_state.mentett_fazisok = set()
    st.session_state.munka_mentve_felhobe = False
    st.session_state.munka_tipus = "Tervezett munkák"
    st.session_state.kivalasztott_dok = ["1. Árajánlat", "2. Munka Megrendelőlap"]
    st.session_state.ugyfel = {
        "nev": "", "orszag": "Magyarország", "irsz": "", "varos": "", "utca": "", "hsz": "", "em": "", "ajto": "",
        "m_eltero": False, "m_orszag": "Magyarország", "m_irsz": "", "m_varos": "", "m_utca": "", "m_hsz": "", "m_em": "", "m_ajto": "",
        "tel": "", "adoszam": "", "email": ""
    }
    st.session_state.kosar = []
    st.session_state.dok_adatok = {
        "vizsgalt_rendszer": "Használati hideg- és melegvíz hálózat",
        "cso_anyag": "Ötrétegű (PEX-AL-PEX)",
        "proba_kozeg": "Ivóvíz",
        "meromuszer": "Hitelesített digitális manométer (0-16 bar)",
        "mert_ertekek": "Próbanyomás: 10,0 bar | Időtartam: 60 perc | Nyomásesés: 0,0 bar",
        "nyomas_szemrevetelezes": True,
        "nyomas_tomorsegi": True,
        "nyomas_minosites": "MEGFELELT",
        "atadas_eredmeny": "Hiánytalanul, rendeltetésszerű működéssel átvéve",
        "atadas_nyilatkozat": True,
        "atadas_garancia": True,
        "fizetes": "Készpénz",
        "szerzodes_garancia_ho": 24,
        "megrendelo_helyszin_elfogadva": True,
        "potmunka_indok": "Megrendelői kérésre történő műszaki bővítés",
        "megjegyzes": ""
    }
    st.session_state.fotok = []
    st.session_state.naptar_foglalas = {
        "kategoria": "Projektek",
        "kezdo_datum": date.today(),
        "kezdo_ora": "08:00-09:00",
        "veg_datum": date.today(),
        "veg_ora": "16:00-17:00",
        "feladat": ""
    }
    st.session_state.elonezet_pdf = None
    st.session_state.email_kuldo_nyitva = False
    st.session_state.bezaras_figyelmeztetes = False
    if os.path.exists("ugyfel_alairas_akt.png"):
        os.remove("ugyfel_alairas_akt.png")

if "fo_ablak" not in st.session_state:
    st.session_state.fo_ablak = "fooldal"
    uj_tervezet_init()
    felho_fajlok_szinkron()

# ==============================================================================
# KIINDULÁSI FŐOLDAL (NÉGYZET ALAKÚ KÁRTYAGOMBOK)
# ==============================================================================
if st.session_state.fo_ablak == "fooldal":
    st.markdown("""
    <div class="kartya-doboz" style="text-align:center;">
        <h3 style="color:#D4AF37;margin:0;">🔧 CL-AquaPipe Központi Elérőegység</h3>
        <p style="margin:4px 0 0 0;font-size:13px;">Épületgépészeti CRM • TERC Kalkulátor • Élő Felhő Szinkron</p>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔄 Felhő Szinkronizáció & Frissítés", type="primary", use_container_width=True):
        felho_fajlok_szinkron()
        st.session_state["fo_ok"] = f"✅ Központi felhő, PC árlisták és saját aláírás frissítve! ({datetime.now().strftime('%H:%M:%S')})"
        st.rerun()

    if "fo_ok" in st.session_state:
        st.success(st.session_state.pop("fo_ok"))

    ertesites_lista = km.ertesitesek_lekerdezese(sb)
    ert_db = len(ertesites_lista)

    st.markdown("""
    <style>
        div[data-testid="column"] button {
            height: 135px !important;
            white-space: pre-wrap !important;
            font-size: 16px !important;
            line-height: 1.35 !important;
        }
    </style>
    """, unsafe_allow_html=True)

    r1c1, r1c2 = st.columns(2)
    with r1c1:
        if st.button("🧮\n\nÚJ ÁRAJÁNLAT\nTERVEZÉSE", use_container_width=True):
            uj_tervezet_init()
            st.session_state.fo_ablak = "uj_ajanlat"
            st.rerun()
    with r1c2:
        if st.button("📅\n\nMUNKANAPTÁR\n(0–24 ÓRÁS)", use_container_width=True):
            st.session_state.fo_ablak = "munkanaptar"
            st.rerun()

    r2c1, r2c2 = st.columns(2)
    with r2c1:
        if st.button("📑\n\nMENTETT AJÁNLATOK\n& PDF-EK", use_container_width=True):
            st.session_state.fo_ablak = "mentett_ajanlatok"
            st.rerun()
    with r2c2:
        if st.button("🗄️\n\nTÖRZSADATBÁZIS\n(ÜGYFÉL / JÓTÁLLÁS)", use_container_width=True):
            st.session_state.fo_ablak = "torzsadatbazis"
            st.rerun()

    ert_jel = f" ({ert_db} új)" if ert_db > 0 else ""
    if st.button(f"🔔 ÉRTESÍTÉSEK & RIASZTÁSOK{ert_jel}", use_container_width=True):
        st.session_state.fo_ablak = "ertesitesek"
        st.rerun()
    st.stop()
# ==============================================================================
# 1. FUNKCIÓABLAK: SZABVÁNYOS 7 OSZLOPOS HAVI NAPTÁR + FELUGRÓ NAPI ABLAK
# ==============================================================================
elif st.session_state.fo_ablak == "munkanaptar":
    st.markdown("<div class='kartya-doboz'><h3>📅 Munkanaptár & Kapacitástervező</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Ablak bezárása (Vissza a főoldalra)", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()

    ma = date.today()
    c_ev, c_ho = st.columns(2)
    val_ev = c_ev.selectbox("Év:", [ma.year - 1, ma.year, ma.year + 1], index=1)
    ho_nevek = ["Január", "Február", "Március", "Április", "Május", "Június", "Július", "Augusztus", "Szeptember", "Október", "November", "December"]
    val_ho = c_ho.selectbox("Hónap:", list(range(1, 13)), index=ma.month - 1, format_func=lambda x: ho_nevek[x - 1])

    try:
        osszes_nap = sb.table("naptar").select("*").execute().data or []
    except Exception:
        osszes_nap = []

    st.caption("🟢 Üres nap   |   🟡 Foglalt (munkatervezet)   |   🔴 Nem tervezhető (zárolt)")

    # Szabványos 7 oszlopos (H-V) naptárrács HTML/JS-ben felugró modális ablakkal
    het_napok = ["H", "K", "Sze", "Cs", "P", "Szo", "V"]
    fejlec_html = "".join([f"<div class='cal-hdr'>{hn}</div>" for hn in het_napok])

    cal_matrix = calendar.monthcalendar(val_ev, val_ho)
    cellak_html = ""
    napi_json_adatok = {}

    for het in cal_matrix:
        for nap_szam in het:
            if nap_szam == 0:
                cellak_html += "<div class='cal-cell cal-empty'></div>"
            else:
                d_str = f"{val_ev}-{val_ho:02d}-{nap_szam:02d}"
                napi_sorok = [x for x in osszes_nap if str(x.get("datum")) == d_str]
                zarolt = any(bool(x.get("nap_zarolva")) for x in napi_sorok)
                if zarolt:
                    potty = "🔴"
                    reszlet = "<b>🔴 NEM TERVEZHETŐ (ZÁROLT NAP)</b>"
                elif napi_sorok:
                    potty = "🟡"
                    sorok_txt = "<br>".join([f"• <b>{r.get('idosav','')}</b>: {r.get('ugyfel','')} — {r.get('feladat','')} ({r.get('helyszin','')})" for r in napi_sorok])
                    reszlet = f"<b>🟡 Rögzített munkák ({len(napi_sorok)} db):</b><br>{sorok_txt}"
                else:
                    potty = "🟢"
                    reszlet = "<b>🟢 Szabad nap</b><br>Nincs még rögzített munka erre a napra."
                napi_json_adatok[d_str] = reszlet
                cellak_html += f"<div class='cal-cell' onclick=\"nyitPopup('{d_str}')\"><span class='cal-num'>{nap_szam}</span><span class='cal-dot'>{potty}</span></div>"

    import json
    adatok_js = json.dumps(napi_json_adatok, ensure_ascii=False)

    components.html(f"""
    <style>
        body {{ margin: 0; font-family: sans-serif; background: transparent; }}
        .cal-grid {{
            display: grid;
            grid-template-columns: repeat(7, 1fr);
            gap: 4px;
            background: rgba(11, 37, 69, 0.9);
            padding: 8px;
            border-radius: 12px;
            border: 2px solid #D4AF37;
        }}
        .cal-hdr {{
            text-align: center;
            color: #D4AF37;
            font-weight: bold;
            font-size: 13px;
            padding: 4px 0;
        }}
        .cal-cell {{
            background: #FFFFFF;
            border-radius: 8px;
            aspect-ratio: 1 / 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            border: 1.5px solid #CBD5E1;
            user-select: none;
        }}
        .cal-cell:active {{ transform: scale(0.95); border-color: #D4AF37; }}
        .cal-empty {{ background: transparent; border: none; cursor: default; }}
        .cal-num {{ font-size: 14px; font-weight: 800; color: #0B2545; line-height: 1.1; }}
        .cal-dot {{ font-size: 11px; margin-top: 2px; }}

        /* Felugró ablak (félrekattintásra eltűnik) */
        .modal-bg {{
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(0,0,0,0.55);
            z-index: 9999;
            align-items: center;
            justify-content: center;
            padding: 16px;
        }}
        .modal-box {{
            background: #FFFFFF;
            color: #0B2545;
            border: 3px solid #D4AF37;
            border-radius: 14px;
            padding: 16px;
            width: 100%;
            max-width: 360px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
            font-size: 14px;
            line-height: 1.45;
        }}
        .modal-title {{
            font-size: 16px;
            font-weight: 800;
            color: #0B2545;
            border-bottom: 1.5px solid #D4AF37;
            padding-bottom: 6px;
            margin-bottom: 8px;
            display: flex;
            justify-content: space-between;
        }}
    </style>

    <div class="cal-grid">
        {fejlec_html}
        {cellak_html}
    </div>

    <div id="napModal" class="modal-bg" onclick="bezarPopup(event)">
        <div class="modal-box" onclick="event.stopPropagation()">
            <div class="modal-title">
                <span id="modalDatum"></span>
                <span style="cursor:pointer;color:#B91C1C;" onclick="document.getElementById('napModal').style.display='none'">✖</span>
            </div>
            <div id="modalTartalom"></div>
        </div>
    </div>

    <script>
        var napiAdatok = {adatok_js};
        function nyitPopup(dStr) {{
            document.getElementById('modalDatum').innerText = '📅 ' + dStr;
            document.getElementById('modalTartalom').innerHTML = napiAdatok[dStr] || '';
            document.getElementById('napModal').style.display = 'flex';
        }}
        function bezarPopup(e) {{
            if (e.target.id === 'napModal') {{
                document.getElementById('napModal').style.display = 'none';
            }}
        }}
    </script>
    """, height=340)

    # Nap kiválasztása szerkesztéshez (0-24 órás beosztás + Nap zárolása + Mentés)
    st.subheader("📝 Nap szerkesztése / Időpont rögzítése (0–24 óra)")
    kn = st.date_input("Válassz napot a szerkesztéshez:", value=ma, key="cal_edit_date")
    kn_str = str(kn)
    napi_sorok = [x for x in osszes_nap if str(x.get("datum")) == kn_str]
    jelenleg_zarolt = any(bool(x.get("nap_zarolva")) for x in napi_sorok)

    zarol_kapcsolo = st.toggle("🔴 Nap zárolása (Nem tervezhető időpont)", value=jelenleg_zarolt)
    if zarol_kapcsolo != jelenleg_zarolt:
        if zarol_kapcsolo:
            sb.table("naptar").insert({
                "datum": kn_str, "idosav": "00:00-24:00", "ugyfel": "ZÁROLT NAP",
                "helyszin": "-", "feladat": "Nem tervezhető nap", "tipus": "Zárolás",
                "statusz": "🔴 ZÁROLT NAP", "nap_zarolva": True
            }).execute()
        else:
            sb.table("naptar").delete().eq("datum", kn_str).eq("nap_zarolva", True).execute()
        st.rerun()

    uj_ora = st.selectbox("Órasáv (0–24 óra):", [f"{h:02d}:00-{h+1:02d}:00" if h < 23 else "23:00-24:00" for h in range(24)])
    uj_ugyfel = st.text_input("Ügyfél neve / adatai:", key="cal_u_in")
    uj_teendo = st.text_input("Teendő / Helyszín:", key="cal_t_in")

    if st.button("💾 Mentés a felhőbe (PC Munkanaptárba is)", type="primary", use_container_width=True):
        if uj_ugyfel.strip() or uj_teendo.strip():
            sb.table("naptar").insert({
                "datum": kn_str, "idosav": uj_ora, "ugyfel": uj_ugyfel.strip() or "Ügyfél",
                "helyszin": uj_teendo.strip(), "feladat": uj_teendo.strip(),
                "tipus": "Tervezett munka", "statusz": "Ütemezve", "nap_zarolva": False
            }).execute()
        st.success("✅ Munkanaptár elmentve a közös felhőbe!")
        st.rerun()
    st.stop()

# ==============================================================================
# 2. FUNKCIÓABLAK: MENTETT AJÁNLATOK & PDF-EK (TÖRLÉS + MENTÉS FELHŐBE)
# ==============================================================================
elif st.session_state.fo_ablak == "mentett_ajanlatok":
    st.markdown("<div class='kartya-doboz'><h3>📑 Mentett Ajánlatok & PDF Dokumentumok (CRM)</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Ablak bezárása (Vissza a főoldalra)", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()

    try:
        ajanlatok = sb.table("ajanlatok").select("*").order("id", desc=True).execute().data or []
    except Exception:
        ajanlatok = []

    ossz_ertek = sum(km.szam_tisztit(a.get("vegosszeg", 0)) for a in ajanlatok)
    elfogadott_ertek = sum(km.szam_tisztit(a.get("vegosszeg", 0)) for a in ajanlatok if "elfogadva" in str(a.get("statusz", "")).lower() or "kifizetve" in str(a.get("statusz", "")).lower())

    m1, m2 = st.columns(2)
    m1.metric("Összes ajánlat értéke", f"{ossz_ertek:,} HUF".replace(",", " "))
    m2.metric("Elfogadott / Lezárt", f"{elfogadott_ertek:,} HUF".replace(",", " "))

    keres_u = st.text_input("🔍 Keresés ügyfélnév vagy sorszám alapján:")
    szurt = [a for a in ajanlatok if keres_u.lower() in f"{a.get('ugyfel','')} {a.get('sorszam','')}".lower()] if keres_u else ajanlatok

    ugyfel_csoportok = {}
    for a in szurt:
        unev = str(a.get("ugyfel", "Ismeretlen ügyfél")).strip()
        ugyfel_csoportok.setdefault(unev, []).append(a)

    for unev, lista in ugyfel_csoportok.items():
        with st.expander(f"👤 {unev} ({len(lista)} db dokumentum)", expanded=True):
            for a in lista:
                aid = a.get("id")
                ssz = a.get("sorszam") or f"CLA-{aid}"
                st.write(f"**Sorszám:** `{ssz}` | **Dátum:** {a.get('datum')} | **Összeg:** {km.szam_tisztit(a.get('vegosszeg')):,} HUF")
                st.caption(f"Típus / Státusz: {a.get('statusz')} | Tételek: {a.get('tetelek')}")
                ca1, ca2, ca3 = st.columns([2.8, 1, 0.7])
                uj_st = ca1.selectbox("Státusz:", ["📝 Kiküldve / Függőben", "✅ Elfogadva / Megrendelve", "💰 Kifizetve / Lezárva", "❌ Elutasítva"], key=f"st_sel_{aid}")
                if ca2.button("💾", key=f"st_save_{aid}", help="Státusz mentése"):
                    sb.table("ajanlatok").update({"statusz": uj_st}).eq("id", aid).execute()
                    st.rerun()
                if ca3.button("🗑️", key=f"aj_del_{aid}", help="Ajánlat törlése"):
                    sb.table("ajanlatok").delete().eq("id", aid).execute()
                    st.rerun()

    st.divider()
    st.subheader("📄 Felhőben tárolt kész PDF fájlok")
    try:
        pdf_fajlok = sb.storage.from_(km.BUCKET_NEV).list("pdf") or []
        for f in pdf_fajlok:
            fn = f.get("name", "")
            if fn and not fn.startswith("."):
                cp1, cp2, cp3 = st.columns([3, 1, 0.7])
                cp1.write(f"📄 **{fn}**")
                fb = sb.storage.from_(km.BUCKET_NEV).download(f"pdf/{fn}")
                cp2.download_button("📥", data=fb, file_name=fn, mime="application/pdf", key=f"crm_dl_{fn}")
                if cp3.button("🗑️", key=f"crm_del_{fn}"):
                    sb.storage.from_(km.BUCKET_NEV).remove([f"pdf/{fn}"])
                    st.rerun()
    except Exception:
        pass

    if st.button("💾 Összes módosítás mentése a közös felhőbe (PC szinkronra kész)", type="primary", use_container_width=True):
        st.success("✅ Minden módosítás és törlés rögzítve a közös felhőben! A PC-n a Szinkron gombbal azonnal frissül.")
    st.stop()

# ==============================================================================
# 3. FUNKCIÓABLAK: TÖRZSADATBÁZIS (ÜGYFÉLTÖRZS + JÓTÁLLÁSOK + TERC ÁRLISTÁK)
# ==============================================================================
elif st.session_state.fo_ablak == "torzsadatbazis":
    st.markdown("<div class='kartya-doboz'><h3>🗄️ Központi Törzsadatbázis</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Ablak bezárása (Vissza a főoldalra)", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()

    t1, t2, t3 = st.tabs(["👥 Ügyféltörzs", "🛡️ Jótállások", "📐 TERC & Árlisták"])
    with t1:
        with st.expander("➕ Új ügyfél felvitele a törzsbe"):
            nu_nev = st.text_input("Név / Cégnév:")
            nu_cim = st.text_input("Cím:")
            nu_tel = st.text_input("Telefonszám:")
            nu_email = st.text_input("E-mail:")
            nu_ado = st.text_input("Adószám:")
            if st.button("💾 Ügyfél mentése a közös felhőbe", type="primary", use_container_width=True):
                if nu_nev.strip():
                    sb.table("ugyfelek").insert({
                        "nev": nu_nev.strip(), "cim": nu_cim.strip(), "telefon": nu_tel.strip(),
                        "email": nu_email.strip(), "adoszam": nu_ado.strip(),
                        "ingatlan": "Családi ház", "letrehozva": datetime.now().strftime("%Y.%m.%d.")
                    }).execute()
                    st.success("✅ Ügyfél elmentve a felhőbe!")
                    st.rerun()
        try:
            u_lista = sb.table("ugyfelek").select("*").order("nev").execute().data or []
            for u in u_lista:
                cu1, cu2 = st.columns([4, 0.8])
                cu1.info(f"👤 **{u.get('nev')}** | {u.get('cim')} | 📞 {u.get('telefon')} | ✉️ {u.get('email')}")
                if cu2.button("🗑️", key=f"udel_{u.get('id')}"):
                    sb.table("ugyfelek").delete().eq("id", u.get("id")).execute()
                    st.rerun()
        except Exception:
            pass

    with t2:
        with st.expander("➕ Új berendezés / jótállás rögzítése"):
            ju_nev = st.text_input("Ügyfél neve:", key="j_un")
            jb_nev = st.text_input("Beépített berendezés / típus:", key="j_bn")
            jt_dat = st.date_input("Telepítés dátuma:", value=date.today(), key="j_td")
            jg_ho = st.number_input("Garancia (hónap):", min_value=6, max_value=120, value=24, step=6)
            if st.button("💾 Jótállás mentése a közös felhőbe", type="primary", use_container_width=True):
                lej = jt_dat + timedelta(days=int(jg_ho * 30.4))
                sb.table("jotallasok").insert({
                    "ugyfel_nev": ju_nev, "berendezes": jb_nev,
                    "telepites_datum": str(jt_dat), "garancia_honap": int(jg_ho), "lejarat_datum": str(lej)
                }).execute()
                st.success("✅ Jótállás rögzítve!")
                st.rerun()
        try:
            j_lista = sb.table("jotallasok").select("*").execute().data or []
            for j in j_lista:
                cj1, cj2 = st.columns([4, 0.8])
                cj1.info(f"🛡️ **{j.get('ugyfel_nev')}** — {j.get('berendezes')} | Lejárat: **{j.get('lejarat_datum')}** ({j.get('garancia_honap')} hó)")
                if cj2.button("🗑️", key=f"jdel_{j.get('id')}"):
                    sb.table("jotallasok").delete().eq("id", j.get("id")).execute()
                    st.rerun()
        except Exception:
            pass

    with t3:
        if os.path.exists("sajat_munkadijak.csv"):
            st.write("**Szinkronizált Munkadíj Törzs (PC):**")
            st.dataframe(pd.read_csv("sajat_munkadijak.csv", sep=";", encoding="utf-8-sig"), use_container_width=True)

    if st.button("💾 Törzsadatbázis módosításainak mentése a felhőbe", type="primary", use_container_width=True):
        st.success("✅ Törzsadatbázis szinkronizálva a közös felhővel!")
    st.stop()
# ==============================================================================
# 4. FUNKCIÓABLAK: ÉRTESÍTÉSEK & RIASZTÁSOK (MEGNYITHATÓ + TÖRÖLHETŐ)
# ==============================================================================
elif st.session_state.fo_ablak == "ertesitesek":
    st.markdown("<div class='kartya-doboz'><h3>🔔 Központi Értesítések & Riasztások</h3></div>", unsafe_allow_html=True)
    if st.button("❌ Ablak bezárása (Vissza a főoldalra)", use_container_width=True):
        st.session_state.fo_ablak = "fooldal"
        st.rerun()

    if "torolt_ertesitesek" not in st.session_state:
        st.session_state.torolt_ertesitesek = set()

    ert = km.ertesitesek_lekerdezese(sb)
    aktiv_ert = [e for idx, e in enumerate(ert) if f"{e['cim']}_{e['szoveg']}" not in st.session_state.torolt_ertesitesek]

    if not aktiv_ert:
        st.success("✅ Nincs függő értesítés vagy lejáró határidő.")

    for idx, e in enumerate(aktiv_ert):
        kulcs = f"{e['cim']}_{e['szoveg']}"
        st.info(f"**{e['cim']}** — {e['szoveg']}")
        ce1, ce2, ce3 = st.columns(3)
        if ce1.button("📅 Munkatervezet megnyitása", key=f"ert_m_{idx}", use_container_width=True):
            st.session_state.fo_ablak = "munkanaptar"
            st.rerun()
        if ce2.button("📑 Ajánlat státusza", key=f"ert_a_{idx}", use_container_width=True):
            st.session_state.fo_ablak = "mentett_ajanlatok"
            st.rerun()
        if ce3.button("✅ Kész / Törlés", key=f"ert_d_{idx}", use_container_width=True):
            st.session_state.torolt_ertesitesek.add(kulcs)
            st.rerun()
    st.stop()
# ==============================================================================
# 5. KÜLÖNÁLLÓ ABLAK: ÚJ ÁRAJÁNLAT TERVEZÉSE (7 EGYMÁSRA ÉPÜLŐ LAPFÜL)
# ==============================================================================
elif st.session_state.fo_ablak == "uj_ajanlat":
    c_hdr1, c_hdr2 = st.columns([3.5, 1])
    c_hdr1.markdown("<div class='kartya-doboz' style='padding:8px 12px;margin:0;'><b>🧮 Új Árajánlat & Dokumentum Tervező</b></div>", unsafe_allow_html=True)
    if c_hdr2.button("❌ Bezár", use_container_width=True):
        if not st.session_state.munka_mentve_felhobe:
            st.session_state.bezaras_figyelmeztetes = True
            st.rerun()
        else:
            st.session_state.fo_ablak = "fooldal"
            st.rerun()

    if st.session_state.bezaras_figyelmeztetes:
        st.error("⚠️ Bezárás előtt mentsd el a dokumentumokat a közös tárhelyre, különben az adatok elvesznek!")
        cb_w1, cb_w2 = st.columns(2)
        if cb_w1.button("💾 Vissza a mentéshez", type="primary", use_container_width=True):
            st.session_state.bezaras_figyelmeztetes = False
            st.session_state.tervezet_fazis = 6
            st.rerun()
        if cb_w2.button("🚪 Kilépés mentés nélkül", use_container_width=True):
            st.session_state.fo_ablak = "fooldal"
            st.rerun()
        st.stop()

    FAZISOK = ["1. Ügyfél", "2. Árajánlat", "3. Dok. adatok", "4. Kamera", "5. Naptár", "6. Aláírás", "7. Összesítő"]
    f_cols = st.columns(len(FAZISOK))
    for idx, fn in enumerate(FAZISOK):
        jel = f"🟡 {fn}" if idx == st.session_state.tervezet_fazis else (f"✅ {fn}" if idx in st.session_state.mentett_fazisok else fn)
        if f_cols[idx].button(jel, key=f"faz_{idx}", use_container_width=True):
            st.session_state.tervezet_fazis = idx
            st.rerun()

    # --- 1. ÜGYFÉLADATOK & DOKUMENTUMOK KIVÁLASZTÁSA ---
    if st.session_state.tervezet_fazis == 0:
        st.session_state.munka_tipus = st.selectbox("Munkavégzés jellege:", ["Tervezett munkák", "SOS kiszállás"])
        with st.expander("📑 Kiválasztott dokumentumok (pipáld ki, melyek készüljenek el):", expanded=True):
            dok_opciok = [
                "1. Árajánlat", "2. Munka Megrendelőlap", "3. Vállalkozási Szerződés",
                "4. Pótmunka-megrendelő", "5. Nyomáspróba Jegyzőkönyv (MSZ EN 806-4)", "6. Műszaki Átadás-átvételi Jegyzőkönyv"
            ]
            kiv = [d for d in dok_opciok if st.checkbox(d, value=(d in st.session_state.kivalasztott_dok), key=f"kd_{d}")]
            st.session_state.kivalasztott_dok = kiv

        try:
            felho_u = sb.table("ugyfelek").select("*").order("nev").execute().data or []
        except Exception:
            felho_u = []
        if felho_u:
            val_u = st.selectbox("Mentett ügyfél betöltése a felhőből:", ["+ Új ügyfél"] + [f"{r['nev']} ({r.get('cim','')})" for r in felho_u])
            if val_u != "+ Új ügyfél":
                su = next(r for r in felho_u if f"{r['nev']} ({r.get('cim','')})" == val_u)
                st.session_state.ugyfel["nev"] = su.get("nev", "")
                st.session_state.ugyfel["tel"] = su.get("telefon", "")
                st.session_state.ugyfel["email"] = su.get("email", "")
                st.session_state.ugyfel["adoszam"] = su.get("adoszam", "")
                resz = str(su.get("cim", "")).split(" ")
                if resz and resz[0].isdigit() and len(resz[0]) == 4:
                    st.session_state.ugyfel["irsz"] = resz[0]
                    st.session_state.ugyfel["varos"] = irsz_mod.varos_keres(resz[0])

        u = st.session_state.ugyfel
        u["nev"] = st.text_input("Ügyfél neve / Cégnév *:", value=u["nev"])
        ca1, ca2, ca3 = st.columns([1.2, 1, 1.5])
        u["orszag"] = ca1.text_input("Ország:", value=u["orszag"])
        uj_irsz = ca2.text_input("Irányítószám:", value=u["irsz"], max_chars=4)
        if uj_irsz != u["irsz"]:
            u["irsz"] = uj_irsz
            av = irsz_mod.varos_keres(uj_irsz)
            if av:
                u["varos"] = av
        u["varos"] = ca3.text_input("Város:", value=u["varos"])
        cb1, cb2, cb3, cb4 = st.columns([2, 1, 0.8, 0.8])
        u["utca"] = cb1.text_input("Utca:", value=u["utca"])
        u["hsz"] = cb2.text_input("Házszám:", value=u["hsz"])
        u["em"] = cb3.text_input("Emelet:", value=u["em"])
        u["ajto"] = cb4.text_input("Ajtó:", value=u["ajto"])

        u["m_eltero"] = st.checkbox("Munkavégzés helye eltér a címtől", value=u["m_eltero"])
        if u["m_eltero"]:
            cm1, cm2, cm3 = st.columns([1.2, 1, 1.5])
            u["m_orszag"] = cm1.text_input("Munkavégzés országa:", value=u["m_orszag"])
            uj_mi = cm2.text_input("Munkavégzés irsz.:", value=u["m_irsz"], max_chars=4)
            if uj_mi != u["m_irsz"]:
                u["m_irsz"] = uj_mi
                amv = irsz_mod.varos_keres(uj_mi)
                if amv:
                    u["m_varos"] = amv
            u["m_varos"] = cm3.text_input("Munkavégzés városa:", value=u["m_varos"])
            cm4, cm5, cm6, cm7 = st.columns([2, 1, 0.8, 0.8])
            u["m_utca"] = cm4.text_input("Munkavégzés utcája:", value=u["m_utca"])
            u["m_hsz"] = cm5.text_input("Munkavégzés hsz.:", value=u["m_hsz"])
            u["m_em"] = cm6.text_input("Munkavégzés em.:", value=u["m_em"])
            u["m_ajto"] = cm7.text_input("Munkavégzés ajtó:", value=u["m_ajto"])

        ck1, ck2, ck3 = st.columns(3)
        u["tel"] = ck1.text_input("Telefonszám:", value=u["tel"])
        u["adoszam"] = ck2.text_input("Cég esetén adószám:", value=u["adoszam"])
        u["email"] = ck3.text_input("E-mail cím:", value=u["email"])

        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            if u["nev"].strip():
                st.session_state.mentett_fazisok.add(0)
                st.success("✅ Ügyféladatok mentve!")
            else:
                st.error("Add meg az ügyfél nevét!")
        if b2.button("➡️ TOVÁBB", disabled=(0 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 1
            st.rerun()

    # --- 2. HELYSZÍNI ÁRAJÁNLAT (TERC CSOMAGOK + PC MUNKADÍJAK + EGYSZERŰ KISZÁLLÁS) ---
    elif st.session_state.tervezet_fazis == 1:
        with st.expander("📐 TERC ETALON Épületgépészeti Gyorscsomagok (1 kattintás)"):
            cs_nev = st.selectbox("Válassz komplett műszaki csomagot:", list(km.TERC_CSOMAGOK.keys()))
            if st.button("➕ Komplett TERC csomag hozzáadása", use_container_width=True):
                st.session_state.kosar.extend([dict(x) for x in km.TERC_CSOMAGOK[cs_nev]])
                st.rerun()

        if os.path.exists("sajat_munkadijak.csv"):
            df_m = pd.read_csv("sajat_munkadijak.csv", sep=";", encoding="utf-8-sig")
            kat = st.selectbox("Munkadíj kategória:", ["Összes"] + sorted(df_m["Kategoria"].dropna().unique().tolist()))
            sz_m = df_m if kat == "Összes" else df_m[df_m["Kategoria"] == kat]
            t_nev = st.selectbox("Szolgáltatás:", sz_m["Megnevezes"].tolist())
            if "kiszállás" in str(t_nev).lower():
                ck1, ck2 = st.columns(2)
                km_ar = ck1.number_input("Egységár HUF/km:", min_value=0, value=350, step=50)
                alk = ck2.number_input("Alkalom:", min_value=1, value=1)
                if st.button("➕ Munkadíj hozzáadása", type="primary", use_container_width=True):
                    st.session_state.kosar.append({"Típus": "Munkadíj", "Megnevezés": f"Kiszállás ({km_ar:,} HUF/km × {alk} alkalom)", "Mennyiség": alk, "Egységár": km_ar, "Összesen": km_ar * alk})
                    st.rerun()
            else:
                sor = sz_m[sz_m["Megnevezes"] == t_nev].iloc[0]
                tol, ig, egys = km.szam_tisztit(sor["Tol"]), km.szam_tisztit(sor["Ig"]), str(sor["Egyseg"])
                ar = st.slider(f"Egységár ({tol:,} – {ig:,} HUF / {egys}):", tol, ig, tol, step=500) if ig > tol else st.number_input(f"Egységár (HUF / {egys}):", min_value=0, value=tol, step=500)
                menny = st.number_input(f"Mennyiség ({egys}):", min_value=1, value=1)
                if st.button("➕ Munkadíj hozzáadása", type="primary", use_container_width=True):
                    st.session_state.kosar.append({"Típus": "Munkadíj", "Megnevezés": f"{t_nev} ({egys})", "Mennyiség": menny, "Egységár": ar, "Összesen": ar * menny})
                    st.rerun()

        with st.expander("📦 Anyag hozzáadása a készletből"):
            if os.path.exists("anyaglista.csv"):
                df_a = pd.read_csv("anyaglista.csv", sep=";", encoding="utf-8-sig")
                nc = next((c for c in df_a.columns if "nev" in c.lower() or "megnevez" in c.lower()), df_a.columns[0])
                ac = next((c for c in df_a.columns if "ar" in c.lower() or "ár" in c.lower()), df_a.columns[-1])
                ker = st.text_input("Anyag keresése:")
                sza = df_a[df_a[nc].astype(str).str.lower().str.contains(ker.lower(), na=False)] if ker else df_a.head(50)
                if not sza.empty:
                    aop = {f"{r[nc]} — {km.szam_tisztit(r[ac]):,} HUF": (str(r[nc]), km.szam_tisztit(r[ac])) for _, r in sza.head(80).iterrows()}
                    va = st.selectbox("Termék:", list(aop.keys()))
                    am = st.number_input("Anyag mennyiség:", min_value=1, value=1)
                    if st.button("➕ Anyag hozzáadása", use_container_width=True):
                        an, ea = aop[va]
                        st.session_state.kosar.append({"Típus": "Anyag", "Megnevezés": an, "Mennyiség": am, "Egységár": ea, "Összesen": ea * am})
                        st.rerun()

        if st.session_state.kosar:
            tk = km.terc_kalkulacio(st.session_state.kosar)
            km1, km2, km3 = st.columns(3)
            km1.metric("Végösszeg", f"{tk['vegosszeg']:,} Ft".replace(",", " "))
            km2.metric("TERC Normaidő", f"{tk['norma_ora']} óra")
            km3.metric("Rezsióradíj", f"{tk['rezsi_oradij']:,} Ft/ó".replace(",", " "))
            for i, it in enumerate(st.session_state.kosar):
                c1, c2 = st.columns([4.5, 0.8])
                c1.write(f"**{i+1}.** {it['Megnevezés']} | {it['Mennyiség']} db = **{it['Összesen']:,} HUF**")
                if c2.button("🗑️", key=f"dk_{i}"):
                    st.session_state.kosar.pop(i)
                    st.rerun()

        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(1)
            st.success("✅ Árajánlat tételei mentve!")
        if b2.button("➡️ TOVÁBB", disabled=(1 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 2
            st.rerun()

    # --- 3. DOKUMENTUM ADATOK (AZ ÖSSZES PIPÁLHATÓ DOKUMENTUM EGYEDI PANELJE) ---
    elif st.session_state.tervezet_fazis == 2:
        da = st.session_state.dok_adatok
        kiv_dok = st.session_state.kivalasztott_dok or ["1. Árajánlat"]
        val_d = st.selectbox("Melyik dokumentum egyedi adatait és jelölőpaneljét töltöd ki?", kiv_dok)

        if "Nyomáspróba" in val_d:
            st.markdown("<div class='kartya-doboz'><b>🔬 Nyomáspróba Jegyzőkönyv (MSZ EN 806-4) Egyedi Panel</b></div>", unsafe_allow_html=True)
            da["vizsgalt_rendszer"] = st.selectbox("Vizsgált rendszer:", ["Használati hideg- és melegvíz hálózat", "Fűtési előremenő és visszatérő vezeték", "Padlófűtési osztó-gyűjtő körök", "Gázvezeték hálózat"])
            da["cso_anyag"] = st.selectbox("Csővezeték anyaga:", ["Ötrétegű (PEX-AL-PEX)", "Réz csővezeték", "PP-R műanyag cső", "KPE nyomócső", "Acél csővezeték"])
            da["proba_kozeg"] = st.selectbox("Próbaközeg:", ["Ivóvíz", "Sűrített levegő / Nitrogén", "Fűtési víz"])
            da["meromuszer"] = st.text_input("Mérőműszer típusa (beírható):", value=da["meromuszer"])
            da["mert_ertekek"] = st.text_input("Mért értékek (próbanyomás, időtartam, nyomásesés):", value=da["mert_ertekek"])
            da["nyomas_szemrevetelezes"] = st.checkbox("☑️ Kötések szemrevételezése hibátlan (csepegésmentes)", value=da["nyomas_szemrevetelezes"])
            da["nyomas_tomorsegi"] = st.checkbox("☑️ Műszeres tömörségi próba az előírt időtartam alatt teljesült", value=da["nyomas_tomorsegi"])
            da["nyomas_minosites"] = st.selectbox("Végső minősítés:", ["MEGFELELT", "NEM FELELT MEG"])

        elif "Átadás" in val_d:
            st.markdown("<div class='kartya-doboz'><b>📋 Műszaki Átadás-átvételi Jegyzőkönyv Egyedi Panel</b></div>", unsafe_allow_html=True)
            da["atadas_eredmeny"] = st.selectbox("Átadás-átvétel eredménye:", ["Hiánytalanul, rendeltetésszerű működéssel átvéve", "Apróbb hiánypótlással átvéve", "Próbaüzem sikeresen lezárva"])
            da["atadas_nyilatkozat"] = st.checkbox("☑️ Megrendelő a rendszer kezelését és karbantartását megismerte", value=da["atadas_nyilatkozat"])
            da["atadas_garancia"] = st.checkbox("☑️ Jótállási és megfelelőségi nyilatkozat átadva", value=da["atadas_garancia"])

        elif "Szerződés" in val_d:
            st.markdown("<div class='kartya-doboz'><b>📜 Vállalkozási Szerződés Egyedi Panel</b></div>", unsafe_allow_html=True)
            da["fizetes"] = st.selectbox("Fizetési mód:", ["Készpénz", "Azonnali banki átutalás", "Átutalásos számla (8 nap)"])
            da["szerzodes_garancia_ho"] = st.number_input("Vállalt jótállás időtartama (hónap):", min_value=12, max_value=120, value=da["szerzodes_garancia_ho"], step=12)

        elif "Pótmunka" in val_d:
            st.markdown("<div class='kartya-doboz'><b>➕ Pótmunka-megrendelő Egyedi Panel</b></div>", unsafe_allow_html=True)
            da["potmunka_indok"] = st.text_input("Pótmunka műszaki indoklása:", value=da["potmunka_indok"])
            da["fizetes"] = st.selectbox("Pótmunka elszámolási módja:", ["Készpénz", "Azonnali banki átutalás", "Végszámlával egyidejűleg"])

        else:
            st.markdown("<div class='kartya-doboz'><b>📄 Árajánlat / Munkamegrendelő Egyedi Panel</b></div>", unsafe_allow_html=True)
            da["fizetes"] = st.selectbox("Fizetési mód:", ["Készpénz", "Azonnali banki átutalás", "Átutalásos számla (8 nap)"])
            da["megrendelo_helyszin_elfogadva"] = st.checkbox("☑️ Megrendelő a munkaterületet munkavégzésre alkalmas állapotban átadja", value=da["megrendelo_helyszin_elfogadva"])

        da["megjegyzes"] = st.text_area("Szabadon kitölthető megjegyzés:", value=da["megjegyzes"], height=100)

        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(2)
            st.success("✅ Dokumentum egyedi adatai mentve!")
        if b2.button("➡️ TOVÁBB", disabled=(2 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 3
            st.rerun()
    # --- 4. KORLÁTLAN KAMERA & FOTÓDOKUMENTÁCIÓ (Átnevezés + Külön Mentés + Törlés) ---
    elif st.session_state.tervezet_fazis == 3:
        import unicodedata
        def biztonsagos_nev(szoveg):
            norm = unicodedata.normalize("NFKD", str(szoveg or "foto")).encode("ASCII", "ignore").decode("ASCII")
            tiszta = re.sub(r"[^A-Za-z0-9_-]", "_", norm).strip("_")
            return tiszta or "CL_Foto"

        if "kam_szamlalo" not in st.session_state:
            st.session_state.kam_szamlalo = 0

        kam = st.camera_input("📸 Készíts helyszíni fotót (akár végtelen darabot egymás után):", key=f"kam_in_{st.session_state.kam_szamlalo}")
        if kam:
            st.session_state.fotok.append({
                "nev": f"Helyszini_foto_{len(st.session_state.fotok)+1}",
                "bytes": kam.getvalue(),
                "idopont": datetime.now().strftime("%Y%m%d_%H%M%S"),
                "mentve": False
            })
            st.session_state.kam_szamlalo += 1
            st.rerun()

        if st.session_state.fotok:
            st.write(f"**Rögzített fotók száma: {len(st.session_state.fotok)} db**")
            for idx, fk in enumerate(list(st.session_state.fotok)):
                cf1, cf2, cf3, cf4 = st.columns([0.9, 2.6, 0.8, 0.7])
                cf1.image(fk["bytes"], width=65)
                fk["nev"] = cf2.text_input("Fotó neve:", value=fk["nev"], key=f"fn_{idx}_{fk['idopont']}")
                ment_jel = "✅" if fk.get("mentve") else "☁️"
                if cf3.button(ment_jel, key=f"fment_{idx}_{fk['idopont']}", help="Fotó külön mentése a felhőbe"):
                    u_alap = biztonsagos_nev(st.session_state.ugyfel.get("nev") or "Ugyfel")
                    f_alap = biztonsagos_nev(fk["nev"])
                    fn_k = f"{u_alap}_{f_alap}_{fk['idopont']}.jpg"
                    sb.storage.from_(km.BUCKET_NEV).upload(f"fotok/{fn_k}", fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
                    st.session_state.fotok[idx]["mentve"] = True
                    st.success(f"✅ Elmentve: {fn_k}")
                    st.rerun()
                if cf4.button("🗑️", key=f"fd_{idx}_{fk['idopont']}", help="Fotó törlése"):
                    st.session_state.fotok.pop(idx)
                    st.rerun()

        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            u_alap = biztonsagos_nev(st.session_state.ugyfel.get("nev") or "Ugyfel")
            for idx, fk in enumerate(st.session_state.fotok):
                if not fk.get("mentve"):
                    f_alap = biztonsagos_nev(fk["nev"])
                    fn_k = f"{u_alap}_{f_alap}_{fk['idopont']}.jpg"
                    sb.storage.from_(km.BUCKET_NEV).upload(f"fotok/{fn_k}", fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
                    st.session_state.fotok[idx]["mentve"] = True
            st.session_state.mentett_fazisok.add(3)
            st.success("✅ Összes fotó elmentve és rögzítve!")
        if b2.button("➡️ TOVÁBB", disabled=(3 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 4
            st.rerun()
    # --- 5. IDŐPONTFOGLALÁS (KAPCSOLÓDIK A MUNKANAPTÁRHOZ) ---
    elif st.session_state.tervezet_fazis == 4:
        nf = st.session_state.naptar_foglalas
        nf["kategoria"] = st.selectbox("Munkakategória:", ["Projektek", "SOS szolgáltatás", "Felmérés"])
        nf["feladat"] = st.text_input("Feladat megnevezése:", value=nf["feladat"])
        nf["kezdo_datum"] = st.date_input("Kezdő dátum:", value=nf["kezdo_datum"])
        nf["kezdo_ora"] = st.selectbox("Kezdő idősáv (0–24):", [f"{h:02d}:00-{h+1:02d}:00" if h < 23 else "23:00-24:00" for h in range(24)], index=8)
        nf["veg_datum"] = st.date_input("Befejezés dátuma:", value=nf["veg_datum"])
        nf["veg_ora"] = st.selectbox("Befejező idősáv (0–24):", [f"{h:02d}:00-{h+1:02d}:00" if h < 23 else "23:00-24:00" for h in range(24)], index=16)

        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            st.session_state.mentett_fazisok.add(4)
            st.success("✅ Időpontadatok mentve!")
        if b2.button("➡️ TOVÁBB", disabled=(4 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 5
            st.rerun()
    # --- 6. ALÁÍRÁS ---
    elif st.session_state.tervezet_fazis == 5:
        components.html("""
        <div style="border:2px solid #D4AF37; border-radius:12px; background:#FFFFFF; padding:8px;">
            <canvas id="mpad" width="420" height="180" style="width:100%; height:180px; touch-action:none; border-bottom:1.5px dashed #94A3B8;"></canvas>
            <div style="display:flex; gap:10px; margin-top:8px;">
                <button type="button" onclick="mtorol()" style="flex:1; padding:12px; border-radius:8px; border:1px solid #CBD5E1; font-size:15px;">🗑️ Törlés</button>
                <button type="button" onclick="mment()" style="flex:2; padding:12px; border-radius:8px; border:none; background:#0B2545; color:#D4AF37; font-weight:bold; font-size:15px;">✍️ Aláírás rögzítése</button>
            </div>
        </div>
        <script>
            var c = document.getElementById('mpad'), ctx = c.getContext('2d'), r = false;
            ctx.strokeStyle = '#0B2545'; ctx.lineWidth = 3; ctx.lineCap = 'round';
            function p(e) { var b = c.getBoundingClientRect(); var t = e.touches ? e.touches[0] : e; return {x:(t.clientX-b.left)*(c.width/b.width), y:(t.clientY-b.top)*(c.height/b.height)}; }
            c.ontouchstart = c.onmousedown = function(e) { e.preventDefault(); r = true; var pt = p(e); ctx.beginPath(); ctx.moveTo(pt.x, pt.y); };
            c.ontouchmove = c.onmousemove = function(e) { if(!r) return; e.preventDefault(); var pt = p(e); ctx.lineTo(pt.x, pt.y); ctx.stroke(); };
            c.ontouchend = c.onmouseup = function() { r = false; };
            function mtorol() { ctx.clearRect(0, 0, c.width, c.height); }
            function mment() {
                var d = c.toDataURL('image/png');
                var tas = window.parent.document.querySelectorAll('textarea');
                for (var i=0; i<tas.length; i++) {
                    if (tas[i].getAttribute('aria-label') === 'MOBIL_ALAIRAS') {
                        var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
                        setter.call(tas[i], d);
                        tas[i].dispatchEvent(new Event('input', { bubbles: true }));
                        tas[i].dispatchEvent(new Event('change', { bubbles: true }));
                        tas[i].focus(); tas[i].blur();
                        break;
                    }
                }
            }
        </script>
        """, height=260)
        m_b64 = st.text_area("MOBIL_ALAIRAS", height=1, label_visibility="collapsed")
        if m_b64 and m_b64.startswith("data:image/png;base64,"):
            with open("ugyfel_alairas_akt.png", "wb") as fu:
                fu.write(base64.b64decode(m_b64.split(",")[1]))
            st.success("✅ Ügyfél aláírása rögzítve!")
        if os.path.exists("ugyfel_alairas_akt.png"):
            st.image("ugyfel_alairas_akt.png", width=220)

        b1, b2 = st.columns(2)
        if b1.button("💾 MÓDOSÍTÁSOK MENTÉSE", type="primary", use_container_width=True):
            felho_fajlok_szinkron()
            st.session_state.mentett_fazisok.add(5)
            st.success("✅ Ügyfél és saját vállalkozói aláírás mentve!")
        if b2.button("➡️ TOVÁBB", disabled=(5 not in st.session_state.mentett_fazisok), use_container_width=True):
            st.session_state.tervezet_fazis = 6
            st.rerun()

    # --- 7. ÖSSZESÍTŐ & VÉGSŐ DOKUMENTUMOK ---
    elif st.session_state.tervezet_fazis == 6:
        import dokumentumok as dok
        importlib.reload(dok)
        u = st.session_state.ugyfel
        da = st.session_state.dok_adatok
        nf = st.session_state.naptar_foglalas
        tk = km.terc_kalkulacio(st.session_state.kosar)
        teljes_cim = f"{u['irsz']} {u['varos']}, {u['utca']} {u['hsz']} {u['em']} {u['ajto']}".strip()
        tetel_sz = "\n".join([f"- {x['Megnevezés']} ({x['Mennyiség']} db): {x['Összesen']:,} Ft" for x in st.session_state.kosar])
        if da["megjegyzes"]:
            tetel_sz += f"\nMegjegyzés: {da['megjegyzes']}"

        v_kep = os.path.abspath("vallalkozo_alairas.png") if os.path.exists("vallalkozo_alairas.png") else ""
        u_kep = os.path.abspath("ugyfel_alairas_akt.png") if os.path.exists("ugyfel_alairas_akt.png") else ""

        if st.session_state.elonezet_pdf:
            fn_p, b_p = st.session_state.elonezet_pdf
            st.markdown(f"<div class='kartya-doboz'><b>👁️ Oldalnézet: {fn_p}</b></div>", unsafe_allow_html=True)
            if st.button("❌ Oldalnézet bezárása", type="primary", use_container_width=True):
                st.session_state.elonezet_pdf = None
                st.rerun()
            import fitz
            doc_v = fitz.open(stream=b_p, filetype="pdf")
            for pi in range(len(doc_v)):
                st.image(doc_v.load_page(pi).get_pixmap(dpi=220).tobytes("png"), use_container_width=True)
            doc_v.close()
            st.stop()
        kijelolt_pdfek = []
        for idx, dt in enumerate(list(st.session_state.kivalasztott_dok)):
            bal_k, jobb_k = (u_kep, v_kep) if (dt.startswith("1.") or dt.startswith("2.") or dt.startswith("3.")) else (v_kep, u_kep)
            csomag = {
                "sorszam": datetime.now().strftime("%Y-%m%d"),
                "ugyfel_nev": u["nev"], "ugyfel_cim": teljes_cim, "ugyfel_tel": u["tel"], "ugyfel_email": u["email"],
                "kezdes": nf["kezdo_datum"].strftime("%Y. %m. %d."), "befejezes": nf["veg_datum"].strftime("%Y. %m. %d."),
                "fizetes": da["fizetes"], "leiras": tetel_sz,
                "munka_ar": f"{tk['munkadij']:,}".replace(",", " "), "anyag_ar": f"{tk['anyag']:,}".replace(",", " "), "vegosszeg": f"{tk['vegosszeg']:,}".replace(",", " "),
                "bal_alairas_kep": bal_k, "jobb_alairas_kep": jobb_k,
                "nyomas_minosites": da["nyomas_minosites"], "szemrevetelezes": da["nyomas_szemrevetelezes"], "atadas_eredmeny": da["atadas_eredmeny"]
            }
            if dt.startswith("5."):
                pdf_b, rn = dok.general_nyomasproba(csomag), "Nyomasproba_JKV"
            elif dt.startswith("6."):
                pdf_b, rn = dok.general_atadas_atveteli(csomag), "Atadas_Atveteli_JKV"
            elif dt.startswith("3."):
                pdf_b, rn = dok.general_vallalkozasi_szerzodes(csomag), "Vallalkozasi_Szerzodes"
            elif dt.startswith("4."):
                pdf_b, rn = dok.general_potmunka(csomag), "Potmunka_Megrendelo"
            else:
                pdf_b, rn = dok.general_megrendelolap(csomag), dt.split(". ")[1].replace(" ", "_")

            fnev = f"CL_AquaPipe_{rn}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            kijelolt_pdfek.append((fnev, pdf_b.getvalue(), dt))

            cs1, cs2, cs3 = st.columns([0.9, 3.3, 0.7])
            if cs1.button("📄 PDF", key=f"pv_{idx}"):
                st.session_state.elonezet_pdf = (fnev, pdf_b.getvalue())
                st.rerun()
            cs2.write(f"**{dt}** — *{u['nev'] or 'Ügyfél'}*")
            if cs3.button("🗑️", key=f"rmd_{idx}"):
                st.session_state.kivalasztott_dok.remove(dt)
                st.rerun()

        st.divider()
        m_pipa = "✅ " if st.session_state.munka_mentve_felhobe else ""
        if st.button(f"{m_pipa}☁️ Mentés közös tárhelyre (PC & Mobil)", type="primary", use_container_width=True):
            if u["nev"].strip():
                try:
                    sb.table("ugyfelek").insert({
                        "nev": u["nev"].strip(), "cim": teljes_cim, "telefon": u["tel"].strip(),
                        "email": u["email"].strip(), "adoszam": u["adoszam"].strip(),
                        "ingatlan": st.session_state.munka_tipus, "letrehozva": datetime.now().strftime("%Y.%m.%d.")
                    }).execute()
                except Exception:
                    pass
            for fn, fb, dt_nev in kijelolt_pdfek:
                ssz = km.uj_ajanlat_sorszam(sb)
                sb.storage.from_(km.BUCKET_NEV).upload(f"pdf/{ssz}_{fn}", fb, {"content-type": "application/pdf", "x-upsert": "true"})
                sb.table("ajanlatok").insert({
                    "sorszam": ssz, "datum": datetime.now().strftime("%Y.%m.%d."), "ugyfel": u["nev"].strip() or "Ügyfél",
                    "cim": teljes_cim, "munkadij": tk["munkadij"], "anyagkoltseg": tk["anyag"],
                    "vegosszeg": str(tk["vegosszeg"]), "normaidő_ora": tk["norma_ora"],
                    "statusz": f"📝 Kiküldve / Függőben ({dt_nev})", "tetelek": tetel_sz[:500]
                }).execute()
            for fk in st.session_state.fotok:
                if not fk.get("mentve"):
                    fn_k = f"Ugyfel_{fk['idopont']}.jpg"
                    sb.storage.from_(km.BUCKET_NEV).upload(f"fotok/{fn_k}", fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
            sb.table("naptar").insert({
                "datum": str(nf["kezdo_datum"]), "idosav": f"{nf['kezdo_ora']} -> {nf['veg_datum']} {nf['veg_ora']}",
                "ugyfel": u["nev"].strip() or "Ügyfél", "helyszin": teljes_cim,
                "feladat": nf["feladat"] or st.session_state.munka_tipus, "tipus": nf["kategoria"], "statusz": "Ütemezve", "nap_zarolva": False
            }).execute()
            st.session_state.munka_mentve_felhobe = True
            st.success("✅ Minden dokumentum külön sorszámmal elmentve a közös tárhelyre!")
            st.rerun()

        if st.button("📧 Küldés e-mail-ben", use_container_width=True):
            st.session_state.email_kuldo_nyitva = not st.session_state.email_kuldo_nyitva
            st.rerun()

        if st.session_state.email_kuldo_nyitva:
            with st.container():
                st.markdown("<div class='kartya-doboz'><b>✉️ Belső Üzenetküldő & Dokumentumküldés</b></div>", unsafe_allow_html=True)
                em_felado = st.selectbox("Feladó e-mail cím:", ["claquapipe.info@gmail.com"])
                em_cimzett = st.text_input("Címzett e-mail cím:", value=u["email"])
                em_targy = st.text_input("Tárgy:", value=f"CL-AquaPipe Árajánlat & Dokumentumok — {u['nev']}")
                em_szoveg = st.text_area("Üzenet tartalma (kész árajánlat összesítő):", value=f"Tisztelt {u['nev']}!\n\nMellékelten küldjük az elkészült dokumentumokat.\n\nÖsszesítés:\n{tetel_sz}\n\nMindösszesen: {tk['vegosszeg']:,} HUF\n\nÜdvözlettel:\nCL-AquaPipe Rendszer", height=160)
                if st.button("📤 Levél azonnali elküldése", type="primary", use_container_width=True):
                    try:
                        km.email_kuldes_tobb_pdf(em_felado, os.environ.get("SMTP_JELSZO", ""), em_cimzett.strip(), em_targy, em_szoveg, [(fn, fb) for fn, fb, _ in kijelolt_pdfek])
                        st.success("✅ E-mail és csatolt PDF-ek sikeresen elküldve!")
                    except Exception as e:
                        st.error(f"SMTP hiba (add meg az SMTP_JELSZO titkos kulcsot a Streamlit Secrets-ben): {e}")

        if st.button("🚪 Munka befejezése", use_container_width=True):
            if not st.session_state.munka_mentve_felhobe:
                st.session_state.bezaras_figyelmeztetes = True
                st.rerun()
            else:
                st.session_state.fo_ablak = "fooldal"
                st.rerun()
