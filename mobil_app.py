import streamlit as st
import pandas as pd
import os
import re
import base64
import importlib
from datetime import datetime
import fitz
import streamlit.components.v1 as components

st.set_page_config(
    page_title="CL-AquaPipe Mobil",
    page_icon="🔧",
    layout="centered",
    initial_sidebar_state="collapsed"
)
st.markdown('<link rel="manifest" href="/app/static/manifest.json">', unsafe_allow_html=True)

st.markdown("""
<style>
    .block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 720px; }
    button[kind="primary"], button[kind="secondary"] {
        min-height: 48px !important;
        font-size: 16px !important;
        border-radius: 10px !important;
    }
    input, select, textarea { font-size: 16px !important; }
    .mobil-fejlec {
        background: linear-gradient(135deg, #0B2545 0%, #163A66 100%);
        padding: 14px 16px;
        border-radius: 12px;
        border-bottom: 3px solid #D4AF37;
        color: white;
        margin-bottom: 14px;
        text-align: center;
    }
    .mobil-fejlec h3 { margin: 0; color: #D4AF37; font-size: 20px; }
    .mobil-fejlec p { margin: 4px 0 0 0; font-size: 12px; color: #CBD5E1; }
</style>
<div class="mobil-fejlec">
    <h3>🔧 CL-AquaPipe Mobil & Tablet</h3>
    <p>Helyszíni Árajánlat • Jegyzőkönyvek • Digitális Aláírás • Kamera</p>
</div>
""", unsafe_allow_html=True)

MUNKA_FAJL = "sajat_munkadijak.csv"
ANYAG_FAJL = "anyag_adatbazis.csv"
CRM_FAJL = "ajanlatok_crm.csv"
NAPTÁR_FAJL = "munkanaptar.csv"
PDF_MAPPA = "PDF_Ajanlatok"
FOTO_MAPPA = "helyszini_fotok"

os.makedirs(PDF_MAPPA, exist_ok=True)
os.makedirs(FOTO_MAPPA, exist_ok=True)

if "m_kosar" not in st.session_state:
    st.session_state.m_kosar = []

if os.path.exists("adatbazis.py"):
    import adatbazis as db
    db.inicializal_db(CRM_FAJL)

menu = st.radio(
    "Menü:",
    ["👤 Ügyfél", "🧮 Ajánlat", "📑 Dokumentum", "✍️ Aláírás", "📸 Kamera", "📅 Naptár & Szinkron"],
    horizontal=True,
    label_visibility="collapsed"
)

if "m_ugyfel" not in st.session_state:
    st.session_state.m_ugyfel = {"nev": "", "cim": "", "tel": "", "email": ""}

# 1. ÜGYFÉL ADATOK ÉS ÜGYFÉLTÖRZS
if menu == "👤 Ügyfél":
    st.subheader("👤 Ügyfél kiválasztása vagy rögzítése")
    if os.path.exists("adatbazis.py"):
        df_u = db.osszes_ugyfel()
        if not df_u.empty:
            u_lista = ["+ Új ügyfél megadása"] + [f"{r['nev']} ({r['cim']})" for _, r in df_u.iterrows()]
            val_u = st.selectbox("Betöltés az Ügyféltörzsből:", u_lista)
            if val_u != "+ Új ügyfél megadása":
                sor_u = df_u[df_u.apply(lambda r: f"{r['nev']} ({r['cim']})" == val_u, axis=1)].iloc[0]
                st.session_state.m_ugyfel = {
                    "nev": sor_u["nev"],
                    "cim": sor_u["cim"],
                    "tel": sor_u["telefon"],
                    "email": sor_u["email"]
                }

    u_nev = st.text_input("Ügyfél neve / Cégnév:", value=st.session_state.m_ugyfel["nev"], placeholder="Pl. Kovács János")
    u_cim = st.text_input("Helyszín (Irsz., Település, Utca):", value=st.session_state.m_ugyfel["cim"], placeholder="2890 Tata, Fő u. 12.")
    u_tel = st.text_input("Telefonszám:", value=st.session_state.m_ugyfel["tel"], placeholder="+36 30 ...")
    u_email = st.text_input("E-mail cím:", value=st.session_state.m_ugyfel["email"], placeholder="ugyfel@email.hu")
    st.session_state.m_ugyfel = {"nev": u_nev, "cim": u_cim, "tel": u_tel, "email": u_email}

    if st.button("💾 Ügyfél mentése az SQLite adatbázisba", type="primary", use_container_width=True):
        if u_nev.strip() and os.path.exists("adatbazis.py"):
            db.ugyfel_mentes(u_nev.strip(), u_cim.strip(), u_tel.strip(), u_email.strip(), "", "Családi ház", "Mobilról rögzítve")
            st.success("✅ Ügyfél elmentve!")

# 2. HELYSZÍNI ÁRAJÁNLAT & CSÚSZKÁS ÁRAZÓ
elif menu == "🧮 Ajánlat":
    st.subheader(f"🧮 Helyszíni Árajánlat ({st.session_state.m_ugyfel['nev'] or 'Ügyfél'})")
    if os.path.exists(MUNKA_FAJL):
        df_m = pd.read_csv(MUNKA_FAJL, sep=";", encoding="utf-8-sig")
        kat = st.selectbox("Munkadíj kategória:", ["Összes"] + sorted(df_m["Kategoria"].dropna().unique().tolist()))
        sz_m = df_m if kat == "Összes" else df_m[df_m["Kategoria"] == kat]
        tetel_nev = st.selectbox("Szolgáltatás:", sz_m["Megnevezes"].tolist())
        sor = sz_m[sz_m["Megnevezes"] == tetel_nev].iloc[0]
        tol, ig, egys = int(sor["Tol"]), int(sor["Ig"]), str(sor["Egyseg"])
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
            st.success("Hozzáadva!")

    with st.expander("📦 Anyag hozzáadása a készletből"):
        if os.path.exists(ANYAG_FAJL):
            df_a = pd.read_csv(ANYAG_FAJL, sep=";", encoding="utf-8-sig")
            keres = st.text_input("Anyag keresése (pl. könyök, cső, bojler):")
            sz_a = df_a[df_a["nev"].str.lower().str.contains(keres.lower(), na=False)] if keres else df_a.head(50)
            if not sz_a.empty:
                a_op = {f"{r['nev']} — {int(r['brutto_ar']):,} HUF": r for _, r in sz_a.head(80).iterrows()}
                val_a = st.selectbox("Termék:", list(a_op.keys()))
                a_menny = st.number_input("Anyag mennyiség:", min_value=1, value=1)
                if st.button("➕ Anyag kosárba", use_container_width=True):
                    ra = a_op[val_a]
                    st.session_state.m_kosar.append({
                        "Típus": "Anyag",
                        "Megnevezés": ra["nev"],
                        "Mennyiség": a_menny,
                        "Egységár (Bruttó)": int(ra["brutto_ar"]),
                        "Összesen (Bruttó)": int(ra["brutto_ar"]) * a_menny
                    })
                    st.success("Anyag hozzáadva!")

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

# 3. DOKUMENTUMOK GENERÁLÁSA MOBILON
elif menu == "📑 Dokumentum":
    st.subheader("📑 Hivatalos Dokumentumok (Mobil)")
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
        if st.button("💾 PDF Mentése a közös mappába", type="primary", use_container_width=True):
            with open(os.path.join(PDF_MAPPA, fnev), "wb") as f:
                f.write(pdf_b.getvalue())
        st.success(f"✅ Elmentve: {fnev}")
        st.download_button("📥 PDF Letöltése / Megosztása telefonon", data=pdf_b, file_name=fnev, mime="application/pdf", use_container_width=True)

        doc_v = fitz.open(stream=pdf_b.getvalue(), filetype="pdf")
        for pi in range(len(doc_v)):
            st.image(doc_v.load_page(pi).get_pixmap(dpi=200).tobytes("png"), use_container_width=True)
        doc_v.close()

# 4. ÉRINTŐKÉPERNYŐS DIGITÁLIS ALÁÍRÁS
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

elif menu == "📸 Kamera":
    st.subheader("📸 Helyszíni Fotózás Kamerával")
    f_kat = st.selectbox("Kategória:", ["1. Előtte / Feltárt hiba", "2. Nyomvonal / Falhorony", "3. Nyomáspróba mérés", "4. Kész állapot / Átadás"])
    f_leir = st.text_input("Fotó leírása:", placeholder="Pl. Fürdőszoba nyomóvezeték")
    kamera_kep = st.camera_input("Készíts fotót a telefon kamerájával:")
    if kamera_kep:
        if st.button("💾 Fotó mentése az ügyfél naplójába", type="primary", use_container_width=True):
            unev = st.session_state.m_ugyfel["nev"] or "Mobil_Ugyfel"
            tiszta = re.sub(r"[^\w\-]", "_", unev)
            umappa = os.path.join(FOTO_MAPPA, tiszta)
            os.makedirs(umappa, exist_ok=True)
            ut = os.path.join(umappa, f"kam_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg")
            with open(ut, "wb") as fk:
                fk.write(kamera_kep.getbuffer())
            naplo = os.path.join(FOTO_MAPPA, "foto_adatbazis.csv")
            dfn = pd.read_csv(naplo, sep=";", encoding="utf-8-sig") if os.path.exists(naplo) else pd.DataFrame(columns=["Datum", "Ugyfel", "Helyszin", "Kategoria", "Leiras", "Fajlnev"])
            dfn = pd.concat([dfn, pd.DataFrame([{
                "Datum": datetime.now().strftime("%Y.%m.%d."),
                "Ugyfel": unev,
                "Helyszin": st.session_state.m_ugyfel["cim"],
                "Kategoria": f_kat,
                "Leiras": f_leir or "Kamerafotó",
                "Fajlnev": ut
            }])], ignore_index=True)
            dfn.to_csv(naplo, sep=";", index=False, encoding="utf-8-sig")
            st.success("✅ Fotó elmentve! A laptopon és a Fotómelléklet PDF-ben is azonnal megjelenik!")

elif menu == "📅 Naptár & Szinkron":
    st.subheader("📅 Munkanaptár & 🔄 Laptop Szinkronizáció")
    if os.path.exists(NAPTÁR_FAJL):
        dfn = pd.read_csv(NAPTÁR_FAJL, sep=";", encoding="utf-8-sig")
        if not dfn.empty:
            for _, r in dfn.iterrows():
                st.info(f"📅 **{r['Datum']}** ({r['Idosav']}) — **{r['Ugyfel']}** | {r['Helyszin']} (*{r['Feladat']}*)")
    st.divider()
    st.markdown("#### 🔄 Összekapcsolás a laptoppal")
    sz_mappa = st.text_input("Közös szinkronizációs mappa útvonala:", value="/storage/emulated/0/Download/CL_AquaPipe_Szinkron")
    if st.button("🔄 Azonnali Szinkronizálás Laptop ↔ Telefon", type="primary", use_container_width=True):
        if os.path.exists("szinkron.py"):
            import szinkron as sz
            ok, uzenet = sz.szinkronizal_mappaval(sz_mappa)
            if ok:
                st.success(uzenet)
            else:
                st.error(uzenet)
