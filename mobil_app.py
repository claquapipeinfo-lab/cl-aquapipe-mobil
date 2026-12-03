import streamlit as st
import pandas as pd
import os
import re
import base64
import calendar
import importlib
from datetime import datetime, date
import streamlit.components.v1 as components
from supabase import create_client
import iranyitoszamok as irsz_mod

st.set_page_config(
    page_title="CL-AquaPipe Mobil",
    page_icon="🔧",
    layout="centered",
    initial_sidebar_state="collapsed"
)

SUPABASE_URL = "https://" + "wveiouzslaqeihyhkcaw.supabase.co"
SUPABASE_KEY = "sb_publishable_yjYJuPNcPYrH2_bYJpheOg_71U67WKZ"
BUCKET_NEV = "cl-aquapipe-fajlok"

def get_sb():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

sb = get_sb()

# --- ÉLÉNK LOGÓ HÁTTÉR + FEHÉR MEZŐK FEKETE BETŰKKEL + STREAMLIT KERET ELREJTÉSE ---
logo_b64 = ""
if os.path.exists("logo.png"):
    with open("logo.png", "rb") as lf:
        logo_b64 = base64.b64encode(lf.read()).decode()

st.markdown(f"""
<style>
    header, footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {{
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
    /* Fehér kitöltő mezők, fekete betűkkel */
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
        text-shadow: 0 1px 4px rgba(0,0,0,0.85) !important;
    }}
    .kartya-doboz {{
        background: rgba(11, 37, 69, 0.84);
        border: 2px solid #D4AF37;
        border-radius: 14px;
        padding: 14px;
        margin-bottom: 12px;
    }}
    button[kind="primary"] {{
        background: linear-gradient(135deg, #D4AF37, #B8860B) !important;
        color: #0B2545 !important;
        font-weight: 800 !important;
        border: none !important;
        min-height: 48px !important;
        border-radius: 10px !important;
        font-size: 16px !important;
    }}
    button[kind="secondary"] {{
        background: rgba(255, 255, 255, 0.95) !important;
        color: #0B2545 !important;
        font-weight: 700 !important;
        border: 2px solid #D4AF37 !important;
        min-height: 46px !important;
        border-radius: 10px !important;
        font-size: 15px !important;
    }}
</style>
""", unsafe_allow_html=True)

def szam_tisztit(ertek):
    s = re.sub(r"[^\d]", "", str(ertek or "0"))
    return int(s) if s else 0

def sajat_alairas_szinkron():
    try:
        adat = sb.storage.from_(BUCKET_NEV).download("rendszer/vallalkozo_alairas.png")
        if adat:
            with open("vallalkozo_alairas.png", "wb") as fp:
                fp.write(adat)
    except Exception:
        pass

def csv_felho_frissites():
    for fnev in ["sajat_munkadijak.csv", "anyaglista.csv"]:
        try:
            adat = sb.storage.from_(BUCKET_NEV).download(f"rendszer/{fnev}")
            if adat:
                with open(fnev, "wb") as fp:
                    fp.write(adat)
        except Exception:
            pass
    sajat_alairas_szinkron()

# --- ÁLLAPOT INICIALIZÁLÁSA ---
def uj_munka_reset():
    st.session_state.aktiv_fazis = 0
    st.session_state.nezet_mod = "munkafolyamat"
    st.session_state.mentett_fazisok = set()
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
        "fizetes": "Készpénz",
        "atadas_eredmeny": "Hiánytalanul, rendeltetésszerű működéssel átvéve",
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
    st.session_state.gomb_pipak = set()
    if os.path.exists("ugyfel_alairas_akt.png"):
        os.remove("ugyfel_alairas_akt.png")

if "aktiv_fazis" not in st.session_state:
    uj_munka_reset()
    sajat_alairas_szinkron()

# --- ÁLLANDÓ FELSŐ VEZÉRLŐSÁV (SZINKRON + NAPTÁR IKON + MENTETT DOKUMENTUMOK) ---
c_top1, c_top2, c_top3 = st.columns([1.4, 1, 1.3])
with c_top1:
    if st.button("🔄 Szinkron", use_container_width=True):
        csv_felho_frissites()
        st.session_state["top_ok"] = f"✅ Felhő, árlisták és saját aláírás frissítve! ({datetime.now().strftime('%H:%M:%S')})"
        st.rerun()
with c_top2:
    if st.button("📅 Naptár", use_container_width=True):
        st.session_state.nezet_mod = "naptar_nezet" if st.session_state.nezet_mod != "naptar_nezet" else "munkafolyamat"
        st.rerun()
with c_top3:
    if st.button("🗂️ Mentett Munkák", use_container_width=True):
        st.session_state.nezet_mod = "archivum_nezet" if st.session_state.nezet_mod != "archivum_nezet" else "munkafolyamat"
        st.rerun()

if "top_ok" in st.session_state:
    st.success(st.session_state.pop("top_ok"))
# --- KÜLÖN ÁLLANDÓ NÉZET 1: TELJES MUNKANAPTÁR ---
if st.session_state.nezet_mod == "naptar_nezet":
    st.markdown("<div class='kartya-doboz'><h3>📅 Munkanaptár & Rögzített Projektek</h3></div>", unsafe_allow_html=True)
    if st.button("⬅️ Vissza az aktív munkafolyamathoz", type="primary", use_container_width=True):
        st.session_state.nezet_mod = "munkafolyamat"
        st.rerun()
    val_nap = st.date_input("Válassz napot a megtekintéshez:", value=date.today())
    try:
        nap_adatok = sb.table("naptar").select("*").eq("datum", str(val_nap)).execute().data or []
        if nap_adatok:
            for r in nap_adatok:
                st.info(f"🕒 **{r.get('idosav')}** | **{r.get('ugyfel')}** — {r.get('helyszin')} | Feladat: *{r.get('feladat')}* ({r.get('tipus')})")
                # Adott ügyfél dokumentumainak megnyitása
                ugy_doks = sb.table("ajanlatok").select("*").eq("ugyfel", r.get("ugyfel")).execute().data or []
                for ud in ugy_doks:
                    st.write(f"📄 Rögzített dokumentum: **{ud.get('statusz')}** — {ud.get('vegosszeg')} ({ud.get('datum')})")
        else:
            st.success(f"✅ {val_nap} napon nincs rögzített munka (szabad nap).")
    except Exception as e:
        st.error(f"Naptár lekérdezési hiba: {e}")
    st.stop()

# --- KÜLÖN ÁLLANDÓ NÉZET 2: MENTETT DOKUMENTUMOK, ÜGYFELEK ÉS FOTÓK ---
if st.session_state.nezet_mod == "archivum_nezet":
    st.markdown("<div class='kartya-doboz'><h3>🗂️ Összes Mentett Dokumentum, Ügyfél & Fotó</h3></div>", unsafe_allow_html=True)
    if st.button("⬅️ Vissza az aktív munkafolyamathoz", type="primary", use_container_width=True):
        st.session_state.nezet_mod = "munkafolyamat"
        st.rerun()
    tab_a1, tab_a2, tab_a3 = st.tabs(["📑 PDF Dokumentumok", "👤 Ügyfelek", "📸 Helyszíni Fotók"])
    with tab_a1:
        try:
            pdf_lista = sb.storage.from_(BUCKET_NEV).list("pdf") or []
            for f in pdf_lista:
                fn = f.get("name", "")
                if fn and not fn.startswith("."):
                    c1, c2 = st.columns([3, 1])
                    c1.write(f"📄 **{fn}**")
                    if c2.button("📥 Letöltés", key=f"arch_p_{fn}"):
                        b = sb.storage.from_(BUCKET_NEV).download(f"pdf/{fn}")
                        st.download_button("💾 Mentés most", data=b, file_name=fn, mime="application/pdf", key=f"dl_p_{fn}")
        except Exception as e:
            st.error(f"PDF lista hiba: {e}")
    with tab_a2:
        try:
            u_osszes = sb.table("ugyfelek").select("*").order("nev").execute().data or []
            for u in u_osszes:
                st.info(f"👤 **{u.get('nev')}** | {u.get('cim')} | 📞 {u.get('telefon')} | ✉️ {u.get('email')}")
        except Exception:
            pass
    with tab_a3:
        try:
            foto_lista = sb.storage.from_(BUCKET_NEV).list("fotok") or []
            for f in foto_lista:
                fn = f.get("name", "")
                if fn and not fn.startswith("."):
                    st.write(f"📷 **{fn}**")
                    fb = sb.storage.from_(BUCKET_NEV).download(f"fotok/{fn}")
                    st.image(fb, use_container_width=True)
        except Exception:
            pass
    st.stop()

# --- FELSŐ FÁZIS-LAPFÜLEK (MINDIG LÁTHATÓ, AKTÍV FÁZIS KIJELÖLVE) ---
FAZISOK = [
    "1. Ügyfél",
    "2. Árajánlat",
    "3. Dok. adatok",
    "4. Kamera",
    "5. Naptár",
    "6. Aláírás",
    "7. Összesítő"
]

f_cols = st.columns(len(FAZISOK))
for idx, f_nev in enumerate(FAZISOK):
    jeloles = f"🟡 {f_nev}" if idx == st.session_state.aktiv_fazis else (f"✅ {f_nev}" if idx in st.session_state.mentett_fazisok else f_nev)
    if f_cols[idx].button(jeloles, key=f"tab_btn_{idx}", use_container_width=True):
        st.session_state.aktiv_fazis = idx
        st.rerun()

# --- 1. LAPFÜL: KEZDŐLAP & ÜGYFÉL ADATAI ---
if st.session_state.aktiv_fazis == 0:
    st.markdown("<div class='kartya-doboz'><h4>1. Munkatípus, Dokumentumok & Ügyfél adatai</h4></div>", unsafe_allow_html=True)
    st.session_state.munka_tipus = st.selectbox(
        "Munka jellege:",
        ["Tervezett munkák", "SOS kiszállás"],
        index=0 if st.session_state.munka_tipus == "Tervezett munkák" else 1
    )

    with st.expander("📑 Kiválasztott dokumentumok (pipáld ki, melyek készüljenek el):", expanded=True):
        osszes_dok_tipus = [
            "1. Árajánlat",
            "2. Munka Megrendelőlap",
            "3. Vállalkozási Szerződés",
            "4. Pótmunka-megrendelő",
            "5. Nyomáspróba Jegyzőkönyv (MSZ EN 806-4)",
            "6. Műszaki Átadás-átvételi Jegyzőkönyv"
        ]
        uj_kiv = []
        for dt in osszes_dok_tipus:
            if st.checkbox(dt, value=(dt in st.session_state.kivalasztott_dok), key=f"chk_dok_{dt}"):
                uj_kiv.append(dt)
        st.session_state.kivalasztott_dok = uj_kiv

    # Közös felhős ügyfelek javaslata
    try:
        felho_u = sb.table("ugyfelek").select("*").order("nev").execute().data or []
    except Exception:
        felho_u = []

    if felho_u:
        u_opciok = ["+ Új ügyfél rögzítése"] + [f"{r['nev']} ({r.get('cim', '')})" for r in felho_u]
        val_u = st.selectbox("Meglévő ügyfél kiválasztása a közös felhőből:", u_opciok)
        if val_u != "+ Új ügyfél rögzítése":
            sor_u = next(r for r in felho_u if f"{r['nev']} ({r.get('cim', '')})" == val_u)
            st.session_state.ugyfel["nev"] = sor_u.get("nev", "")
            st.session_state.ugyfel["tel"] = sor_u.get("telefon", "")
            st.session_state.ugyfel["email"] = sor_u.get("email", "")
            st.session_state.ugyfel["adoszam"] = sor_u.get("adoszam", "")
            cim_reszek = str(sor_u.get("cim", "")).split(" ")
            if cim_reszek and cim_reszek[0].isdigit() and len(cim_reszek[0]) == 4:
                st.session_state.ugyfel["irsz"] = cim_reszek[0]
                st.session_state.ugyfel["varos"] = irsz_mod.varos_keres(cim_reszek[0])

    u = st.session_state.ugyfel
    u["nev"] = st.text_input("Ügyfél neve / Cégnév *:", value=u["nev"])
    c_a1, c_a2, c_a3 = st.columns([1.2, 1, 1.5])
    u["orszag"] = c_a1.text_input("Ország:", value=u["orszag"])
    uj_irsz = c_a2.text_input("Irányítószám:", value=u["irsz"], max_chars=4)
    if uj_irsz != u["irsz"]:
        u["irsz"] = uj_irsz
        auto_v = irsz_mod.varos_keres(uj_irsz)
        if auto_v:
            u["varos"] = auto_v
    u["varos"] = c_a3.text_input("Város:", value=u["varos"])

    c_b1, c_b2, c_b3, c_b4 = st.columns([2, 1, 0.8, 0.8])
    u["utca"] = c_b1.text_input("Utca:", value=u["utca"])
    u["hsz"] = c_b2.text_input("Házszám:", value=u["hsz"])
    u["em"] = c_b3.text_input("Emelet:", value=u["em"])
    u["ajto"] = c_b4.text_input("Ajtó:", value=u["ajto"])

    u["m_eltero"] = st.checkbox("Munkavégzés helye eltér a lakcímtől / székhelytől", value=u["m_eltero"])
    if u["m_eltero"]:
        cm1, cm2, cm3 = st.columns([1.2, 1, 1.5])
        u["m_orszag"] = cm1.text_input("Munkavégzés országa:", value=u["m_orszag"])
        uj_mirsz = cm2.text_input("Munkavégzés irsz.:", value=u["m_irsz"], max_chars=4)
        if uj_mirsz != u["m_irsz"]:
            u["m_irsz"] = uj_mirsz
            auto_mv = irsz_mod.varos_keres(uj_mirsz)
            if auto_mv:
                u["m_varos"] = auto_mv
        u["m_varos"] = cm3.text_input("Munkavégzés városa:", value=u["m_varos"])
        cm4, cm5, cm6, cm7 = st.columns([2, 1, 0.8, 0.8])
        u["m_utca"] = cm4.text_input("Munkavégzés utcája:", value=u["m_utca"])
        u["m_hsz"] = cm5.text_input("Munkavégzés hsz.:", value=u["m_hsz"])
        u["m_em"] = cm6.text_input("Munkavégzés em.:", value=u["m_em"])
        u["m_ajto"] = cm7.text_input("Munkavégzés ajtó:", value=u["m_ajto"])

    c_k1, c_k2, c_k3 = st.columns(3)
    u["tel"] = c_k1.text_input("Telefonszám:", value=u["tel"])
    u["adoszam"] = c_k2.text_input("Adószám (cég esetén):", value=u["adoszam"])
    u["email"] = c_k3.text_input("E-mail cím:", value=u["email"])

    cb1, cb2, cb3 = st.columns(3)
    if cb1.button("💾 MENTÉS", type="primary", use_container_width=True):
        if u["nev"].strip():
            teljes_cim = f"{u['irsz']} {u['varos']}, {u['utca']} {u['hsz']} {u['em']} {u['ajto']}".strip()
            try:
                sb.table("ugyfelek").insert({
                    "nev": u["nev"].strip(), "cim": teljes_cim, "telefon": u["tel"].strip(),
                    "email": u["email"].strip(), "adoszam": u["adoszam"].strip(),
                    "ingatlan": st.session_state.munka_tipus, "megjegyzes": "Mobilról rögzítve",
                    "letrehozva": datetime.now().strftime("%Y.%m.%d.")
                }).execute()
            except Exception:
                pass
            st.session_state.mentett_fazisok.add(0)
            st.success("✅ Ügyféladatok elmentve az Összesítőbe és a közös felhőbe!")
        else:
            st.error("Add meg az ügyfél nevét!")

    if cb2.button("💾 MÓDOSÍTÁSOK MENTÉSE", use_container_width=True):
        st.session_state.mentett_fazisok.add(0)
        st.success("✅ Módosítások frissítve az Összesítőben!")

    if cb3.button("➡️ TOVÁBB", disabled=(0 not in st.session_state.mentett_fazisok), use_container_width=True):
        st.session_state.aktiv_fazis = 1
        st.rerun()
# --- 2. LAPFÜL: HELYSZÍNI ÁRAJÁNLAT (PC MUNKADÍJAK + EGYSZERŰSÍTETT KISZÁLLÁS + ANYAGOK) ---
elif st.session_state.aktiv_fazis == 1:
    st.markdown("<div class='kartya-doboz'><h4>2. Helyszíni Árajánlat & Tételek</h4></div>", unsafe_allow_html=True)
    if os.path.exists("sajat_munkadijak.csv"):
        df_m = pd.read_csv("sajat_munkadijak.csv", sep=";", encoding="utf-8-sig")
        kat_lista = ["Összes"] + sorted(df_m["Kategoria"].dropna().unique().tolist())
        kat = st.selectbox("Munkadíj kategória:", kat_lista)
        sz_m = df_m if kat == "Összes" else df_m[df_m["Kategoria"] == kat]
        tetel_nev = st.selectbox("Szolgáltatás:", sz_m["Megnevezes"].tolist())

        # Egyszerűsített Kiszállás kezelés (Egységár HUF/km + Alkalom)
        if "kiszállás" in str(tetel_nev).lower():
            ck1, ck2 = st.columns(2)
            km_ar = ck1.number_input("Egységár (HUF/km):", min_value=0, value=350, step=50)
            alkalom = ck2.number_input("Alkalom (vagy km):", min_value=1, value=1)
            if st.button("➕ Munkadíj hozzáadása (Kiszállás)", type="primary", use_container_width=True):
                st.session_state.kosar.append({
                    "Típus": "Munkadíj",
                    "Megnevezés": f"Kiszállás ({km_ar:,} HUF/km × {alkalom} alkalom)",
                    "Mennyiség": alkalom,
                    "Egységár": km_ar,
                    "Összesen": km_ar * alkalom
                })
                st.success("✅ Kiszállás hozzáadva!")
        else:
            sor = sz_m[sz_m["Megnevezes"] == tetel_nev].iloc[0]
            tol, ig, egys = szam_tisztit(sor["Tol"]), szam_tisztit(sor["Ig"]), str(sor["Egyseg"])
            ar = st.slider(f"Egységár ({tol:,} – {ig:,} HUF / {egys}):", tol, ig, tol, step=500) if ig > tol else st.number_input(f"Egységár (HUF / {egys}):", min_value=0, value=tol, step=500)
            menny = st.number_input(f"Mennyiség ({egys}):", min_value=1, value=1)
            if st.button("➕ Munkadíj hozzáadása", type="primary", use_container_width=True):
                st.session_state.kosar.append({
                    "Típus": "Munkadíj",
                    "Megnevezés": f"{tetel_nev} ({egys})",
                    "Mennyiség": menny,
                    "Egységár": ar,
                    "Összesen": ar * menny
                })
                st.success("✅ Munkadíj hozzáadva!")

    with st.expander("📦 Anyag hozzáadása a készletből"):
        if os.path.exists("anyaglista.csv"):
            df_a = pd.read_csv("anyaglista.csv", sep=";", encoding="utf-8-sig")
            nev_col = next((c for c in df_a.columns if "nev" in c.lower() or "megnevez" in c.lower()), df_a.columns[0])
            ar_col = next((c for c in df_a.columns if "ar" in c.lower() or "ár" in c.lower()), df_a.columns[-1])
            keres = st.text_input("Anyag keresése:")
            sz_a = df_a[df_a[nev_col].astype(str).str.lower().str.contains(keres.lower(), na=False)] if keres else df_a.head(50)
            if not sz_a.empty:
                a_op = {f"{r[nev_col]} — {szam_tisztit(r[ar_col]):,} HUF": (str(r[nev_col]), szam_tisztit(r[ar_col])) for _, r in sz_a.head(80).iterrows()}
                val_a = st.selectbox("Termék:", list(a_op.keys()))
                a_menny = st.number_input("Anyag mennyiség:", min_value=1, value=1)
                if st.button("➕ Anyag hozzáadása", use_container_width=True):
                    an, ea = a_op[val_a]
                    st.session_state.kosar.append({"Típus": "Anyag", "Megnevezés": an, "Mennyiség": a_menny, "Egységár": ea, "Összesen": ea * a_menny})
                    st.success("✅ Anyag hozzáadva!")

    if st.session_state.kosar:
        st.divider()
        veg = sum(x["Összesen"] for x in st.session_state.kosar)
        st.metric("MINDÖSSZESEN (Bruttó / AAM)", f"{veg:,} HUF".replace(",", " "))
        for i, item in enumerate(st.session_state.kosar):
            c1, c2 = st.columns([4.5, 0.8])
            c1.write(f"**{i+1}.** {item['Megnevezés']} | {item['Mennyiség']} db × {item['Egységár']:,} HUF = **{item['Összesen']:,} HUF**")
            if c2.button("🗑️", key=f"del_k_{i}"):
                st.session_state.kosar.pop(i)
                st.rerun()

    cb1, cb2, cb3 = st.columns(3)
    if cb1.button("💾 MENTÉS", type="primary", use_container_width=True):
        st.session_state.mentett_fazisok.add(1)
        st.success("✅ Tételek elmentve a kiválasztott dokumentumokba!")
    if cb2.button("💾 MÓDOSÍTÁSOK MENTÉSE", use_container_width=True):
        st.session_state.mentett_fazisok.add(1)
        st.success("✅ Módosított tételek frissítve az Összesítőben!")
    if cb3.button("➡️ TOVÁBB", disabled=(1 not in st.session_state.mentett_fazisok), use_container_width=True):
        st.session_state.aktiv_fazis = 2
        st.rerun()

# --- 3. LAPFÜL: EGYÉB DOKUMENTUMOK SZAKMAI ADATAI ---
elif st.session_state.aktiv_fazis == 2:
    st.markdown("<div class='kartya-doboz'><h4>3. Dokumentumok Szakmai Adatainak Kitöltése</h4></div>", unsafe_allow_html=True)
    da = st.session_state.dok_adatok
    val_szerk_dok = st.selectbox("Melyik kiválasztott dokumentum adatait szerkeszted?", st.session_state.kivalasztott_dok or ["1. Árajánlat"])

    if "Nyomáspróba" in val_szerk_dok:
        da["vizsgalt_rendszer"] = st.selectbox("Vizsgált rendszer:", ["Használati hideg- és melegvíz hálózat", "Fűtési előremenő és visszatérő vezeték", "Padlófűtési osztó-gyűjtő körök", "Gázvezeték hálózat"])
        da["cso_anyag"] = st.selectbox("Csővezeték anyaga:", ["Ötrétegű (PEX-AL-PEX)", "Réz csővezeték", "PP-R műanyag cső", "KPE nyomócső", "Acél csővezeték"])
        da["proba_kozeg"] = st.selectbox("Próbaközeg:", ["Ivóvíz", "Sűrített levegő / Nitrogén", "Fűtési víz"])
        da["meromuszer"] = st.text_input("Mérőműszer típusa (beírható):", value=da["meromuszer"])
        da["mert_ertekek"] = st.text_input("Mért értékek (próbanyomás, időtartam, nyomásesés):", value=da["mert_ertekek"])
    elif "Átadás" in val_szerk_dok:
        da["atadas_eredmeny"] = st.selectbox("Műszaki átadás eredménye:", ["Hiánytalanul, rendeltetésszerű működéssel átvéve", "Apróbb hiánypótlással átvéve", "Próbaüzem sikeresen lezárva"])
        da["fizetes"] = st.selectbox("Fizetési mód:", ["Készpénz", "Azonnali banki átutalás", "Átutalásos számla (8 nap)"])
    else:
        da["fizetes"] = st.selectbox("Fizetési mód:", ["Készpénz", "Azonnali banki átutalás", "Átutalásos számla (8 nap)"])

    da["megjegyzes"] = st.text_area("Szabadon kitölthető megjegyzés / műszaki leírás:", value=da["megjegyzes"], height=110)

    cb1, cb2, cb3 = st.columns(3)
    if cb1.button("💾 MENTÉS", type="primary", use_container_width=True):
        st.session_state.mentett_fazisok.add(2)
        st.success("✅ Dokumentum adatok elmentve az Összesítőbe!")
    if cb2.button("💾 MÓDOSÍTÁSOK MENTÉSE", use_container_width=True):
        st.session_state.mentett_fazisok.add(2)
        st.success("✅ Dokumentum adatok frissítve!")
    if cb3.button("➡️ TOVÁBB", disabled=(2 not in st.session_state.mentett_fazisok), use_container_width=True):
        st.session_state.aktiv_fazis = 3
        st.rerun()

# --- 4. LAPFÜL: KAMERA & FOTÓDOKUMENTÁCIÓ ---
elif st.session_state.aktiv_fazis == 3:
    st.markdown("<div class='kartya-doboz'><h4>4. Helyszíni Kamera & Fotódokumentáció</h4></div>", unsafe_allow_html=True)
    kam_kep = st.camera_input("Készíts fotót a készülék kamerájával:")
    if kam_kep:
        if st.button("➕ HOZZÁADÁS a fotólistához", type="primary", use_container_width=True):
            st.session_state.fotok.append({
                "nev": f"Helyszíni fotó #{len(st.session_state.fotok)+1}",
                "bytes": kam_kep.getvalue(),
                "idopont": datetime.now().strftime("%Y%m%d_%H%M%S")
            })
            st.rerun()

    for idx, fk in enumerate(st.session_state.fotok):
        cf1, cf2, cf3 = st.columns([0.8, 3.2, 0.7])
        cf1.image(fk["bytes"], width=65)
        fk["nev"] = cf2.text_input("Fotó megnevezése (pl. Konyhai nyomvonal):", value=fk["nev"], key=f"fnev_{idx}")
        if cf3.button("🗑️", key=f"fdel_{idx}"):
            st.session_state.fotok.pop(idx)
            st.rerun()

    cb1, cb2, cb3 = st.columns(3)
    if cb1.button("💾 MENTÉS", type="primary", use_container_width=True):
        st.session_state.mentett_fazisok.add(3)
        st.success("✅ Fotók rögzítve a munkához!")
    if cb2.button("💾 MÓDOSÍTÁSOK MENTÉSE", use_container_width=True):
        st.session_state.mentett_fazisok.add(3)
        st.success("✅ Fotólista frissítve!")
    if cb3.button("➡️ TOVÁBB", disabled=(3 not in st.session_state.mentett_fazisok), use_container_width=True):
        st.session_state.aktiv_fazis = 4
        st.rerun()

# --- 5. LAPFÜL: SZÍNKÓDOLT 0-24 ÓRÁS NAPTÁR & PROJEKTEK ---
elif st.session_state.aktiv_fazis == 4:
    st.markdown("<div class='kartya-doboz'><h4>5. Időpontfoglalás & 0–24 Órás Színkódolt Naptár</h4></div>", unsafe_allow_html=True)
    nf = st.session_state.naptar_foglalas
    nf["kategoria"] = st.selectbox("Munkakategória:", ["Projektek", "SOS szolgáltatás", "Felmérés"])
    nf["feladat"] = st.text_input("Elvégzendő feladat megnevezése:", value=nf["feladat"], placeholder="Pl. Csaptelep csere / Bojler telepítés")

    try:
        osszes_foglalas = sb.table("naptar").select("*").execute().data or []
    except Exception:
        osszes_foglalas = []

    # Színkódolt havi áttekintő (Zöld=szabad, Sárga=kevés szabad, Piros=betelt)
    ma = date.today()
    napok_szama = calendar.monthrange(ma.year, ma.month)[1]
    st.caption(f"Aktuális hónap ({ma.year}.{ma.month:02d}.) telítettség: 🟢 Szabad | 🟡 Kevés szabad | 🔴 Betelt")
    n_grid = st.columns(7)
    for d_szam in range(1, napok_szama + 1):
        d_str = f"{ma.year}-{ma.month:02d}-{d_szam:02d}"
        db_fog = len([x for x in osszes_foglalas if str(x.get("datum")) == d_str])
        jel = "🔴" if db_fog >= 8 else ("🟡" if db_fog >= 1 else "🟢")
        if n_grid[(d_szam - 1) % 7].button(f"{jel}{d_szam}", key=f"nday_{d_szam}"):
            nf["kezdo_datum"] = date(ma.year, ma.month, d_szam)
            st.rerun()

    nf["kezdo_datum"] = st.date_input("Kezdő dátum:", value=nf["kezdo_datum"])
    k_foglalt = [x for x in osszes_foglalas if str(x.get("datum")) == str(nf["kezdo_datum"])]

    st.write(f"**0–24 órás idősávok ({nf['kezdo_datum']}):**")
    for ora in range(24):
        sav = f"{ora:02d}:00-{ora+1:02d}:00" if ora < 23 else "23:00-24:00"
        talalat = next((x for x in k_foglalt if sav[:5] in str(x.get("idosav", ""))), None)
        co1, co2 = st.columns([4, 1])
        if talalat:
            co1.write(f"🔴 ❌ **{sav}** — FOGLALT")
            if co2.button("ℹ️ Info", key=f"inf_k_{ora}"):
                st.warning(f"📌 **{talalat.get('feladat')}** — {talalat.get('ugyfel')}, {talalat.get('helyszin')}")
        else:
            if co1.button(f"🟢 {sav} (Szabad — kattints a kiválasztáshoz)", key=f"sel_k_{ora}", use_container_width=True):
                nf["kezdo_ora"] = sav
                st.success(f"Kiválasztott kezdés: {nf['kezdo_datum']} {sav}")

    nf["veg_datum"] = st.date_input("Befejezés dátuma:", value=nf["veg_datum"])
    v_foglalt = [x for x in osszes_foglalas if str(x.get("datum")) == str(nf["veg_datum"])]
    with st.expander(f"🕒 Befejezés napja ({nf['veg_datum']}) 0–24 órás idősávjai"):
        for ora in range(24):
            sav = f"{ora:02d}:00-{ora+1:02d}:00" if ora < 23 else "23:00-24:00"
            talalat = next((x for x in v_foglalt if sav[:5] in str(x.get("idosav", ""))), None)
            cv1, cv2 = st.columns([4, 1])
            if talalat:
                cv1.write(f"🔴 ❌ **{sav}** — FOGLALT")
                if cv2.button("ℹ️ Info", key=f"inf_v_{ora}"):
                    st.warning(f"📌 **{talalat.get('feladat')}** — {talalat.get('ugyfel')}, {talalat.get('helyszin')}")
            else:
                if cv1.button(f"🟢 {sav}", key=f"sel_v_{ora}", use_container_width=True):
                    nf["veg_ora"] = sav
                    st.success(f"Kiválasztott befezés: {nf['veg_datum']} {sav}")

    cb1, cb2, cb3 = st.columns(3)
    if cb1.button("💾 MENTÉS", type="primary", use_container_width=True):
        u = st.session_state.ugyfel
        hely = f"{u['irsz']} {u['varos']}, {u['utca']} {u['hsz']}".strip()
        try:
            sb.table("naptar").insert({
                "datum": str(nf["kezdo_datum"]),
                "idosav": f"{nf['kezdo_ora']} -> {nf['veg_datum']} {nf['veg_ora']}",
                "ugyfel": u["nev"] or "Ügyfél",
                "helyszin": hely,
                "feladat": nf["feladat"] or st.session_state.munka_tipus,
                "tipus": nf["kategoria"],
                "statusz": "Ütemezve"
            }).execute()
        except Exception:
            pass
        st.session_state.mentett_fazisok.add(4)
        st.success("✅ Időpont elmentve a munkanaptárba és az Összesítőbe!")
    if cb2.button("💾 MÓDOSÍTÁSOK MENTÉSE", use_container_width=True):
        st.session_state.mentett_fazisok.add(4)
        st.success("✅ Naptár módosítások elmentve!")
    if cb3.button("➡️ TOVÁBB", disabled=(4 not in st.session_state.mentett_fazisok), use_container_width=True):
        st.session_state.aktiv_fazis = 5
        st.rerun()

# --- 6. LAPFÜL: DIGITÁLIS ÉRINTŐKÉPERNYŐS ALÁÍRÁS ---
elif st.session_state.aktiv_fazis == 5:
    st.markdown("<div class='kartya-doboz'><h4>6. Digitális, Érintőképernyős Helyszíni Aláírás</h4></div>", unsafe_allow_html=True)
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

    cb1, cb2 = st.columns(2)
    if cb1.button("💾 MENTÉS", type="primary", use_container_width=True):
        sajat_alairas_szinkron()
        st.session_state.mentett_fazisok.add(5)
        st.success("✅ Ügyfél és saját vállalkozói aláírás beillesztve a dokumentumokba!")
    if cb2.button("➡️ TOVÁBB", disabled=(5 not in st.session_state.mentett_fazisok), use_container_width=True):
        st.session_state.aktiv_fazis = 6
        st.rerun()
# --- 7. LAPFÜL: ÖSSZESÍTŐ & KÉSZ DOKUMENTUMOK ---
elif st.session_state.aktiv_fazis == 6:
    st.markdown("<div class='kartya-doboz'><h4>7. Összesítő & Kész PDF Dokumentumok</h4></div>", unsafe_allow_html=True)
    import dokumentumok as dok
    importlib.reload(dok)

    u = st.session_state.ugyfel
    da = st.session_state.dok_adatok
    nf = st.session_state.naptar_foglalas
    teljes_cim = f"{u['irsz']} {u['varos']}, {u['utca']} {u['hsz']} {u['em']} {u['ajto']}".strip()
    m_ar = sum(x["Összesen"] for x in st.session_state.kosar if x["Típus"] == "Munkadíj")
    a_ar = sum(x["Összesen"] for x in st.session_state.kosar if x["Típus"] == "Anyag")
    v_ar = m_ar + a_ar
    tetel_lista_sz = "\n".join([f"- {x['Megnevezés']} ({x['Mennyiség']} db): {x['Összesen']:,} Ft" for x in st.session_state.kosar])
    if da["megjegyzes"]:
        tetel_lista_sz += f"\nMegjegyzés: {da['megjegyzes']}"

    v_kep = os.path.abspath("vallalkozo_alairas.png") if os.path.exists("vallalkozo_alairas.png") else ""
    u_kep = os.path.abspath("ugyfel_alairas_akt.png") if os.path.exists("ugyfel_alairas_akt.png") else ""

    if st.session_state.elonezet_pdf:
        fn_prev, b_prev = st.session_state.elonezet_pdf
        if st.button("❌ Előnézet bezárása", type="primary", use_container_width=True):
            st.session_state.elonezet_pdf = None
            st.rerun()
        import fitz
        doc_v = fitz.open(stream=b_prev, filetype="pdf")
        for pi in range(len(doc_v)):
            st.image(doc_v.load_page(pi).get_pixmap(dpi=220).tobytes("png"), use_container_width=True)
        doc_v.close()
        st.divider()

    kijelolt_pdfek = []
    for idx, dt in enumerate(list(st.session_state.kivalasztott_dok)):
        bal_k, jobb_k = (u_kep, v_kep) if (dt.startswith("1.") or dt.startswith("2.") or dt.startswith("3.")) else (v_kep, u_kep)
        csomag = {
            "sorszam": datetime.now().strftime("%Y-%m%d"),
            "ugyfel_nev": u["nev"], "ugyfel_cim": teljes_cim, "ugyfel_tel": u["tel"], "ugyfel_email": u["email"],
            "kezdes": nf["kezdo_datum"].strftime("%Y. %m. %d."), "befejezes": nf["veg_datum"].strftime("%Y. %m. %d."),
            "fizetes": da["fizetes"], "leiras": tetel_lista_sz,
            "munka_ar": f"{m_ar:,}".replace(",", " "), "anyag_ar": f"{a_ar:,}".replace(",", " "), "vegosszeg": f"{v_ar:,}".replace(",", " "),
            "bal_alairas_kep": bal_k, "jobb_alairas_kep": jobb_k,
            "nyomas_minosites": "MEGFELELT", "szemrevetelezes": True, "atadas_eredmeny": da["atadas_eredmeny"],
            "vizsgalt_rendszer": da["vizsgalt_rendszer"], "cso_anyag": da["cso_anyag"],
            "proba_kozeg": da["proba_kozeg"], "meromuszer": da["meromuszer"], "mert_ertekek": da["mert_ertekek"]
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
        cs1, cs2, cs3, cs4 = st.columns([0.8, 3.2, 0.7, 0.7])
        if cs1.button("📄 PDF", key=f"prev_{idx}"):
            st.session_state.elonezet_pdf = (fnev, pdf_b.getvalue())
            st.rerun()
        cs2.write(f"**{dt}** — *{u['nev'] or 'Ügyfél'}*")
        if cs3.button("🗑️", key=f"rm_dok_{idx}"):
            st.session_state.kivalasztott_dok.remove(dt)
            st.rerun()
        if cs4.checkbox("", value=True, key=f"sel_pdf_{idx}"):
            kijelolt_pdfek.append((fnev, pdf_b.getvalue(), dt))

    st.divider()
    p_felho = "✅ " if "felho" in st.session_state.gomb_pipak else ""
    if st.button(f"{p_felho}☁️ Mentés felhőbe", type="primary", use_container_width=True):
        for fn, fb, dt_nev in kijelolt_pdfek:
            sb.storage.from_(BUCKET_NEV).upload(f"pdf/{fn}", fb, {"content-type": "application/pdf", "x-upsert": "true"})
            sb.table("ajanlatok").insert({
                "datum": datetime.now().strftime("%Y.%m.%d."), "ugyfel": u["nev"] or "Ügyfél",
                "cim": teljes_cim, "vegosszeg": str(v_ar), "statusz": dt_nev, "tetelek": tetel_lista_sz[:500]
            }).execute()
        for fk in st.session_state.fotok:
            fn_k = f"{re.sub(r'[^\\w\\-]', '_', u['nev'] or 'Ugyfel')}_{fk['idopont']}.jpg"
            sb.storage.from_(BUCKET_NEV).upload(f"fotok/{fn_k}", fk["bytes"], {"content-type": "image/jpeg", "x-upsert": "true"})
        st.session_state.gomb_pipak.add("felho")
        st.rerun()

    p_email = "✅ " if "email" in st.session_state.gomb_pipak else ""
    if st.button(f"{p_email}📧 Küldés e-mail-ben", use_container_width=True):
        if u["email"].strip():
            try:
                irsz_mod.email_kuldes_pdf(
                    "claquapipe.info@gmail.com",
                    os.environ.get("SMTP_JELSZO", ""),
                    u["email"].strip(),
                    f"CL-AquaPipe Dokumentumok — {u['nev']}",
                    f"Tisztelt {u['nev']}!\n\nMellékelten küldjük az elkészült CL-AquaPipe dokumentumokat.\n\nÜdvözlettel:\nCL-AquaPipe Rendszer",
                    [(fn, fb) for fn, fb, _ in kijelolt_pdfek]
                )
                st.session_state.gomb_pipak.add("email")
                st.rerun()
            except Exception as e:
                st.error(f"E-mail küldéshez állítsd be a Gmail alkalmazásjelszót a Streamlit Secrets-ben (SMTP_JELSZO): {e}")
        else:
            st.error("Nincs megadva ügyfél e-mail cím az 1. lapfülön!")

    p_print = "✅ " if "print" in st.session_state.gomb_pipak else ""
    if st.button(f"{p_print}🖨️ PDF nyomtatása", use_container_width=True):
        components.html("<script>window.parent.print();</script>", height=1)
        st.session_state.gomb_pipak.add("print")
        st.rerun()

    p_ment = "✅ " if "ment" in st.session_state.gomb_pipak else ""
    if kijelolt_pdfek:
        st.download_button(
            f"{p_ment}📥 PDF mentése saját készülékre ({kijelolt_pdfek[0][0]})",
            data=kijelolt_pdfek[0][1],
            file_name=kijelolt_pdfek[0][0],
            mime="application/pdf",
            use_container_width=True
        )

    st.divider()
    if st.button("🆕 Új munka indítása", type="primary", use_container_width=True):
        uj_munka_reset()
        st.rerun()
