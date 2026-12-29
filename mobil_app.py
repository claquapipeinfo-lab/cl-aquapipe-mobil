# -*- coding: utf-8 -*-
import os, json, base64, importlib, importlib.util, sqlite3
import urllib.parse as _up
from datetime import datetime, date, timedelta
import streamlit as st
import streamlit.components.v1 as components
import kozos_motor as km
import dokumentumok as dok
import fitz

st.set_page_config(
    page_title="CL-AquaPipe — Központi Elérőegység (Mobil)",
    page_icon="logo.png" if os.path.exists("logo.png") else "🔧",
    layout="wide",
)

st.markdown("""
<style>
.stApp { background-color: #0B2545 !important; color: #FFFFFF !important; }
div[data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="manage-app-button"], button[data-testid="manage-app-button"],
[data-testid="stAppDeployButton"], div[class*="viewerBadge"], footer, #MainMenu,
header[data-testid="stHeader"] { display: none !important; visibility: hidden !important; }
.block-container { padding: calc(env(safe-area-inset-top, 16px) + 0.5rem) 0.8rem 3rem 0.8rem !important; max-width: 1100px !important; }
.kartya-doboz {
    background: linear-gradient(135deg, rgba(11,37,69,0.96), rgba(18,52,96,0.96));
    border: 2px solid #D4AF37;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.35);
}
.stButton > button, .stDownloadButton > button {
    background-color: #FFFFFF !important;
    color: #0B2545 !important;
    border: 2px solid #D4AF37 !important;
    border-radius: 10px !important;
    font-weight: 800 !important;
    min-height: 48px !important;
    font-size: 15px !important;
}
.stButton > button[kind="primary"] {
    background-color: #D4AF37 !important;
    color: #0B2545 !important;
}
input, textarea, select { background-color: #FFFFFF !important; color: #0B2545 !important; font-weight: 600 !important; }
label, label p, [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p,
.stApp p, .stApp span, .stApp label, [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li, div[data-testid="stRadio"] label *,
div[data-testid="stCheckbox"] label *, div[data-testid="stExpander"] summary *,
button[data-baseweb="tab"] * { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
div[data-testid="stRadio"] > div[role="radiogroup"] > label,
button[data-baseweb="tab"], div[data-testid="stExpander"] details > summary {
    background-color: rgba(11, 37, 69, 0.94) !important;
    border: 1.5px solid #D4AF37 !important;
    border-radius: 9px !important;
}
input, textarea, select, .stButton > button *, .stDownloadButton > button *,
div[data-baseweb="select"] > div, div[data-baseweb="select"] input,
div[data-baseweb="base-input"] input, div[data-baseweb="base-input"] textarea {
    color: #0B2545 !important; -webkit-text-fill-color: #0B2545 !important;
}
</style>
""", unsafe_allow_html=True)

if st.session_state.get("toast_msg"):
    st.toast(st.session_state.pop("toast_msg"), icon="✅")

def _szinkron_le_felhobol(sb):
    for _fn in [
        "vallalkozoi_profil.json", "admin_elrendezes.json", "dokumentum_csomagok.json",
        "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json",
        "szerzodes_opciok.json", "ajanlat_opciok.json", "sos_opciok.json", "admin_beallitasok.json",
    ]:
        if os.path.exists(_fn):
            try:
                os.remove(_fn)
            except Exception:
                pass
    try:
        if sb is not None:
            _rdb_bytes = sb.storage.from_(km.BUCKET_NEV).download("rendszer/epuletgepeszet_raktar.db")
            if _rdb_bytes and len(_rdb_bytes) > 100:
                os.makedirs("Helyi_Adatbazis", exist_ok=True)
                with open(os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db"), "wb") as _rf:
                    _rf.write(_rdb_bytes)
    except Exception:
        pass
    st.session_state["profil"] = km.profil_betolt(sb)
    st.session_state["elrendezes"] = km.elrendezes_betolt(sb)
    st.session_state["admin_sema"] = km.admin_sema_betolt(sb)
    km.csomagok_betolt(sb)
    km.ugyfelek_betolt(sb)
    km.naptar_betolt(sb)
    km.raktar_betolt(sb)

def _szinkron_fel_felhobe(sb):
    _p = dict(st.session_state.get("profil", {}))
    _p["beallitva"] = True
    st.session_state["profil"] = _p
    km.profil_ment(sb, _p)
    km.elrendezes_ment(sb, st.session_state.get("elrendezes", {}))
    km.csomagok_ment(sb, km.csomagok_betolt(None))
    km.ugyfelek_ment_lista(sb, km.ugyfelek_betolt(None))
    km.naptar_ment(sb, km.naptar_betolt(None))
    km.raktar_ment(sb, km.raktar_betolt(None))
    try:
        _rdb_p = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
        if os.path.exists(_rdb_p) and sb is not None:
            with open(_rdb_p, "rb") as _rf:
                sb.storage.from_(km.BUCKET_NEV).upload("rendszer/epuletgepeszet_raktar.db", _rf.read(), {"upsert": "true"})
    except Exception:
        pass
def alairo_panel(aria_n, btn_k, state_k):
    h = (
        '<div style="border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:6px;text-align:center">'
        '<canvas id="pad" width="400" height="140" style="width:100%;height:140px;touch-action:none;border-bottom:1px dashed #ccc"></canvas>'
        '<div style="margin-top:6px;display:flex;gap:8px">'
        '<button type="button" onclick="ctx.clearRect(0,0,c.width,c.height)" style="flex:1;padding:8px;border-radius:8px;border:1px solid #0B2545;background:#f0f0f0;font-weight:bold">🗑️ Törlés</button>'
        '<button type="button" onclick="ment()" style="flex:2;padding:8px;border-radius:8px;border:none;background:#D4AF37;color:#0B2545;font-weight:bold">✍️ Kész, rögzítés</button>'
        '</div></div>'
        '<script>var c=document.getElementById("pad"),ctx=c.getContext("2d"),d=false;ctx.lineWidth=3;ctx.lineCap="round";ctx.strokeStyle="#0B2545";'
        'function pos(e){var r=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;return{x:(t.clientX-r.left)*(c.width/r.width),y:(t.clientY-r.top)*(c.height/r.height)}}'
        'function st(e){e.preventDefault();d=true;var p=pos(e);ctx.beginPath();ctx.moveTo(p.x,p.y)}'
        'function mv(e){if(!d)return;e.preventDefault();var p=pos(e);ctx.lineTo(p.x,p.y);ctx.stroke()}'
        'function en(){d=false}c.addEventListener("touchstart",st,{passive:false});c.addEventListener("touchmove",mv,{passive:false});c.addEventListener("touchend",en);'
        'c.addEventListener("mousedown",st);c.addEventListener("mousemove",mv);c.addEventListener("mouseup",en);'
        'function ment(){var u=c.toDataURL("image/png"),ts=window.parent.document.querySelectorAll("textarea");'
        'for(var i=0;i<ts.length;i++)if(ts[i].getAttribute("aria-label")==="ARIA_PLACEHOLDER"){ts[i].focus();'
        'Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,"value").set.call(ts[i],u);'
        'ts[i].dispatchEvent(new Event("input",{bubbles:true}));ts[i].dispatchEvent(new Event("change",{bubbles:true}));break;}'
        'setTimeout(function(){var bs=window.parent.document.querySelectorAll("button");for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes("Aláírás rögzítése")){bs[j].click();break;}},250);}</script>'
    ).replace("ARIA_PLACEHOLDER", aria_n)
    components.html(h, height=215)
    st.button("📥 Aláírás rögzítése a PDF-re", key=btn_k)
    b64 = st.text_area(aria_n, height=1, label_visibility="collapsed")
    if b64 and b64.startswith("data:image/png;base64,") and st.session_state.get(state_k) != b64:
        open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(b64.split(",")[1]))
        st.session_state[state_k] = b64
        st.session_state["toast_msg"] = "Aláírás rögzítve a dokumentumra!"
        st.rerun()
    if os.path.exists("ugyfel_alairas_akt.png"):
        st.success("✅ Aláírás rögzítve!")

sb = km.get_sb()
if "mob_init_sync" not in st.session_state:
    _szinkron_le_felhobol(sb)
    st.session_state["mob_init_sync"] = True

if "profil" not in st.session_state:
    st.session_state["profil"] = km.profil_betolt(sb)
if "elrendezes" not in st.session_state:
    st.session_state["elrendezes"] = km.elrendezes_betolt(sb)
if "aktiv_oldal" not in st.session_state:
    st.session_state["aktiv_oldal"] = "fooldal"

prof = st.session_state["profil"]
elr = st.session_state["elrendezes"]

st.markdown(
    f"<div class='kartya-doboz' style='text-align:center;'>"
    f"<h2 style='color:#D4AF37;margin:0;'>🔧 {prof.get('cegnev', 'CL-AquaPipe')} — Központi Elérőegység</h2>"
    f"<p style='margin:4px 0 0 0;font-size:13px;'>{km.profil_szoveges_blokk(prof)}</p>"
    f"</div>",
    unsafe_allow_html=True,
)

try:
    _sp_sos = importlib.util.spec_from_file_location("csomag_02_sos_kozpont", os.path.join("bovitesek", "csomag_02_sos_kozpont.py"))
    if _sp_sos and _sp_sos.loader:
        _md_sos = importlib.util.module_from_spec(_sp_sos)
        _sp_sos.loader.exec_module(_md_sos)
        _md_sos.render_sos_csempe_felul(sb)
except Exception:
    pass

top_f, top_m, top_s = st.columns([1.0, 1.0, 1.2])
if top_f.button("🏠 Kezdőlap", use_container_width=True, key="mob_fo_btn"):
    st.session_state["aktiv_oldal"] = "fooldal"
    st.rerun()
if top_m.button("💾 Mentés (Felhő)", type="primary", use_container_width=True, key="mob_ment_btn"):
    _szinkron_fel_felhobe(sb)
    st.success(f"✅ Mentve a közös felhőbe! ({datetime.now().strftime('%H:%M:%S')})")
if top_s.button("🔄 Szinkron (PC ↔ Mobil)", use_container_width=True, key="mob_szink_btn"):
    _szinkron_le_felhobol(sb)
    st.session_state["toast_msg"] = f"PC ↔ Mobil élő szinkron kész! ({datetime.now().strftime('%H:%M:%S')})"
    st.rerun()

def _vissza_gomb():
    if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key=f"vissza_{st.session_state['aktiv_oldal']}"):
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()
if st.session_state["aktiv_oldal"] == "fooldal":
    tiltott_id = {"gyorsszerviz", "bovitmenyek"}
    aktiv_csempek = [dict(c) for c in elr.get("csempek", []) if c.get("aktiv", True) and c.get("id") not in tiltott_id]

    _raktar_hiany_db = 0
    try:
        _rdb_kpi = os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db")
        if os.path.exists(_rdb_kpi):
            _ck = sqlite3.connect(_rdb_kpi)
            _raktar_hiany_db = int(_ck.execute("SELECT COUNT(*) FROM raktar_tetelek WHERE min_keszlet > 0 AND mennyiseg <= min_keszlet").fetchone()[0])
            _ck.close()
    except Exception:
        _raktar_hiany_db = 0

    _gar_esedekes_db = 0
    try:
        _ma_kpi = datetime.now().date()
        _hatar_kpi = _ma_kpi + timedelta(days=30)
        for _cs_g in km.csomagok_betolt(None):
            if not isinstance(_cs_g, dict):
                continue
            _g_dat = str(_cs_g.get("kovetkezo_karbantartas") or _cs_g.get("garancia_lejarat") or "").strip()[:10].replace(".", "-").replace("/", "-")
            if len(_g_dat) == 10 and _g_dat[4] == "-":
                try:
                    _gd = datetime.strptime(_g_dat, "%Y-%m-%d").date()
                    if _ma_kpi <= _gd <= _hatar_kpi:
                        _gar_esedekes_db += 1
                except Exception:
                    pass
    except Exception:
        _gar_esedekes_db = 0

    for _ci in aktiv_csempek:
        if _ci.get("id") == "nyomasproba_varazslo":
            _ci["nev"] = "NYOMÁSPRÓBA JEGYZŐKÖNYV"
        elif _ci.get("id") == "raktar_anyag":
            _jel = f"🔴 {_raktar_hiany_db} hiány" if _raktar_hiany_db > 0 else "🟢 Rendben"
            _ci["nev"] = f"RAKTÁR & ANYAGRENDELÉS ({_jel})"
        elif _ci.get("id") == "garancia_figyelo":
            _gjel = f"🟡 {_gar_esedekes_db} esedékes" if _gar_esedekes_db > 0 else "0 esedékes"
            _ci["nev"] = f"GARANCIA & KARBANTARTÁS ({_gjel})"

    extra_csempek = [
        {"id": "nyomasproba_varazslo", "ikon": "🧪", "nev": "NYOMÁSPRÓBA JEGYZŐKÖNYV", "aktiv": True},
        {"id": "penzugy_statusz", "ikon": "💰", "nev": "PÉNZÜGYI STÁTUSZOK & KÖVETÉS", "aktiv": True},
        {"id": "mernoki_ai_pro", "ikon": "🧠", "nev": "MÉRNÖKI AI PRO & TUDÁSTÁR", "aktiv": True},
        {"id": "vallalkozoi_profil", "ikon": "👤", "nev": "VÁLLALKOZÓI PROFIL & DÍJSZABÁS", "aktiv": True},
    ]
    meglevo_idk = {c.get("id") for c in aktiv_csempek}
    for ec in extra_csempek:
        if ec["id"] not in meglevo_idk:
            aktiv_csempek.append(ec)

    st.markdown("<style>div[data-testid='column'] button { min-height: 92px !important; white-space: pre-wrap !important; font-size: 15px !important; }</style>", unsafe_allow_html=True)
    for i in range(0, len(aktiv_csempek), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j < len(aktiv_csempek):
                cs_tile = aktiv_csempek[i + j]
                if cols[j].button(f"{cs_tile.get('ikon', '📌')}\n{cs_tile.get('nev', '')}", key=f"mob_tile_{cs_tile.get('id')}_{i+j}", use_container_width=True):
                    if os.path.exists("ugyfel_alairas_akt.png"):
                        os.remove("ugyfel_alairas_akt.png")
                    st.session_state["aktiv_oldal"] = cs_tile.get("id")
                    st.rerun()

elif st.session_state["aktiv_oldal"] == "beerkezett_sos_munkalapok":
    _vissza_gomb()
    _sp_sos2 = importlib.util.spec_from_file_location("csomag_02_sos_kozpont", os.path.join("bovitesek", "csomag_02_sos_kozpont.py"))
    if _sp_sos2 and _sp_sos2.loader:
        _md_sos2 = importlib.util.module_from_spec(_sp_sos2)
        _sp_sos2.loader.exec_module(_md_sos2)
        _md_sos2.render_beerkezett_sos_ablak(sb)

elif st.session_state["aktiv_oldal"] in ["uj_projekt", "fodokumentum"]:
    _vissza_gomb()
    if "proj_uj" not in st.session_state:
        st.session_state["proj_uj"] = {
            "lepes": 0, "dok_tipus": "Tételes Árajánlat", "javito_forras": "",
            "ugyfel": {"nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""},
            "tetelek": [], "fizetes": "Átutalás (8 nap)",
            "zaradekok": list(prof.get("szakmak", {}).keys()) if isinstance(prof.get("szakmak"), dict) else list(prof.get("szakmak", [])),
            "pipak": {"garancia": True, "helyszin_tiszta": True, "anyag_eloleg": False, "utemterv": True},
            "megjegyzes": "", "fotok_elotte": [],
        }
    import varazslo_bovites as vb
    importlib.reload(vb)
    pu = st.session_state["proj_uj"]
    if pu.get("lepes", 0) == 5:
        alairo_panel("proj_alairas_b64", "mp_al_btn", "mp_al_ok")
        u = pu["ugyfel"]
        prof_snap = json.loads(json.dumps(prof))
        ssz_elo = km.kovetkezo_sorszam(sb, "PRO")
        ma_str = datetime.now().strftime("%Y.%m.%d.")
        veg = sum(km.szam_tisztit(x.get("Összesen", 0)) for x in pu.get("tetelek", []))
        zar_sz = "\n\n".join([f"• {z}: {km.SZAKMAI_SZERZODES_ZARADEKOK.get(z, z)}" for z in pu.get("zaradekok", [])])
        cs_adat = {
            "dok_cim": pu["dok_tipus"], "sorszam": ssz_elo, "datum": ma_str,
            "ugyfel": u, "profil": prof_snap, "tetelek": pu["tetelek"], "vegosszeg": veg,
            "fizetesi_mod": pu["fizetes"], "zaradek_szoveg": zar_sz, "megjegyzes": pu.get("megjegyzes", ""),
        }
        pdf_b = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("👁️ PDF Előnézet", use_container_width=True):
            dv = fitz.open(stream=pdf_b, filetype="pdf")
            for pi in range(len(dv)):
                st.image(dv.load_page(pi).get_pixmap(dpi=160).tobytes("png"), use_container_width=True)
            dv.close()
        if st.button("💾 PROJEKT MENTÉSE A FELHŐBE", type="primary", use_container_width=True):
            pfn = f"{ssz_elo}_Fodokumentum.pdf"
            sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ssz_elo}/{pfn}", pdf_b, {"content-type": "application/pdf", "x-upsert": "true"})
            km.csomag_hozzaad_vagy_frissit(sb, {
                "sorszam": ssz_elo, "kategoria": "PROJEKT", "dok_tipus": pu["dok_tipus"], "datum": ma_str,
                "statusz": "AKTÍV", "javito_forras": pu.get("javito_forras", ""), "ugyfel": u, "vegosszeg": veg,
                "profil_pillanatkep": prof_snap,
                "dokumentumok": [{"cim": pu["dok_tipus"], "fajlnev": pfn, "utvonal": f"csomagok/{ssz_elo}/{pfn}", "datum": ma_str}],
                "fotok_elotte": [], "fotok_kozben": [], "fotok_utana": [],
            })
            _szinkron_fel_felhobe(sb)
            del st.session_state["proj_uj"]
            st.session_state["toast_msg"] = f"Projekt mentve és szinkronizálva! ({ssz_elo})"
            st.session_state["aktiv_oldal"] = "fooldal"
            st.rerun()

elif st.session_state["aktiv_oldal"] in ["uj_szerzodes", "szerzodes"]:
    _vissza_gomb()
    import szerzodes_varazslo as szv_m
    importlib.reload(szv_m)
    szv_m.render_vallalkozasi_szerzodes_varazslo(sb)

elif st.session_state["aktiv_oldal"] in ["sos_munka", "sos"]:
    _vissza_gomb()
    if "sos_uj" not in st.session_state:
        st.session_state["sos_uj"] = {
            "lepes": 0, "javito_forras": "",
            "bejelentes": datetime.now().strftime("%Y.%m.%d. %H:%M"),
            "kierkezes": datetime.now().strftime("%Y.%m.%d. %H:%M"),
            "ingatlan": "Családi ház",
            "ugyfel": {"nev": "", "irsz": "", "varos": "", "utca": "", "tel": "", "email": "", "adoszam": ""},
            "hibak": {"azonnali_elzaras": True, "vegleges_javitas": True, "nyomasproba_ok": True, "biztosito_dok": True},
            "tetelek": [
                {"Megnevezés": "SOS sürgősségi kiszállási és hibafeltárási díj", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 18000, "Összesen": 18000},
                {"Megnevezés": "Azonnali elzárás, kármentés és csőszakasz-javítás", "Mennyiség": 1, "Egység": "db", "Egységár": 32000, "Összesen": 32000},
            ],
            "fizetes": "Készpénz", "megjegyzes": "", "fotok": [],
        }
    import sos_bovites as sbov
    importlib.reload(sbov)
    su = st.session_state["sos_uj"]
    if su.get("lepes", 0) == 4:
        alairo_panel("sos_alairas_b64", "ms_al_btn", "ms_al_ok")
        u = su["ugyfel"]
        prof_snap = dict(prof)
        ssz_elo = km.kovetkezo_sorszam(sb, "SOS")
        ma_str = datetime.now().strftime("%Y.%m.%d.")
        veg = sum(km.szam_tisztit(x.get("Összesen", 0)) for x in su.get("tetelek", []))
        cs_adat = {"dok_cim": "SOS Hibaelhárítási Munkalap", "sorszam": ssz_elo, "datum": ma_str, "ugyfel": u, "profil": prof_snap, "tetelek": su["tetelek"], "vegosszeg": veg, "fizetesi_mod": su["fizetes"], "megjegyzes": su.get("megjegyzes", "")}
        pdf_b = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
        if st.button("💾 SOS CSOMAG MENTÉSE & SZINKRONIZÁLÁSA", type="primary", use_container_width=True):
            pfn = f"{ssz_elo}_SOS_Munkalap.pdf"
            sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{ssz_elo}/{pfn}", pdf_b, {"content-type": "application/pdf", "x-upsert": "true"})
            km.csomag_hozzaad_vagy_frissit(sb, {
                "sorszam": ssz_elo, "kategoria": "SOS", "dok_tipus": "SOS Hibaelhárítási Munkalap", "datum": ma_str,
                "statusz": "AKTÍV", "javito_forras": su.get("javito_forras", ""), "ugyfel": u, "vegosszeg": veg,
                "profil_pillanatkep": prof_snap,
                "dokumentumok": [{"cim": "SOS Hibaelhárítási Munkalap", "fajlnev": pfn, "utvonal": f"csomagok/{ssz_elo}/{pfn}", "datum": ma_str}],
                "fotok_elotte": [], "fotok_kozben": [], "fotok_utana": [],
            })
            _szinkron_fel_felhobe(sb)
            del st.session_state["sos_uj"]
            st.session_state["toast_msg"] = f"SOS munkalap mentve és szinkronizálva! ({ssz_elo})"
            st.session_state["aktiv_oldal"] = "fooldal"
            st.rerun()
elif st.session_state["aktiv_oldal"] in ["mentett_dokumentumok", "dossziek", "projektek"]:
    _vissza_gomb()
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📂 Mentett Dokumentumok & Teljes Projekt-dossziék</h3></div>", unsafe_allow_html=True)
    cs_all = km.csomagok_betolt(sb)
    keres_d = st.text_input("🔍 Keresés sorszám vagy ügyfélnév alapján:", key="mob_dok_keres")
    szurt = [c for c in cs_all if keres_d.lower() in f"{c.get('sorszam','')} {c.get('ugyfel',{}).get('nev','')}".lower()] if keres_d.strip() else cs_all[:25]
    for cs in szurt:
        ssz = cs.get("sorszam", "")
        u_c = cs.get("ugyfel", {})
        with st.expander(f"📁 {ssz} — {u_c.get('nev', '')} ({km.szam_tisztit(cs.get('vegosszeg', 0)):,} Ft | {cs.get('statusz', 'AKTÍV')})"):
            st.write(f"📍 {u_c.get('irsz', '')} {u_c.get('varos', '')} {u_c.get('utca', '')} | 📞 {u_c.get('tel', '')}")
            akcio = st.selectbox(
                "Al-dokumentum / Művelet kiválasztása:",
                [
                    "— Válassz műveletet —",
                    "➕ Pótmunka-megrendelő (Szervizautó-levonással)",
                    "🏁 Műszaki Átadás-Átvétel & Jótállási Jegy",
                    "📜 Kivitelezői Megfelelőségi Nyilatkozat",
                    "✅ Teljesítésigazolás",
                ],
                key=f"mob_act_{ssz}",
            )
            if akcio == "➕ Pótmunka-megrendelő (Szervizautó-levonással)":
                import potmunka_modul as pmm
                pmm.potmunka_varazslo_urlap(sb, cs)
            elif akcio == "🏁 Műszaki Átadás-Átvétel & Jótállási Jegy":
                import atadas_modul as atm
                atm.atadas_varazslo_urlap(sb, cs)
            elif akcio == "📜 Kivitelezői Megfelelőségi Nyilatkozat":
                import jogszabalyi_okiratok as jom
                jom.megfelelosegi_nyilatkozat_urlap(sb, cs)
            elif akcio == "✅ Teljesítésigazolás":
                import jogszabalyi_okiratok as jom
                jom.teljesitesigazolas_urlap(sb, cs)
            for dk in cs.get("dokumentumok", []):
                try:
                    fb = sb.storage.from_(km.BUCKET_NEV).download(dk.get("utvonal", ""))
                    st.download_button(f"📄 Letöltés: {dk.get('fajlnev')}", data=fb, file_name=dk.get("fajlnev", "dok.pdf"), mime="application/pdf", key=f"mdl_{ssz}_{dk.get('fajlnev')}", use_container_width=True)
                except Exception:
                    pass

elif st.session_state["aktiv_oldal"] in ["raktar_anyag", "raktar"]:
    _vissza_gomb()
    import raktar_kozponti as rk
    rk.raktar_es_szervizauto_oldal()
    if st.button("☁️ Raktárkészlet azonnali felküldése a PC-re", type="primary", use_container_width=True, key="mob_rk_sync"):
        _szinkron_fel_felhobe(sb)
        st.success("✅ Élő SQLite raktárkészlet szinkronizálva a PC-vel!")

elif st.session_state["aktiv_oldal"] == "nyomasproba_varazslo":
    _vissza_gomb()
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🧪 Önálló Nyomáspróba Jegyzőkönyv</h3></div>", unsafe_allow_html=True)
    cs_all = km.csomagok_betolt(sb)
    if cs_all:
        op_ny = {f"{c.get('sorszam')} — {c.get('ugyfel', {}).get('nev', '')}": c for c in cs_all}
        sel_ny = st.selectbox("Kapcsolódó projekt:", list(op_ny.keys()), key="mob_ny_proj")
        cs_ny = op_ny[sel_ny]
        ny_tip = st.selectbox("Szabvány:", ["MSZ EN 806-4 Ivóvízhálózat nyomáspróba jegyzőkönyv", "Fűtési és padlófűtési rendszer nyomáspróba jegyzőkönyv", "Gáztömörségi jegyzőkönyv"], key="m_ny_tip")
        ny_bar = st.text_input("Próbanyomás:", value="10,0 bar", key="m_ny_bar")
        ny_perc = st.text_input("Időtartam:", value="60 perc", key="m_ny_perc")
        ny_min = st.radio("Minősítés:", ["MEGFELELT (Üzembe helyezhető)", "NEM FELELT MEG"], horizontal=True, key="m_ny_min")
        if st.button("💾 NYOMÁSPRÓBA MENTÉSE A DOSSZIÉBA", type="primary", use_container_width=True):
            uj_ssz = f"{cs_ny['sorszam']}-NYOM-{len(cs_ny.get('dokumentumok', [])) + 1}"
            ma_s = datetime.now().strftime("%Y.%m.%d.")
            pb = dok.general_hivatalos_dokumentum({"dok_cim": ny_tip, "sorszam": uj_ssz, "datum": ma_s, "ugyfel": cs_ny.get("ugyfel", {}), "profil": prof, "tetelek": [], "vegosszeg": 0, "megjegyzes": f"Próbanyomás: {ny_bar} | Időtartam: {ny_perc} | Minősítés: {ny_min}"}).getvalue()
            fn = f"{uj_ssz}_Nyomasproba.pdf"
            sb.storage.from_(km.BUCKET_NEV).upload(f"csomagok/{cs_ny['sorszam']}/{fn}", pb, {"content-type": "application/pdf", "x-upsert": "true"})
            cs_ny.setdefault("dokumentumok", []).append({"cim": ny_tip, "fajlnev": fn, "utvonal": f"csomagok/{cs_ny['sorszam']}/{fn}", "datum": ma_s})
            km.csomag_hozzaad_vagy_frissit(sb, cs_ny)
            _szinkron_fel_felhobe(sb)
            st.success(f"✅ Nyomáspróba jegyzőkönyv mentve: {uj_ssz}")

elif st.session_state["aktiv_oldal"] == "penzugy_statusz":
    _vissza_gomb()
    import penzugy_statusz_modul as psm
    psm.render_statusz_panel(sb, km, telj_nezet=True)

elif st.session_state["aktiv_oldal"] == "mernoki_ai_pro":
    _vissza_gomb()
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>🧠 Mérnöki AI Pro & Helyszíni Tudástár</h3></div>", unsafe_allow_html=True)
    import mernoki_ai_pro_motor as mai
    cfg = mai.cfg_betolt()
    api_key = cfg.get("api_key", "")
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            api_key = ""
    if not api_key:
        st.warning("⚠️ Nincs beállítva Gemini API kulcs a PC-s Mérnöki AI Pro beállításokban.")
    else:
        q_ai = st.text_area("Helyszíni műszaki kérdés, méretezés vagy anyagigény:", key="mob_ai_kerdes")
        if st.button("🚀 Mérnöki Elemzés Indítása", type="primary", use_container_width=True) and q_ai.strip():
            with st.spinner("Mérnöki AI Pro számol a saját raktárad és áraid alapján..."):
                valasz, _ = mai.mernoki_elemzes_futtat(api_key, cfg.get("modell", "gemini-2.5-flash"), q_ai.strip())
                st.markdown(valasz)

elif st.session_state["aktiv_oldal"] in ["naptar", "idopontok"]:
    _vissza_gomb()
    naptar = km.naptar_betolt(sb)
    ma_s = str(date.today())
    st.markdown(f"<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>📅 Naptár & Időpontok ({ma_s})</h3></div>", unsafe_allow_html=True)
    for ev in sorted(naptar, key=lambda k: k.get("datum", "")):
        if ev.get("datum", "") >= ma_s:
            st.info(f"**{ev.get('datum')} | {ev.get('idosav')}** — **{ev.get('ugyfel')}**: {ev.get('feladat')}")
    ud = str(st.date_input("Dátum:", value=date.today(), key="mcd"))
    ui = st.selectbox("Idősáv:", [f"{h:02d}:00–{h+1:02d}:00" for h in range(23)], index=8)
    uu = st.text_input("Ügyfél:")
    uf = st.text_input("Feladat:")
    if st.button("💾 NAPTÁR MENTÉS & SZINKRON", type="primary", use_container_width=True) and (uu.strip() or uf.strip()):
        naptar.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "datum": ud, "idosav": ui, "ugyfel": uu.strip() or "Ügyfél", "feladat": uf.strip(), "statusz": "Tervezett", "zarolt": False})
        km.naptar_ment(sb, naptar)
        st.success("✅ Naptárbejegyzés mentve és szinkronizálva!")
        st.rerun()

elif st.session_state["aktiv_oldal"] in ["ugyfelek", "ugyfel_lista"]:
    _vissza_gomb()
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>👥 Ügyfelek & Navigáció</h3></div>", unsafe_allow_html=True)
    for u in km.ugyfelek_betolt(sb):
        tl, cm = u.get("telefon") or u.get("tel", ""), u.get("cim", "")
        nu = f"https://google.com{_up.quote(cm)}&travelmode=driving"
        ui = km.tel_nemzetkozi(tl)
        um = km.ertesito_szoveg("indulas", u.get("nev", ""), cm, "egyeztetés szerint", prof.get("cegnev", "CL-AquaPipe"), prof.get("telefon", "+36 30 657 5044"))
        uw = f"https://wa.me{ui}?text={_up.quote(um)}" if ui else "#"
        us = f"sms:+{ui}?body={_up.quote(um)}" if ui else "#"
        st.markdown(
            f"<div style='background:#FFF;color:#0B2545;border:2px solid #D4AF37;border-radius:10px;padding:10px;margin-bottom:8px;'>"
            f"<b>{u.get('nev')}</b><br>📍 {cm}<br>📞 <a href='tel:{tl}' style='color:#0B2545;font-weight:800;'>{tl}</a> | "
            f"🗺️ <a href='{nu}' target='_blank' style='color:#B8860B;font-weight:800;'>Útvonal</a>"
            f"<div style='display:flex;gap:8px;margin-top:8px;'>"
            f"<a href='{uw}' target='_blank' style='flex:1;text-align:center;background:#25D366;color:#FFF;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>💬 WhatsApp</a>"
            f"<a href='{us}' target='_blank' style='flex:1;text-align:center;background:#0B2545;color:#D4AF37;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>✉️ SMS</a>"
            f"</div></div>",
            unsafe_allow_html=True,
        )

elif st.session_state["aktiv_oldal"] == "vallalkozoi_profil":
    _vissza_gomb()
    st.markdown("<div class='kartya-doboz'><h3 style='color:#D4AF37;margin:0;'>👤 Vállalkozói Profil & Díjszabás</h3></div>", unsafe_allow_html=True)
    p_ceg = st.text_input("Cégnév / Egyéni vállalkozó neve:", value=prof.get("cegnev", ""))
    p_tel = st.text_input("Telefonszám:", value=prof.get("telefon", ""))
    p_mail = st.text_input("E-mail cím:", value=prof.get("email", ""))
    p_szek = st.text_input("Székhely / Telephely:", value=prof.get("szekhely", ""))
    p_ado = st.text_input("Adószám:", value=prof.get("adoszam", ""))
    p_oradij = st.number_input("Alap rezsióradíj (Ft/óra):", min_value=0, value=int(prof.get("rezsioradij", 14500)), step=500)
    p_kiszall = st.number_input("Alap kiszállási díj (Ft):", min_value=0, value=int(prof.get("kiszallasi_dij", 12000)), step=500)
    if st.button("💾 PROFIL MENTÉSE & SZINKRONIZÁLÁSA", type="primary", use_container_width=True):

        prof.update({"cegnev": p_ceg.strip(), "telefon": p_tel.strip(), "email": p_mail.strip(), "szekhely": p_szek.strip(), "adoszam": p_ado.strip(), "rezsioradij": p_oradij, "kiszallasi_dij": p_kiszall, "beallitva": True})
        st.session_state["profil"] = prof
        km.profil_ment(sb, prof)
        st.success("✅ Vállalkozói profil mentve és szinkronizálva a PC-vel!")

else:
    _vissza_gomb()
    st.info(f"A kiválasztott modul ({st.session_state['aktiv_oldal']}) előkészítve — használd a Kezdőlap csempéit vagy a Szinkronizáció gombot!")
