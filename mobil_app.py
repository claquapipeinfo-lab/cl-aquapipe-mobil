import streamlit as st
import pandas as pd
import os
import re
import base64
import importlib
from datetime import datetime
import streamlit.components.v1 as components
from supabase import create_client

st.set_page_config(
    page_title="CL-AquaPipe Mobil",
    page_icon="🔧",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# --- 1. AZONNAL INDULÓ PRIVÁT PIN-KÓDOS BELÉPÉS ---
APP_PIN = "2026"
if "belepve" not in st.session_state:
    st.session_state.belepve = False

if not st.session_state.belepve:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#0B2545,#163A66);padding:22px 16px;border-radius:14px;border:2px solid #D4AF37;text-align:center;color:white;margin-bottom:14px;">
        <h2 style="color:#D4AF37;margin:0;">🔧 CL-AquaPipe Rendszer</h2>
        <p style="color:#CBD5E1;font-size:13px;margin:6px 0 0 0;">Víz-, Gáz- és Fűtéstechnika • Privát Mobil Hozzáférés</p>
    </div>
    """, unsafe_allow_html=True)
    pin_in = st.text_input("Add meg a belépési PIN-kódot:", type="password")
    if st.button("🔓 Belépés a rendszerbe", type="primary", use_container_width=True):
        if pin_in == APP_PIN:
            st.session_state.belepve = True
            st.rerun()
        else:
            st.error("Hibás PIN-kód!")
    st.stop()

SUPABASE_URL = "https://" + "wveiouzslaqeihyhkcaw.supabase.co"
SUPABASE_KEY = "sb_publishable_yjYJuPNcPYrH2_bYJpheOg_71U67WKZ"
BUCKET_NEV = "cl-aquapipe-fajlok"

def get_sb():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

sb = get_sb()

st.markdown("""
<style>
    .block-container { padding-top: 0.7rem; padding-bottom: 3rem; max-width: 720px; }
    button[kind="primary"], button[kind="secondary"] {
        min-height: 48px !important;
        font-size: 16px !important;
        border-radius: 10px !important;
    }
    input, select, textarea { font-size: 16px !important; }
    .mobil-fejlec {
        background: linear-gradient(135deg, #0B2545 0%, #163A66 100%);
        padding: 12px 14px;
        border-radius: 12px;
        border-bottom: 3px solid #D4AF37;
        color: white;
        margin-bottom: 10px;
        text-align: center;
    }
    .mobil-fejlec h3 { margin: 0; color: #D4AF37; font-size: 19px; }
    .mobil-fejlec p { margin: 3px 0 0 0; font-size: 12px; color: #CBD5E1; }
</style>
<div class="mobil-fejlec">
    <h3>🔧 CL-AquaPipe Mobil & Tablet</h3>
    <p>Élő Felhő Szinkron • Helyszíni Ajánlat • Jegyzőkönyvek • Aláírás</p>
</div>
""", unsafe_allow_html=True)

# --- MINDEN OLDALON LÁTHATÓ ZÖLD PIPÁS FRISSÍTÉS GOMB ---
if st.button("🔄 Azonnali szinkronizálás & frissítés a felhőből", type="primary", use_container_width=True):
    st.session_state["mobil_szinkron_ok"] = f"✅ Felhő adatok sikeresen frissítve! ({datetime.now().strftime('%H:%M:%S')})"
    st.rerun()

if "mobil_szinkron_ok" in st.session_state:
    st.success(st.session_state.pop("mobil_szinkron_ok"))

MUNKA_FAJL = "sajat_munkadijak.csv"
ANYAG_FAJL = "anyaglista.csv"
os.makedirs("PDF_Ajanlatok", exist_ok=True)
os.makedirs("helyszini_fotok", exist_ok=True)

if "m_kosar" not in st.session_state:
    st.session_state.m_kosar = []

menu = st.radio(
    "Menü:",
    ["👤 Ügyfél", "🧮 Ajánlat", "📑 Dokumentum", "✍️ Aláírás", "📸 Kamera", "📅 Naptár"],
    horizontal=True,
    label_visibility="collapsed"
)

if "m_ugyfel" not in st.session_state:
    st.session_state.m_ugyfel = {"nev": "", "cim": "", "tel": "", "email": ""}

def szam_tisztit(ertek):
    s = re.sub(r"[^\d]", "", str(ertek or "0"))
    return int(s) if s else 0

# 1. ÜGYFÉL ADATOK
if menu == "👤 Ügyfél":
    st.subheader("👤 Ügyféltörzs (Élő Felhő)")
    try:
        felho_u = sb.table("ugyfelek").select("*").order("nev").execute().data or []
    except Exception as e:
        st.error(f"Lekérdezési hiba: {e}")
        felho_u = []

    if felho_u:
        u_lista = ["+ Új ügyfél megadása"] + [f"{r['nev']} ({r.get('cim', '')})" for r in felho_u]
        val_u = st.selectbox("Válassz ügyfelet a közös adatbázisból:", u_lista)
        if val_u != "+ Új ügyfél megadása":
            sor_u = next(r for r in felho_u if f"{r['nev']} ({r.get('cim', '')})" == val_u)
            st.session_state.m_ugyfel = {
                "nev": sor_u.get("nev", ""),
                "cim": sor_u.get("cim", ""),
                "tel": sor_u.get("telefon", ""),
                "email": sor_u.get("email", "")
            }

    u_nev = st.text_input("Ügyfél neve / Cégnév:", value=st.session_state.m_ugyfel["nev"], placeholder="Pl. Kovács János")
    u_cim = st.text_input("Helyszín (Irsz., Település, Utca):", value=st.session_state.m_ugyfel["cim"], placeholder="2890 Tata, Fő u. 12.")
    u_tel = st.text_input("Telefonszám:", value=st.session_state.m_ugyfel["tel"], placeholder="+36 30 ...")
    u_email = st.text_input("E-mail cím:", value=st.session_state.m_ugyfel["email"], placeholder="ugyfel@email.hu")
    st.session_state.m_ugyfel = {"nev": u_nev, "cim": u_cim, "tel": u_tel, "email": u_email}

    if st.button("☁️ Mentés a közös felhőbe (PC-n azonnal látszik)", type="primary", use_container_width=True):
        if u_nev.strip():
            try:
                sb.table("ugyfelek").insert({
                    "nev": u_nev.strip(),
                    "cim": u_cim.strip(),
                    "telefon": u_tel.strip(),
                    "email": u_email.strip(),
                    "ingatlan": "Családi ház",
                    "megjegyzes": "Mobilról rögzítve",
                    "letrehozva": datetime.now().strftime("%Y.%m.%d.")
                }).execute()
                st.session_state["mobil_szinkron_ok"] = f"✅ '{u_nev.strip()}' elmentve a közös felhőbe!"
                st.rerun()
            except Exception as e:
                st.error(f"Felhő mentési hiba: {e}")
# 2. HELYSZÍNI ÁRAJÁNLAT + KÜLÖN MENTÉS A FELHŐBE
elif menu == "🧮 Ajánlat":
    st.subheader(f"🧮 Helyszíni Árajánlat ({st.session_state.m_ugyfel['nev'] or 'Ügyfél'})")
    if os.path.exists(MUNKA_FAJL):
        df_m = pd.read_csv(MUNKA_FAJL, sep=";", encoding="utf-8-sig")
        kat = st.selectbox("Munkadíj kategória:", ["Összes"] + sorted(df_m["Kategoria"].dropna().unique().tolist()))
        sz_m = df_m if kat == "Összes" else df_m[df_m["Kategoria"] == kat]
        tetel_nev = st.selectbox("Szolgáltatás:", sz_m["Megnevezes"].tolist())
        sor = sz_m[sz_m["Megnevezes"] == tetel_nev].iloc[0]
        tol, ig, egys = szam_tisztit(sor["Tol"]), szam_tisztit(sor["Ig"]), str(sor["Egyseg"])
        if ig > tol:
            ar = st.slider(f"Egységár ({tol:,} – {ig:,} HUF / {egys}):", tol, ig, tol, step=500)
        else:
            ar = st.number_input(f"Egységár (HUF / {egys}):", min_value=0, value=tol, step=500)
        menny = st.number_input(f"Mennyiség ({egys}):", min_value=1, value=1)
        if st.button("➕ Munkadíj kosárba", type="primary", use_container_width=True):
            st.session_state.m_kosar.append({
                "Típus": "Munkadíj",
                "Megnevezés": f"{tetel_nev} ({egys})",
                "Mennyiség": menny,
                "Egységár (Bruttó)": ar,
                "Összesen (Bruttó)": ar * menny
            })
            st.success("✅ Hozzáadva!")

    with st.expander("📦 Anyag hozzáadása a készletből"):
        if os.path.exists(ANYAG_FAJL):
            df_a = pd.read_csv(ANYAG_FAJL, sep=";", encoding="utf-8-sig")
            nev_col = next((c for c in df_a.columns if "nev" in c.lower() or "megnevez" in c.lower()), df_a.columns[0])
            ar_col = next((c for c in df_a.columns if "ar" in c.lower() or "ár" in c.lower()), df_a.columns[-1])
            keres = st.text_input("Anyag keresése (pl. könyök, cső, bojler):")
            sz_a = df_a[df_a[nev_col].astype(str).str.lower().str.contains(keres.lower(), na=False)] if keres else df_a.head(50)
            if not sz_a.empty:
                a_op = {}
                for _, r in sz_a.head(80).iterrows():
                    val_ar = szam_tisztit(r[ar_col])
                    a_op[f"{r[nev_col]} — {val_ar:,} HUF"] = (str(r[nev_col]), val_ar)
                val_a = st.selectbox("Termék:", list(a_op.keys()))
                a_menny = st.number_input("Anyag mennyiség:", min_value=1, value=1)
                if st.button("➕ Anyag kosárba", use_container_width=True):
                    any_nev, egys_a = a_op[val_a]
                    st.session_state.m_kosar.append({
                        "Típus": "Anyag",
                        "Megnevezés": any_nev,
                        "Mennyiség": a_menny,
                        "Egységár (Bruttó)": egys_a,
                        "Összesen (Bruttó)": egys_a * a_menny
                    })
                    st.success("✅ Anyag hozzáadva!")

    if st.session_state.m_kosar:
        st.divider()
        veg = sum(x["Összesen (Bruttó)"] for x in st.session_state.m_kosar)
        st.metric("MINDÖSSZESEN (Bruttó / AAM)", f"{veg:,} HUF".replace(",", " "))
        for i, item in enumerate(st.session_state.m_kosar):
            c1, c2 = st.columns([4, 1])
            c1.write(f"**{i+1}.** {item['Megnevezés']} ({item['Mennyiség']} db) — **{item['Összesen (Bruttó)']:,} HUF**")
            if c2.button("🗑️", key=f"mdel_{i}"):
                st.session_state.m_kosar.pop(i)
                st.rerun()

        if st.button("☁️ Árajánlat mentése a közös felhőbe (PC-n azonnal látszik)", type="primary", use_container_width=True):
            try:
                tetel_szoveg = "; ".join([f"{x['Megnevezés']} ({x['Mennyiség']} db)" for x in st.session_state.m_kosar])
                sb.table("ajanlatok").insert({
                    "datum": datetime.now().strftime("%Y.%m.%d."),
                    "ugyfel": st.session_state.m_ugyfel["nev"] or "Helyszíni ügyfél",
                    "cim": st.session_state.m_ugyfel["cim"],
                    "vegosszeg": f"{veg:,} Ft".replace(",", " "),
                    "statusz": "Elküldve (Mobil)",
                    "tetelek": tetel_szoveg[:500]
                }).execute()
                st.session_state["mobil_szinkron_ok"] = "✅ Árajánlat elmentve a közös felhőbe (PC-n is látszik)!"
                st.rerun()
            except Exception as e:
                st.error(f"Árajánlat mentési hiba: {e}")

# 3. DOKUMENTUMOK
elif menu == "📑 Dokumentum":
    st.subheader("📑 Hivatalos Dokumentumok")
    if os.path.exists("dokumentumok.py"):
        import dokumentumok as dok
        importlib.reload(dok)
        dtip = st.selectbox("Dokumentum típusa:", [
            "1. Munka Megrendelőlap",
            "2. Vállalkozási Szerződés",
            "3. Pótmunka-megrendelő",
            "4. Nyomáspróba Jegyzőkönyv (MSZ EN 806-4)",
            "5. Műszaki Átadás-átvételi Jegyzőkönyv"
        ])
        fiz = st.selectbox("Fizetési mód:", ["Készpénz", "Azonnali banki átutalás", "Átutalásos számla (8 nap)"])
        leir_alap = "\n".join([f"{x['Megnevezés']} ({x['Mennyiség']} db) - {x['Összesen (Bruttó)']:,} Ft" for x in st.session_state.m_kosar])
        leir = st.text_area("Munka leírása / Megjegyzés:", value=leir_alap, height=110)

        m_ar = sum(x["Összesen (Bruttó)"] for x in st.session_state.m_kosar if x["Típus"] == "Munkadíj")
        a_ar = sum(x["Összesen (Bruttó)"] for x in st.session_state.m_kosar if x["Típus"] == "Anyag")
        v_ar = m_ar + a_ar
        v_kep = os.path.abspath("vallalkozo_alairas.png") if os.path.exists("vallalkozo_alairas.png") else ""
        u_kep = os.path.abspath("ugyfel_alairas_akt.png") if os.path.exists("ugyfel_alairas_akt.png") else ""
        bal_k, jobb_k = (u_kep, v_kep) if (dtip.startswith("1.") or dtip.startswith("2.")) else (v_kep, u_kep)

        csomag = {
            "sorszam": datetime.now().strftime("%Y-%m%d"),
            "ugyfel_nev": st.session_state.m_ugyfel["nev"],
            "ugyfel_cim": st.session_state.m_ugyfel["cim"],
            "ugyfel_tel": st.session_state.m_ugyfel["tel"],
            "ugyfel_email": st.session_state.m_ugyfel["email"],
            "kezdes": datetime.now().strftime("%Y. %m. %d."),
            "befejezes": datetime.now().strftime("%Y. %m. %d."),
            "fizetes": fiz,
            "leiras": leir,
            "munka_ar": f"{m_ar:,}".replace(",", " "),
            "anyag_ar": f"{a_ar:,}".replace(",", " "),
            "vegosszeg": f"{v_ar:,}".replace(",", " "),
            "bal_alairas_kep": bal_k,
            "jobb_alairas_kep": jobb_k,
            "nyomas_minosites": "MEGFELELT",
            "szemrevetelezes": True,
            "atadas_eredmeny": "Hiánytalanul átvéve"
        }
        if dtip.startswith("1."):
            pdf_b, rn = dok.general_megrendelolap(csomag), "Megrendelolap"
        elif dtip.startswith("2."):
            pdf_b, rn = dok.general_vallalkozasi_szerzodes(csomag), "Szerzodes"
        elif dtip.startswith("3."):
            pdf_b, rn = dok.general_potmunka(csomag), "Potmunka"
        elif dtip.startswith("4."):
            pdf_b, rn = dok.general_nyomasproba(csomag), "Nyomasproba"
        else:
            pdf_b, rn = dok.general_atadas_atveteli(csomag), "Atadas_Atveteli"

        fnev = f"CL_AquaPipe_{rn}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        if st.button("☁️ PDF Feltöltése a Közös Online Tárhelyre", type="primary", use_container_width=True):
            try:
                sb.storage.from_(BUCKET_NEV).upload(f"pdf/{fnev}", pdf_b.getvalue(), {"content-type": "application/pdf", "x-upsert": "true"})
                sb.table("ajanlatok").insert({
                    "datum": datetime.now().strftime("%Y.%m.%d."),
                    "ugyfel": st.session_state.m_ugyfel["nev"],
                    "cim": st.session_state.m_ugyfel["cim"],
                    "vegosszeg": f"{v_ar:,} Ft",
                    "statusz": rn,
                    "tetelek": leir[:500]
                }).execute()
                st.session_state["mobil_szinkron_ok"] = f"✅ '{fnev}' feltöltve a közös tárhelyre!"
                st.rerun()
            except Exception as e:
                st.error(f"Feltöltési hiba: {e}")

        st.download_button("📥 PDF Letöltése / Megosztása telefonon", data=pdf_b, file_name=fnev, mime="application/pdf", use_container_width=True)

        try:
            import fitz
            doc_v = fitz.open(stream=pdf_b.getvalue(), filetype="pdf")
            for pi in range(len(doc_v)):
                st.image(doc_v.load_page(pi).get_pixmap(dpi=200).tobytes("png"), use_container_width=True)
            doc_v.close()
        except Exception:
            pass

# 4. ÉRINTŐKÉPERNYŐS ALÁÍRÁS
elif menu == "✍️ Aláírás":
    st.subheader("✍️ Érintőképernyős Helyszíni Aláírás")
    st.info("Add át a telefont vagy tabletet az ügyfélnek, hogy az ujjával aláírja a képernyőt!")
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
        st.success("✅ Ügyfél aláírása rögzítve! Nyisd meg a '📑 Dokumentum' menüt, és már rajta is van a PDF-en!")
    if os.path.exists("ugyfel_alairas_akt.png"):
        st.image("ugyfel_alairas_akt.png", width=220)
        if st.button("🧹 Aláírás törlése", use_container_width=True):
            os.remove("ugyfel_alairas_akt.png")
            st.rerun()

# 5. TELEFONOS KAMERA
elif menu == "📸 Kamera":
    st.subheader("📸 Helyszíni Fotózás Kamerával")
    f_kat = st.selectbox("Kategória:", ["1. Előtte / Feltárt hiba", "2. Nyomvonal / Falhorony", "3. Nyomáspróba mérés", "4. Kész állapot / Átadás"])
    f_leir = st.text_input("Fotó leírása:", placeholder="Pl. Fürdőszoba nyomóvezeték")
    kamera_kep = st.camera_input("Készíts fotót a telefon kamerájával:")
    if kamera_kep:
        if st.button("☁️ Fotó feltöltése a közös felhőbe", type="primary", use_container_width=True):
            unev = re.sub(r"[^\w\-]", "_", st.session_state.m_ugyfel["nev"] or "Mobil_Ugyfel")
            fnev_k = f"{unev}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            try:
                sb.storage.from_(BUCKET_NEV).upload(f"fotok/{fnev_k}", kamera_kep.getvalue(), {"content-type": "image/jpeg", "x-upsert": "true"})
                st.session_state["mobil_szinkron_ok"] = f"✅ Fotó feltöltve a közös tárhelyre ({fnev_k})!"
                st.rerun()
            except Exception as e:
                st.error(f"Feltöltési hiba: {e}")

# 6. KÖZÖS FELHŐ MUNKANAPTÁR
elif menu == "📅 Naptár":
    st.subheader("📅 Közös Munkanaptár")
    n_dat = st.date_input("Dátum:", value=datetime.now().date())
    n_ido = st.text_input("Idősáv:", value="08:00 – 12:00")
    n_fel = st.text_input("Feladat:", placeholder="Pl. Bojler csere")
    if st.button("➕ Időpont rögzítése a közös naptárba", type="primary", use_container_width=True):
        try:
            sb.table("naptar").insert({
                "datum": str(n_dat),
                "idosav": n_ido,
                "ugyfel": st.session_state.m_ugyfel["nev"] or "Ügyfél",
                "helyszin": st.session_state.m_ugyfel["cim"],
                "feladat": n_fel,
                "tipus": "Tervezett szerelés",
                "statusz": "Ütemezve"
            }).execute()
            st.session_state["mobil_szinkron_ok"] = "✅ Időpont rögzítve a közös naptárba!"
            st.rerun()
        except Exception as e:
            st.error(f"Naptár mentési hiba: {e}")

    try:
        nap_lista = sb.table("naptar").select("*").order("datum").execute().data or []
        for r in nap_lista:
            st.info(f"📅 **{r.get('datum')}** ({r.get('idosav')}) — **{r.get('ugyfel')}** | {r.get('helyszin')} (*{r.get('feladat')}*)")
    except Exception:
        pass
