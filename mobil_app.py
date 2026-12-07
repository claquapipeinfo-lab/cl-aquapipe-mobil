import os
import json
import base64
import urllib.request
import urllib.parse as _up
from datetime import datetime, date
import streamlit as st
import streamlit.components.v1 as components
import kozos_motor as km
import dokumentumok as dok

st.set_page_config(page_title="CL-AquaPipe Mobil", page_icon="logo.png" if os.path.exists("logo.png") else "📱", layout="centered")

_manifest = {"name": "CL-AquaPipe Mobil", "short_name": "CL-AquaPipe", "start_url": ".", "display": "standalone", "background_color": "#0B2545", "theme_color": "#0B2545"}
_m_b64 = base64.b64encode(json.dumps(_manifest).encode("utf-8")).decode("utf-8")

st.markdown(f"""
<link rel="manifest" href="data:application/manifest+json;base64,{_m_b64}">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="CL-AquaPipe">
<meta name="theme-color" content="#0B2545">
<style>
.stApp {{ background-color: #0B2545 !important; color: #FFFFFF !important; }}
div[data-testid="stToolbar"], footer, #MainMenu {{ display: none !important; }}
.stButton > button, .stDownloadButton > button {{
    background-color: #FFFFFF !important;
    color: #0B2545 !important;
    border: 2px solid #D4AF37 !important;
    border-radius: 12px !important;
    font-weight: 800 !important;
    min-height: 50px !important;
    font-size: 16px !important;
}}
.stButton > button[kind="primary"] {{
    background-color: #D4AF37 !important;
    color: #0B2545 !important;
}}
input, textarea, select {{ background-color: #FFFFFF !important; color: #0B2545 !important; font-weight: 600 !important; }}
label, label p, [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p {{ color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 700 !important; font-size: 15px !important; }}
input::placeholder, textarea::placeholder {{ color: #64748B !important; -webkit-text-fill-color: #64748B !important; }}
button[data-baseweb="tab"], button[data-baseweb="tab"] * {{
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    font-weight: 800 !important;
}}
div[data-baseweb="tab-list"] {{
    background-color: rgba(11, 37, 69, 0.95) !important;
    border-bottom: 2px solid #D4AF37 !important;
}}
.stApp p, .stApp span, .stApp label, .stApp small,
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *,
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *,
[data-testid="stMetricValue"], [data-testid="stMetricValue"] *,
div[data-testid="stRadio"] label, div[data-testid="stRadio"] label *,
div[data-testid="stCheckbox"] label, div[data-testid="stCheckbox"] label *,
div[data-testid="stExpander"] summary, div[data-testid="stExpander"] summary *,
button[data-baseweb="tab"], button[data-baseweb="tab"] * {{
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}}
div[data-testid="stRadio"] > div[role="radiogroup"] > label {{
    background-color: rgba(11, 37, 69, 0.92) !important;
    border: 2px solid #D4AF37 !important;
    border-radius: 10px !important;
    padding: 6px 14px !important;
    margin-right: 8px !important;
}}
button[data-baseweb="tab"] {{
    background-color: rgba(11, 37, 69, 0.92) !important;
    border: 1.5px solid #D4AF37 !important;
    border-radius: 8px 8px 0 0 !important;
    padding: 8px 12px !important;
    margin-right: 3px !important;
}}
div[data-testid="stExpander"] details > summary {{
    background-color: rgba(11, 37, 69, 0.92) !important;
    border: 1.5px solid #D4AF37 !important;
    border-radius: 10px !important;
}}
input, textarea, select,
.stButton > button, .stButton > button *,
.stDownloadButton > button, .stDownloadButton > button *,
div[data-baseweb="select"] > div, div[data-baseweb="select"] input,
div[data-baseweb="base-input"] input, div[data-baseweb="base-input"] textarea {{
    color: #0B2545 !important;
    -webkit-text-fill-color: #0B2545 !important;
}}
</style>
""", unsafe_allow_html=True)

sb = km.get_sb()
profil = km.profil_betolt(sb)

if "mob_kosar" not in st.session_state:
    st.session_state["mob_kosar"] = []

st.markdown(f"<div style='text-align:center;padding:8px;border-bottom:2px solid #D4AF37;margin-bottom:12px;'><h2 style='color:#D4AF37;margin:0;'>📱 {profil.get('cegnev', 'CL-AquaPipe')}</h2><div style='color:#FFFFFF;font-size:13px;'>Helyszíni Terepi Mobil Központ (PC ↔ Mobil Élő Szinkron)</div></div>", unsafe_allow_html=True)

if st.button("🔄 Szinkronizálás a PC Központtal", use_container_width=True):
    for f in ["vallalkozoi_profil.json", "dokumentum_csomagok.json", "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json"]:
        if os.path.exists(f):
            os.remove(f)
    st.rerun()

m1, m2, m3, m4, m5, m6 = st.tabs(["🚨 Gyors Munka", "📦 Raktár", "📸 Fotók", "📂 Dossziék", "📅 Naptár", "🗺️ Ügyfelek"])
with m1:
    ugyfelek = km.ugyfelek_betolt(sb)
    raktar = km.raktar_betolt(sb)
    u_op = ["-- Új / Alkalmi ügyfél --"] + [f"{u.get('nev', '')} ({u.get('cim', '')})" for u in ugyfelek]
    val_u = st.selectbox("Ügyfél betöltése Törzsadatbázisból:", u_op)
    kiv_u = ugyfelek[u_op.index(val_u) - 1] if val_u != "-- Új / Alkalmi ügyfél --" else {}

    u_nev = st.text_input("Ügyfél neve *:", value=kiv_u.get("nev", ""), placeholder="Teljes név vagy cégnév")
    u_irsz = st.text_input("Irányítószám:", value=kiv_u.get("irsz", ""), placeholder="pl. 6500")
    u_varos = st.text_input("Város:", value=kiv_u.get("varos", ""), placeholder="pl. Baja")
    u_utca = st.text_input("Utca, házszám:", value=kiv_u.get("utca", ""), placeholder="Utca, házszám")
    u_tel = st.text_input("Telefonszám:", value=kiv_u.get("telefon") or kiv_u.get("tel", ""), placeholder="+36 ...")
    u_mail = st.text_input("E-mail cím:", value=kiv_u.get("email", ""), placeholder="nev@email.hu")

    kat = st.selectbox("Dokumentum / Munka kategória:", ["SOS (Hibaelhárítási Munkalap)", "PROJEKT (Helyszíni Munkalap)", "AJÁNLAT (Helyszíni Árajánlat)"])
    if kat.startswith("SOS"):
        dok_cim, kat_kod = "SOS Hibaelhárítási & Kármentési Munkalap", "SOS"
    elif kat.startswith("AJÁNLAT"):
        dok_cim, kat_kod = "Helyszíni Tételes Árajánlat", "PROJEKT"
    else:
        dok_cim, kat_kod = "Helyszíni Munkalap", "PROJEKT"

    with st.expander("⚡ Beépített Gyorsszerviz-díjkalkulátor"):
        gsz_kisz = st.number_input("Kiszállási díj (Ft):", min_value=0, value=12000, step=1000)
        gsz_ora_dij = st.number_input("Munkaóradíj (Ft/óra):", min_value=0, value=14000, step=1000)
        gsz_ora = st.number_input("Munkaidő (óra):", min_value=0.5, value=1.0, step=0.5)
        gsz_felar = st.selectbox("Sürgősségi / hétvégi felár:", [0, 25, 50, 100], format_func=lambda x: f"+{x}%" if x > 0 else "0% (Normál)")
        gsz_veg = int(round((gsz_kisz + gsz_ora_dij * gsz_ora) * (1 + gsz_felar / 100.0)))
        st.info(f"Kalkulált díj: **{gsz_veg:,} Ft**".replace(",", " "))
        if st.button("➕ Kalkulált díj hozzáadása a tételekhez", use_container_width=True):
            st.session_state["mob_kosar"].append({"Típus": "Munkadíj", "Megnevezés": f"Gyorsszerviz díj ({gsz_ora} óra + kiszállás, +{gsz_felar}%)", "Mennyiség": 1, "Egység": "db", "Egységár": gsz_veg, "Összesen": gsz_veg, "rak_idx": -1})
            st.rerun()

    st.markdown("**🧾 Tételek összeállítása (több tételes munkalap / árajánlat):**")
    t_mod = st.radio("Forrás:", ["📦 Szervizautó készletből", "✍️ Egyedi anyag / munkadíj"], horizontal=True)
    if t_mod == "📦 Szervizautó készletből" and raktar:
        r_op = [f"{r.get('nev', '')} (Készlet: {r.get('mennyiseg', 0)} {r.get('egyseg', 'db')} | {r.get('eladasi_ar', 0)} Ft)" for r in raktar]
        val_r = st.selectbox("Alkatrész:", r_op)
        r_i = r_op.index(val_r)
        kiv_r = raktar[r_i]
        rm = st.number_input("Felhasznált mennyiség:", min_value=0.5, value=1.0, step=0.5, key="m1_rm")
        ra = st.number_input("Egységár (Ft):", min_value=0, value=int(kiv_r.get("eladasi_ar", 0)), step=500, key="m1_ra")
        if st.button("➕ Alkatrész hozzáadása", use_container_width=True):
            st.session_state["mob_kosar"].append({"Típus": "Anyag", "Megnevezés": kiv_r.get("nev", ""), "Mennyiség": rm, "Egység": kiv_r.get("egyseg", "db"), "Egységár": int(ra), "Összesen": int(round(rm * ra)), "rak_idx": r_i})
            st.rerun()
    else:
        et = st.selectbox("Tétel típusa:", ["Munkadíj", "Anyag"], key="m1_et")
        en = st.text_input("Tétel megnevezése:", placeholder="Pl. Csőtörés elhárítás / Press idom", key="m1_en")
        em = st.number_input("Mennyiség:", min_value=0.5, value=1.0, step=0.5, key="m1_em")
        ee = st.text_input("Egység:", value="db", key="m1_ee")
        ea = st.number_input("Egységár (Ft):", min_value=0, value=15000, step=1000, key="m1_ea")
        if st.button("➕ Tétel hozzáadása", use_container_width=True) and en.strip():
            st.session_state["mob_kosar"].append({"Típus": et, "Megnevezés": en.strip(), "Mennyiség": em, "Egység": ee.strip() or "db", "Egységár": int(ea), "Összesen": int(round(em * ea)), "rak_idx": -1})
            st.rerun()

    for idx_k, tk in enumerate(st.session_state["mob_kosar"]):
        c_k1, c_k2 = st.columns([5, 1])
        c_k1.info(f"**{idx_k+1}. [{tk['Típus']}] {tk['Megnevezés']}** — {tk['Mennyiség']} {tk['Egység']} × {tk['Egységár']:,} Ft = **{tk['Összesen']:,} Ft**".replace(",", " "))
        if c_k2.button("🗑️", key=f"del_k_{idx_k}"):
            st.session_state["mob_kosar"].pop(idx_k)
            st.rerun()

    munka_leiras = st.text_area("Elvégzett munka / hiba leírása *:", placeholder="Pl. Sürgős csőtörés elhárítás és nyomáspróba")
    levon_rak = st.checkbox("📦 Felhasznált alkatrészek automatikus levonása a szervizautó készletéből", value=True)
    st.markdown("**✍️ Megrendelő helyszíni aláírása (ujjal rajzolható):**")
    components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:6px;'><canvas id='m_pad' width='400' height='130' style='width:100%;height:130px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('m_pad').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='M_AL'){t[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));t[i].dispatchEvent(new Event('change',{bubbles:true}));t[i].blur();break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll('button');for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes('Aláírás rögzítése')){bs[j].click();break;}},250);\" style='width:100%;padding:9px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;'>✍️ Aláírás rögzítése</button></div><script>var c=document.getElementById('m_pad'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=190)
    st.button("📥 Aláírás rögzítése a PDF-re", key="m_al_btn")
    m_al_b64 = st.text_area("M_AL", height=1, label_visibility="collapsed")
    if m_al_b64 and m_al_b64.startswith("data:image/png;base64,") and st.session_state.get("m_utolso_al") != m_al_b64:
        open("ugyfel_alairas_akt.png", "wb").write(base64.b64decode(m_al_b64.split(",")[1]))
        st.session_state["m_utolso_al"] = m_al_b64
        st.rerun()
    if os.path.exists("ugyfel_alairas_akt.png"):
        st.success("✅ Megrendelő aláírása rögzítve!")

    if st.button("💾 MENTÉS A KÖZÖS FELHŐBE & PDF KÉSZÍTÉS", type="primary", use_container_width=True):
        if not u_nev.strip() or not munka_leiras.strip():
            st.error("⚠️ Add meg az ügyfél nevét és a munka leírását!")
        else:
            ssz = km.uj_csomag_sorszam(sb, kat_kod)
            ma_str = datetime.now().strftime("%Y.%m.%d.")
            teljes_cim = f"{u_irsz.strip()} {u_varos.strip()}, {u_utca.strip()}".strip(", ")
            u_adat = {"nev": u_nev.strip(), "irsz": u_irsz.strip(), "varos": u_varos.strip(), "utca": u_utca.strip(), "cim": teljes_cim, "tel": u_tel.strip(), "telefon": u_tel.strip(), "email": u_mail.strip(), "adoszam": kiv_u.get("adoszam", "")}
            tetelek = st.session_state["mob_kosar"] if st.session_state["mob_kosar"] else [{"Típus": "Munkadíj", "Megnevezés": munka_leiras.strip(), "Mennyiség": 1, "Egység": "db", "Egységár": 0, "Összesen": 0}]
            veg = sum(int(x.get("Összesen", 0)) for x in tetelek)

            if levon_rak and st.session_state["mob_kosar"]:
                rak_friss = km.raktar_betolt(sb)
                for tk in st.session_state["mob_kosar"]:
                    ri = tk.get("rak_idx", -1)
                    if 0 <= ri < len(rak_friss):
                        rak_friss[ri]["mennyiseg"] = max(0.0, float(rak_friss[ri].get("mennyiseg", 0)) - float(tk.get("Mennyiség", 0)))
                km.raktar_ment(sb, rak_friss)

            prof_snap = json.loads(json.dumps(profil))
            cs_adat = {
                "dok_cim": dok_cim, "sorszam": ssz, "datum": ma_str,
                "hivatkozas_fejlec": "Helyszíni mobil rögzítés", "labjegyzet": "",
                "profil_pillanatkep": prof_snap, "szakma_blokk": km.profil_szoveges_blokk(prof_snap),
                "ugyfel_nev": u_adat["nev"], "ugyfel_cim": teljes_cim,
                "ugyfel_tel": u_adat["tel"], "ugyfel_email": u_adat["email"], "ugyfel_adoszam": u_adat["adoszam"],
                "fizetes": "Készpénz", "tetelek": tetelek, "vegosszeg": f"{veg:,}".replace(",", " "),
                "torzs_szoveg": f"HELYSZÍNI MŰSZAKI LEÍRÁS:\n{munka_leiras.strip()}",
                "ugyfel_alairas": "ugyfel_alairas_akt.png" if os.path.exists("ugyfel_alairas_akt.png") else "",
                "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
            }
            pdf_b = dok.general_hivatalos_dokumentum(cs_adat).getvalue()
            pdf_nev = f"{ssz}_{km.biztonsagos_nev(dok_cim)}.pdf"
            f_ut = f"csomagok/{ssz}/{pdf_nev}"
            sb.storage.from_(km.BUCKET_NEV).upload(f_ut, pdf_b, {"content-type": "application/pdf", "x-upsert": "true"})
            km.csomag_hozzaad_vagy_frissit(sb, {
                "sorszam": ssz, "kategoria": kat_kod, "dok_tipus": dok_cim, "datum": ma_str,
                "statusz": "AKTÍV", "javito_forras": "", "ugyfel": u_adat, "vegosszeg": veg,
                "profil_pillanatkep": prof_snap,
                "dokumentumok": [{"cim": dok_cim, "fajlnev": pdf_nev, "utvonal": f_ut, "datum": ma_str}],
                "fotok_elotte": [], "fotok_kozben": [], "fotok_utana": []
            })
            st.session_state["mob_kosar"] = []
            st.success(f"✅ Mentve a közös felhőbe! ({ssz})")
            st.download_button("⬇️ PDF megnyitása / letöltése", data=pdf_b, file_name=pdf_nev, mime="application/pdf", use_container_width=True)

with m2:
    st.subheader("📦 Szervizautó Raktárkészlet")
    rak_lista = km.raktar_betolt(sb)
    for idx_r, rk in enumerate(rak_lista):
        m_akt = float(rk.get("mennyiseg", 0))
        m_min = float(rk.get("min_keszlet", 2))
        jelzo = "🔴" if m_akt <= m_min else "🟢"
        with st.expander(f"{jelzo} {rk.get('nev', '')} — {m_akt} {rk.get('egyseg', 'db')}"):
            uj_m = st.number_input("Aktuális készlet:", min_value=0.0, value=m_akt, step=1.0, key=f"rk_m_{idx_r}")
            if st.button("💾 Készlet frissítése", key=f"rk_s_{idx_r}", use_container_width=True):
                rak_lista[idx_r]["mennyiseg"] = uj_m
                km.raktar_ment(sb, rak_lista)
                st.success("✅ Készlet frissítve a felhőben!")
                st.rerun()
with m3:
    csomagok = km.csomagok_betolt(sb)
    if not csomagok:
        st.info("Előbb hozz létre egy munkalapot vagy projektet!")
    else:
        val_p = st.selectbox("1. Csomag kiválasztása:", [f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')}" for c in csomagok])
        kiv_c = csomagok[[f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')}" for c in csomagok].index(val_p)]
        faza_map = {"Előtte állapot (Munkakezdés előtt)": ("fotok_elotte", "elotte"), "Közben (Munkavégzés / feltárás közben)": ("fotok_kozben", "kozben"), "Utána (Elkészült, átadott állapot)": ("fotok_utana", "utana")}
        val_faza = st.selectbox("2. Melyik mappába kerüljenek a képek?", list(faza_map.keys()))
        kulcs_nev, mappa_nev = faza_map[val_faza]
        fotok = st.file_uploader("3. Fotó készítése kamerával vagy galériából:", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
        if fotok and st.button("📤 FOTÓK MENTÉSE A KIJELÖLT MAPPÁBA", type="primary", use_container_width=True):
            foto_pdf_lista = []
            for idx, uf in enumerate(fotok):
                opt_b, _ = km.kep_optimalizal(uf.getvalue())
                f_nev = f"{mappa_nev}_{datetime.now().strftime('%H%M%S')}_{idx+1}.jpg"
                f_ut = f"csomagok/{kiv_c['sorszam']}/{mappa_nev}/{f_nev}"
                sb.storage.from_(km.BUCKET_NEV).upload(f_ut, opt_b, {"content-type": "image/jpeg", "x-upsert": "true"})
                kiv_c.setdefault(kulcs_nev, []).append({"nev": f_nev, "utvonal": f_ut})
                foto_pdf_lista.append({"nev": f"{val_faza} - {idx+1}. kép", "bytes": opt_b})
            fpdf_b = dok.general_fotodokumentacio_pdf({"sorszam": kiv_c["sorszam"], "datum": datetime.now().strftime("%Y.%m.%d."), "ugyfel_nev": kiv_c.get("ugyfel", {}).get("nev", ""), "ugyfel_cim": kiv_c.get("ugyfel", {}).get("cim", "")}, foto_pdf_lista, val_faza.upper()).getvalue()
            fpdf_nev = f"{kiv_c['sorszam']}_Foto_{mappa_nev}.pdf"
            fpdf_ut = f"csomagok/{kiv_c['sorszam']}/{fpdf_nev}"
            sb.storage.from_(km.BUCKET_NEV).upload(fpdf_ut, fpdf_b, {"content-type": "application/pdf", "x-upsert": "true"})
            kiv_c.setdefault("dokumentumok", []).append({"cim": f"Fotódokumentáció ({mappa_nev})", "fajlnev": fpdf_nev, "utvonal": fpdf_ut, "datum": datetime.now().strftime("%Y.%m.%d.")})
            km.csomag_hozzaad_vagy_frissit(sb, kiv_c)
            st.success(f"✅ {len(fotok)} db fotó + Fotódokumentációs PDF elmentve a felhőbe!")
with m4:
    st.subheader("📂 Dossziék & Kiegészítő Iratok")
    cs_all = km.csomagok_betolt(sb)
    if not cs_all:
        st.info("Még nincs mentett dokumentumcsomag.")
    else:
        keres_d = st.text_input("🔍 Keresés név vagy sorszám alapján:", placeholder="Pl. SOS-2026 vagy Kovács")
        szurt_cs = [c for c in cs_all if keres_d.lower() in f"{c.get('sorszam','')} {c.get('ugyfel',{}).get('nev','')}".lower()] if keres_d.strip() else cs_all[:20]

        with st.expander("➕ Kiegészítő irat kiállítása és aláírása meglévő dossziéhoz"):
            cel_op = [f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')}" for c in szurt_cs]
            val_cel = st.selectbox("Válassz dossziét:", cel_op, key="kieg_cel")
            cel_cs = szurt_cs[cel_op.index(val_cel)]
            kieg_tipus = st.selectbox("Kiegészítő irat típusa:", [
                "Pótmunka-megrendelő",
                "MSZ EN 806-4 Nyomáspróba-jegyzőkönyv",
                "Műszaki átadás-átvételi jegyzőkönyv"
            ])
            kieg_szoveg = st.text_area("Jegyzőkönyv műszaki tartalma / eredménye:", value="A rendszer 10 bar próbanyomással 30 percen át nyomásesés és szivárgás nélkül vizsgázott." if "Nyomáspróba" in kieg_tipus else "A megrendelt munkák hibátlanul elkészültek, a munkaterület tisztán átadásra került.")
            if st.button("📄 Kiegészítő PDF kiállítása (rögzített aláírással)", type="primary", use_container_width=True):
                ma_str = datetime.now().strftime("%Y.%m.%d.")
                u_c = cel_cs.get("ugyfel", {})
                p_c = cel_cs.get("profil_pillanatkep") or profil
                k_adat = {
                    "dok_cim": kieg_tipus, "sorszam": cel_cs["sorszam"], "datum": ma_str,
                    "hivatkozas_fejlec": f"Kapcsolódó fődokumentum: {cel_cs['sorszam']}",
                    "profil_pillanatkep": p_c, "szakma_blokk": km.profil_szoveges_blokk(p_c),
                    "ugyfel_nev": u_c.get("nev", ""), "ugyfel_cim": u_c.get("cim", ""),
                    "ugyfel_tel": u_c.get("tel", ""), "ugyfel_email": u_c.get("email", ""),
                    "torzs_szoveg": kieg_szoveg,
                    "ugyfel_alairas": "ugyfel_alairas_akt.png" if os.path.exists("ugyfel_alairas_akt.png") else "",
                    "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else ""
                }
                kpdf_b = dok.general_hivatalos_dokumentum(k_adat).getvalue()
                kpdf_nev = f"{cel_cs['sorszam']}_{km.biztonsagos_nev(kieg_tipus)}.pdf"
                kpdf_ut = f"csomagok/{cel_cs['sorszam']}/{kpdf_nev}"
                sb.storage.from_(km.BUCKET_NEV).upload(kpdf_ut, kpdf_b, {"content-type": "application/pdf", "x-upsert": "true"})
                cel_cs.setdefault("dokumentumok", []).append({"cim": kieg_tipus, "fajlnev": kpdf_nev, "utvonal": kpdf_ut, "datum": ma_str})
                km.csomag_hozzaad_vagy_frissit(sb, cel_cs)
                st.success(f"✅ {kieg_tipus} csatolva a dossziéhoz!")
                st.download_button("⬇️ Kiegészítő PDF letöltése", data=kpdf_b, file_name=kpdf_nev, mime="application/pdf", use_container_width=True)

        for cs in szurt_cs:
            ssz = cs.get("sorszam", "")
            u_n = cs.get("ugyfel", {}).get("nev", "")
            with st.expander(f"{'🚨' if cs.get('kategoria')=='SOS' else '📁'} {ssz} — {u_n} ({cs.get('datum', '')})"):
                for dk in cs.get("dokumentumok", []):
                    if st.button(f"📄 Letöltés: {dk.get('fajlnev')}", key=f"mob_dl_{ssz}_{dk.get('fajlnev')}", use_container_width=True):
                        pb = sb.storage.from_(km.BUCKET_NEV).download(dk["utvonal"])
                        st.download_button("⬇️ Kattints a PDF megnyitásához", data=pb, file_name=dk["fajlnev"], mime="application/pdf", key=f"mob_dlb_{ssz}_{dk.get('fajlnev')}", use_container_width=True)
with m5:
    naptar = km.naptar_betolt(sb)
    ma_str = str(date.today())
    st.subheader(f"📅 Mai és közelgő munkák ({ma_str})")
    aktivak = [x for x in sorted(naptar, key=lambda k: k.get("datum", "")) if x.get("datum", "") >= ma_str]
    if not aktivak:
        st.info("🟢 Nincs rögzített közelgő feladat.")
    for ev in aktivak[:12]:
        st.info(f"**{ev.get('datum')} | {ev.get('idosav')}** — **{ev.get('ugyfel')}**: {ev.get('feladat')} ({ev.get('statusz', 'Tervezett')})")
        _t_int = km.tel_nemzetkozi(ev.get("telefon", ""))
        _nav_ev = f"https://google.com{_up.quote(ev.get('cim', ev.get('feladat', '')))}&travelmode=driving"
        if _t_int:
            _szov = km.ertesito_szoveg("indulas", ev.get("ugyfel", ""), ev.get("cim", ""), ev.get("idosav", ""), profil.get("cegnev", "CL-AquaPipe"), profil.get("telefon", "+36 30 657 5044"))
            _wa = f"https://wa.me{_t_int}?text={_up.quote(_szov)}"
            _sms = f"sms:+{_t_int}?body={_up.quote(_szov)}"
            st.markdown(f"<div style='display:flex;gap:6px;margin-bottom:10px;'><a href='{_wa}' target='_blank' style='flex:1;text-align:center;background:#25D366;color:#FFFFFF;padding:10px;border-radius:10px;font-weight:800;text-decoration:none;'>💬 WhatsApp</a><a href='{_sms}' target='_blank' style='flex:1;text-align:center;background:#D4AF37;color:#0B2545;padding:10px;border-radius:10px;font-weight:800;text-decoration:none;'>✉️ SMS</a><a href='{_nav_ev}' target='_blank' style='flex:1;text-align:center;background:#1E88E5;color:#FFFFFF;padding:10px;border-radius:10px;font-weight:800;text-decoration:none;'>🗺️ Útvonal</a></div>", unsafe_allow_html=True)

    st.markdown("---")
    with st.expander("🔔 Lezárt képernyős sürgősségi riasztás beállítása (ntfy.sh)"):
        st.markdown("1. Telepítsd a telefonodra az ingyenes **ntfy** appot.\n2. Iratkozz fel az alábbi csatornára, és lezárt képernyőn is azonnal csörögni fog új SOS megrendeléskor!")
        ntfy_csatorna = st.text_input("Saját riasztási csatorna neve:", value=profil.get("ntfy_csatorna", "cl_aquapipe_sos_riasztas"))
        if st.button("📲 Teszt riasztás küldése a telefonra", use_container_width=True):
            try:
                req = urllib.request.Request(f"https://ntfy.sh{ntfy_csatorna.strip()}", data="🚨 ÚJ SOS RENDELÉS ÉRKEZETT! Nyisd meg a CL-AquaPipe Mobil appot az azonnali válaszadáshoz és útvonaltervezéshez!".encode("utf-8"), headers={"Title": "CL-AquaPipe SOS Riasztas", "Priority": "urgent", "Tags": "rotating_light"})
                urllib.request.urlopen(req, timeout=5)
                st.success("✅ Teszt riasztás elküldve!")
            except Exception as ex:
                st.error(f"Hiba: {ex}")

    st.markdown("**➕ Gyors időpont rögzítése telefonról:**")
    uj_d = str(st.date_input("Dátum:", value=date.today(), key="mob_cal_d"))
    uj_ido = st.selectbox("Idősáv:", [f"{h:02d}:00–{h+1:02d}:00" if h < 23 else "23:00–24:00" for h in range(24)], index=8, key="mob_cal_ido")
    uj_u = st.text_input("Ügyfél neve:", key="mob_cal_u")
    uj_f = st.text_input("Feladat / Helyszín:", key="mob_cal_f")
    if st.button("💾 MENTÉS A NAPTÁRBA", type="primary", use_container_width=True, key="mob_cal_save") and (uj_u.strip() or uj_f.strip()):
        naptar.append({"id": datetime.now().strftime("%Y%m%d%H%M%S"), "datum": uj_d, "idosav": uj_ido, "ugyfel": uj_u.strip() or "Ügyfél", "feladat": uj_f.strip(), "statusz": "Tervezett", "zarolt": False})
        km.naptar_ment(sb, naptar)
        st.success("✅ Elmentve a közös naptárba!")
        st.rerun()

with m6:
    st.subheader("👥 Ügyfélhívó & Google Térkép Navigáció")
    for u in km.ugyfelek_betolt(sb):
        tel = u.get("telefon") or u.get("tel", "")
        cim = u.get("cim", "")
        nav_url = f"https://google.com{_up.quote(cim)}&travelmode=driving"
        _u_int = km.tel_nemzetkozi(tel)
        _u_msg = km.ertesito_szoveg("indulas", u.get("nev", ""), cim, "egyeztetés szerint", profil.get("cegnev", "CL-AquaPipe"), profil.get("telefon", "+36 30 657 5044"))
        _u_wa = f"https://wa.me{_u_int}?text={_up.quote(_u_msg)}" if _u_int else "#"
        _u_sms = f"sms:+{_u_int}?body={_up.quote(_u_msg)}" if _u_int else "#"
        st.markdown(f"<div style='background:#FFFFFF;color:#0B2545;border:2px solid #D4AF37;border-radius:10px;padding:10px;margin-bottom:8px;'><b>{u.get('nev')}</b><br>📍 {cim}<br>📞 <a href='tel:{tel}' style='color:#0B2545;font-weight:800;'>{tel}</a> &nbsp;|&nbsp; 🗺️ <a href='{nav_url}' target='_blank' style='color:#B8860B;font-weight:800;'>Google Maps Útvonal</a><br><div style='display:flex;gap:8px;margin-top:8px;'><a href='{_u_wa}' target='_blank' style='flex:1;text-align:center;background:#25D366;color:#FFFFFF;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>💬 WhatsApp értesítő</a><a href='{_u_sms}' target='_blank' style='flex:1;text-align:center;background:#0B2545;color:#D4AF37;padding:8px;border-radius:8px;font-weight:800;text-decoration:none;'>✉️ SMS értesítő</a></div></div>", unsafe_allow_html=True)
