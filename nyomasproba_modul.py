import kiszallas_kozponti as kk

import os
import io
import json
import base64
import sqlite3
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from fpdf import FPDF
from PIL import Image

DB_NEV = "cl_aquapipe.db"


def _kapcs():
    conn = sqlite3.connect(DB_NEV)
    conn.execute("""CREATE TABLE IF NOT EXISTS nyomasprobak (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sorszam TEXT UNIQUE,
        kapcsolt_projekt TEXT,
        rendszer_tipus TEXT,
        szabvany TEXT,
        megrendelo_nev TEXT,
        helyszin TEXT,
        proba_kozeg TEXT,
        uzemi_nyomas_bar REAL,
        probanyomas_bar REAL,
        tartas_ido_perc INTEGER,
        kezdo_nyomas_bar REAL,
        veg_nyomas_bar REAL,
        nyomaseses_bar REAL,
        homerseklet_c REAL,
        eredmeny TEXT,
        datum TEXT,
        pdf_utvonal TEXT
    )""")
    conn.commit()
    return conn


def _profil_betolt() -> dict:
    for fn in ("vallalkozoi_profil.json", "profil_adatok.json"):
        if os.path.exists(fn):
            try:
                p = json.load(open(fn, "r", encoding="utf-8"))
                if isinstance(p, dict) and p.get("cegnev"):
                    return {
                        "cegnev": p.get("cegnev", "CL-AquaPipe Épületgépészet"),
                        "cim": f"{p.get('irsz', '')} {p.get('varos', '')}, {p.get('utca', '')}".strip(", ") or p.get("cim", ""),
                        "adoszam": p.get("adoszam", ""),
                        "telefon": p.get("telefon", p.get("tel", "")),
                        "email": p.get("email", "")
                    }
            except Exception:
                pass
    return {"cegnev": "CL-AquaPipe Épületgépészet", "cim": "", "adoszam": "", "telefon": "", "email": ""}


def _hu_font_init(pdf):
    import os as _os
    reg, bld = ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf' if __import__("os").path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else r"C:\Windows\Fonts\arial.ttf"), ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if __import__("os").path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') else r"C:\Windows\Fonts\arialbd.ttf")
    if _os.path.exists(reg):
        pdf.add_font("ArialHU", "", reg)
        pdf.add_font("ArialHU", "B", bld if _os.path.exists(bld) else reg)
        return "ArialHU"
    return _fn_hu

def _pdf_szoveg(txt: str) -> str:
    return str(txt or "").replace("\u2013", "-").replace("\u2014", "-")


def _pdf_oldalkep_mutat(pdf_bytes: bytes):
    try:
        import fitz
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        st.markdown("#### 👁️ Dokumentum Oldalkép Előnézet")
        cols = st.columns(min(len(doc), 2))
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=150)
            cols[i % 2].image(pix.tobytes("png"), caption=f"{i+1}. oldal", use_container_width=True)
    except Exception:
        st.info(f"PDF elkészült ({len(pdf_bytes)//1024} KB). Letöltéshez kattints az alábbi gombra.")
def _erintokepernyos_alairas_pad(kulcs: str = "np_megr"):
    import re as _re
    kulcs = _re.sub(r"[^a-zA-Z0-9_]", "_", kulcs)
    sig_fajl = f"_sig_{kulcs}.png"
    html_kod = f"""
    <div style="background:#F8FAFC; border:2px solid #D4AF37; border-radius:10px; padding:10px; font-family:sans-serif;">
        <div style="font-size:13px; color:#0F172A; font-weight:bold; margin-bottom:6px;">
            ✍️ Írja alá ujjával vagy érintőtollal az alábbi mezőben:
        </div>
        <canvas id="pad_{kulcs}" width="440" height="150"
            style="background:#FFFFFF; border:1px dashed #94A3B8; border-radius:6px; width:100%; max-width:440px; height:150px; touch-action:none; cursor:crosshair; display:block;">
        </canvas>
        <div style="margin-top:8px; display:flex; gap:10px;">
            <button type="button" onclick="torol_{kulcs}()"
                style="background:#E2E8F0; color:#0F172A; border:none; padding:6px 14px; border-radius:6px; font-weight:bold; cursor:pointer;">
                🗑️ Törlés
            </button>
            <button type="button" onclick="ment_{kulcs}()"
                style="background:#0F172A; color:#D4AF37; border:1px solid #D4AF37; padding:6px 16px; border-radius:6px; font-weight:bold; cursor:pointer;">
                ✅ Aláírás rögzítése
            </button>
            <span id="st_{kulcs}" style="font-size:12px; color:#166534; align-self:center; font-weight:bold;"></span>
        </div>
    </div>
    <script>
    (function() {{
        const c = document.getElementById("pad_{kulcs}");
        const ctx = c.getContext("2d");
        ctx.lineWidth = 2.6;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.strokeStyle = "#0F172A";
        let rajzol = false;
        function pos(e) {{
            const r = c.getBoundingClientRect();
            const sx = c.width / r.width;
            const sy = c.height / r.height;
            const cx = e.touches ? e.touches[0].clientX : e.clientX;
            const cy = e.touches ? e.touches[0].clientY : e.clientY;
            return {{ x: (cx - r.left) * sx, y: (cy - r.top) * sy }};
        }}
        function start(e) {{ e.preventDefault(); rajzol = true; const p = pos(e); ctx.beginPath(); ctx.moveTo(p.x, p.y); }}
        function move(e) {{ if (!rajzol) return; e.preventDefault(); const p = pos(e); ctx.lineTo(p.x, p.y); ctx.stroke(); }}
        function end(e) {{ if (rajzol) {{ e.preventDefault(); rajzol = false; ment_{kulcs}(true); }} }}
        c.addEventListener("mousedown", start);
        c.addEventListener("mousemove", move);
        window.addEventListener("mouseup", end);
        c.addEventListener("touchstart", start, {{ passive: false }});
        c.addEventListener("touchmove", move, {{ passive: false }});
        c.addEventListener("touchend", end, {{ passive: false }});
        window.torol_{kulcs} = function() {{
            ctx.clearRect(0, 0, c.width, c.height);
            document.getElementById("st_{kulcs}").innerText = "";
        }};
        window.ment_{kulcs} = function(auto) {{
            const dataUrl = c.toDataURL("image/png");
            const pDoc = window.parent.document;
            const inp = pDoc.querySelector('input[aria-label="SIG_DATA_{kulcs}"]');
            if (inp) {{
                const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                nativeSetter.call(inp, dataUrl);
                inp.dispatchEvent(new Event("input", {{ bubbles: true }}));
                inp.dispatchEvent(new Event("change", {{ bubbles: true }}));
                if (!auto) {{
                    inp.dispatchEvent(new KeyboardEvent("keydown", {{ key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }}));
                    inp.blur();
                }}
                document.getElementById("st_{kulcs}").innerText = "✔ Aláírás rögzítve!";
            }}
        }};
    }})();
    </script>
    """
    components.html(html_kod, height=230)
    b64_val = st.text_input(f"SIG_DATA_{kulcs}", value="", key=f"sig_inp_{kulcs}", label_visibility="collapsed")
    st.markdown(f"<style>input[aria-label='SIG_DATA_{kulcs}'] {{ display:none !important; }}</style>", unsafe_allow_html=True)
    if b64_val and b64_val.startswith("data:image/png;base64,"):
        raw = base64.b64decode(b64_val.split(",", 1)[1])
        with open(sig_fajl, "wb") as f:
            f.write(raw)
        return raw
    if b64_val == "CLEAR":
        if os.path.exists(sig_fajl): os.remove(sig_fajl)
        return None
    if os.path.exists(sig_fajl):
        return open(sig_fajl, "rb").read()
    return None


def _csomagba_ment_es_frissit(sb, cel_ssz: str, uj_ssz: str, pdf_nev: str, pdf_bytes: bytes, adat: dict):
    import kozos_motor as km
    os.makedirs("Mentett_PDF_Ajanlatok", exist_ok=True)
    with open(os.path.join("Mentett_PDF_Ajanlatok", pdf_nev), "wb") as f:
        f.write(pdf_bytes)

    cel_azon = cel_ssz if cel_ssz != "(Önálló új építésű jegyzőkönyv)" else uj_ssz
    utv = f"csomagok/{cel_azon}/{pdf_nev}"
    try:
        if sb:
            km.biztonsagos_upload(sb, utv, pdf_bytes, "application/pdf")
    except Exception:
        pass

    dok_bejegyzes = {
        "cim": f"Nyomáspróba Jegyzőkönyv ({uj_ssz})",
        "fajlnev": pdf_nev,
        "utvonal": utv,
        "datum": adat["datum"]
    }

    cs_lista = []
    if os.path.exists("dokumentum_csomagok.json"):
        try:
            cs_lista = json.load(open("dokumentum_csomagok.json", "r", encoding="utf-8"))
        except Exception:
            cs_lista = []
    if not cs_lista and sb:
        try:
            cs_lista = km.csomagok_betolt(sb)
        except Exception:
            cs_lista = []

    cel_cs = next((c for c in cs_lista if c.get("sorszam") == cel_azon), None)
    if cel_cs is not None:
        cel_cs.setdefault("dokumentumok", []).append(dok_bejegyzes)
        with open("dokumentum_csomagok.json", "w", encoding="utf-8") as f:
            json.dump(cs_lista, f, ensure_ascii=False, indent=2)
        try:
            if sb:
                km.csomag_hozzaad_vagy_frissit(sb, cel_cs)
        except Exception:
            pass
        return cel_azon
    else:
        uj_cs = {
            "sorszam": uj_ssz,
            "kategoria": "PROJEKT",
            "dok_tipus": "Nyomáspróba Jegyzőkönyv (Új építés)",
            "datum": adat["datum"],
            "statusz": "AKTÍV",
            "javito_forras": "",
            "ugyfel": {"nev": adat["megrendelo_nev"], "irsz": "", "varos": "", "utca": adat["helyszin"], "tel": "", "email": "", "adoszam": ""},
            "vegosszeg": 0,
            "profil_pillanatkep": _profil_betolt(),
            "dokumentumok": [dok_bejegyzes],
            "fotok_elotte": [],
            "fotok_kozben": [],
            "fotok_utana": []
        }
        cs_lista.insert(0, uj_cs)
        with open("dokumentum_csomagok.json", "w", encoding="utf-8") as f:
            json.dump(cs_lista, f, ensure_ascii=False, indent=2)
        try:
            if sb:
                km.csomag_hozzaad_vagy_frissit(sb, uj_cs)
        except Exception:
            pass
        return uj_ssz
def _nyomasproba_pdf_general(adat: dict, vall_alairas_png: bytes = None, megr_alairas_png: bytes = None, foto_lista: list = None) -> bytes:
    prof = _profil_betolt()
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page(); _fn_hu = _hu_font_init(pdf)

    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_draw_color(212, 175, 55)
    pdf.set_line_width(0.8)
    pdf.line(0, 34, 210, 34)

    pdf.set_xy(12, 8)
    pdf.set_text_color(212, 175, 55)
    pdf.set_font(_fn_hu, "B", 15)
    pdf.cell(125, 7, _pdf_szoveg("NYOMÁSPRÓBA JEGYZŐKÖNYV"), ln=False)
    pdf.set_font(_fn_hu, "B", 10)
    pdf.cell(60, 7, _pdf_szoveg(f"Sorszám: {adat['sorszam']}"), align="R", ln=True)

    pdf.set_x(12)
    pdf.set_text_color(226, 232, 240)
    pdf.set_font(_fn_hu, "", 9)
    pdf.cell(125, 6, _pdf_szoveg(f"Kivitelező: {prof['cegnev']} | Adószám: {prof['adoszam']}"), ln=False)
    pdf.cell(60, 6, _pdf_szoveg(f"Dátum: {adat['datum']}"), align="R", ln=True)

    pdf.set_x(12)
    pdf.cell(185, 5, _pdf_szoveg(f"Szabvány: {adat['szabvany']} | Kapcsolódó projekt: {adat['kapcsolt_projekt'] or '-'}"), ln=True)

    pdf.ln(10)
    pdf.set_text_color(15, 23, 42)

    def szekcio(cim):
        pdf.set_fill_color(241, 245, 249)
        pdf.set_draw_color(212, 175, 55)
        pdf.set_font(_fn_hu, "B", 10)
        pdf.cell(186, 7, _pdf_szoveg(f"  {cim}"), border="L", ln=True, fill=True)
        pdf.ln(2)

    szekcio("1. LÉTESÍTMÉNY ÉS MEGRENDELŐ ADATAI")
    pdf.set_font(_fn_hu, "", 9.5)
    pdf.cell(186, 6, _pdf_szoveg(f"Megrendelő neve: {adat['megrendelo_nev']}"), ln=True)
    pdf.cell(186, 6, _pdf_szoveg(f"Munkavégzés pontos címe: {adat['helyszin']}"), ln=True)
    pdf.cell(186, 6, _pdf_szoveg(f"Rendszer típusa: {adat['rendszer_tipus']}"), ln=True)
    pdf.cell(130, 6, _pdf_szoveg(f"Műszer / Manométer típusa: {adat['muszer_tipus']}"), ln=False)
    pdf.cell(56, 6, _pdf_szoveg(f"Kalibrálás érvényes: {adat['kalibralas']}"), align="R", ln=True)
    pdf.ln(3)

    szekcio("2. VIZSGÁLATI PARAMÉTEREK ÉS MÉRÉSI EREDMÉNYEK")
    sorok = [
        ("Vizsgált szakasz / kör megnevezése", adat["szakasz_nev"]),
        ("Alkalmazott szabvány", adat["szabvany"]),
        ("Próba közege", adat["proba_kozeg"]),
        ("Tervezett üzemi nyomás", f"{adat['uzemi_nyomas_bar']:.2f} bar"),
        ("Előírt próbanyomás", f"{adat['probanyomas_bar']:.2f} bar"),
        ("Nyomástartás időtartama", f"{adat['tartas_ido_perc']} perc"),
        ("Kezdő mért nyomás", f"{adat['kezdo_nyomas_bar']:.2f} bar"),
        ("Befejező mért nyomás", f"{adat['veg_nyomas_bar']:.2f} bar"),
        ("Mért nyomásesés (Delta P)", f"{adat['nyomaseses_bar']:.2f} bar"),
        ("Környezeti / közeg hőmérséklet", f"{adat['homerseklet_c']:.1f} C"),
    ]
    for k, v in sorok:
        pdf.set_font(_fn_hu, "B", 9)
        pdf.cell(95, 6.5, _pdf_szoveg(f"  {k}:"), border=1)
        pdf.set_font(_fn_hu, "", 9)
        pdf.cell(91, 6.5, _pdf_szoveg(f"  {v}"), border=1, ln=True)
    pdf.ln(3)

    szekcio("3. SZAKMAI MINŐSÍTÉS ÉS ZÁRADÉK")
    megfelelt = adat["eredmeny"] == "MEGFELELT"
    pdf.set_fill_color(220, 252, 231) if megfelelt else pdf.set_fill_color(254, 226, 226)
    pdf.set_text_color(22, 101, 52) if megfelelt else pdf.set_text_color(153, 27, 27)
    pdf.set_font(_fn_hu, "B", 11)
    pdf.cell(186, 9, _pdf_szoveg(f"MINŐSÍTÉS: {adat['eredmeny']} - A rendszer tömör, szivárgásmentes, üzembe helyezhető."), border=1, ln=True, align="C", fill=True)
    pdf.set_text_color(15, 23, 42)
    pdf.ln(2)
    if adat.get("megjegyzes"):
        pdf.set_font(_fn_hu, "", 9)
        pdf.multi_cell(186, 5.5, _pdf_szoveg(f"Műszaki észrevétel: {adat['megjegyzes']}"))
    pdf.ln(4)

    szekcio("4. DIGITÁLIS ALÁÍRÁSOK")
    y_sig = pdf.get_y()
    pdf.rect(14, y_sig, 84, 26)
    pdf.rect(110, y_sig, 84, 26)

    for idx, sig_bytes in enumerate([vall_alairas_png, megr_alairas_png]):
        if sig_bytes:
            tmp_p = f"_tmp_np_sig_{idx}.png"
            with open(tmp_p, "wb") as f:
                f.write(sig_bytes)
            pdf.image(tmp_p, x=24 if idx == 0 else 120, y=y_sig + 2, w=64, h=20)
            os.remove(tmp_p)

    pdf.set_y(y_sig + 27)
    pdf.set_font(_fn_hu, "", 8.5)
    pdf.cell(96, 5, _pdf_szoveg("Kivitelező / Vizsgálatot végző szakember"), align="C")
    pdf.cell(90, 5, _pdf_szoveg("Megrendelő / Műszaki ellenőr"), align="C", ln=True)

    if foto_lista:
        pdf.add_page()
        szekcio("5. HELYSZÍNI MANOMÉTER ÉS SZAKASZ FOTÓDOKUMENTÁCIÓ")
        for idx, fb in enumerate(foto_lista[:4]):
            tmp_f = f"_tmp_np_foto_{idx}.jpg"
            Image.open(io.BytesIO(fb)).convert("RGB").save(tmp_f, "JPEG", quality=85)
            x_pos = 14 if idx % 2 == 0 else 108
            y_pos = 32 if idx < 2 else 135
            pdf.image(tmp_f, x=x_pos, y=y_pos, w=88, h=88)
            os.remove(tmp_f)

    return bytes(pdf.output())


SZABVANY_PRESETEK = {
    "Hideg- és melegvíz hálózat (MSZ EN 806-4)": {"szabvany": "MSZ EN 806-4", "kozeg": "Tiszta ivóvíz", "uzemi": 4.0, "proba": 10.0, "ido": 30, "max_eses": 0.2},
    "Fűtési / Padlófűtési rendszer (MSZ EN 14336)": {"szabvany": "MSZ EN 14336", "kozeg": "Víz / Fűtési töltővíz", "uzemi": 2.5, "proba": 6.0, "ido": 120, "max_eses": 0.2},
    "Épületen belüli gázvezeték (MBSZ / GMBSZ)": {"szabvany": "MBSZ (11/2013. NGM)", "kozeg": "Levegő / Inert gáz", "uzemi": 0.1, "proba": 1.0, "ido": 15, "max_eses": 0.0},
    "Gravitációs szennyvíz / csatorna (MSZ EN 1610)": {"szabvany": "MSZ EN 1610", "kozeg": "Víz (vízoszlop)", "uzemi": 0.0, "proba": 0.5, "ido": 30, "max_eses": 0.05},
}


def nyomasproba_varazslo_oldal():
    st.markdown("<h2 style='color:#D4AF37;'>🧪 Szabványos Nyomáspróba Jegyzőkönyv Varázsló (Új építésű rendszerekhez)</h2>", unsafe_allow_html=True)
    st.caption("Készíts MSZ / MBSZ szabvány szerinti, manométer-fotóval és kettős aláírással hitelesített jegyzőkönyvet!")

    conn = _kapcs()
    import kozos_motor as km
    sb = km.get_sb()
    mentett_csomagok = json.load(open("dokumentum_csomagok.json", "r", encoding="utf-8")) if os.path.exists("dokumentum_csomagok.json") else (km.csomagok_betolt(sb) if sb else [])
    csomag_map = {f"{c.get('sorszam')} — {c.get('ugyfel', {}).get('nev', '')} ({c.get('dok_tipus', '')})": c for c in mentett_csomagok if c.get("sorszam")}

    dossziebol_jott = bool(st.session_state.get("np_dosszie_lock"))
    elo_ssz = st.session_state.get("np_elotolt_proj", "")

    st.subheader("1. Dokumentumcsomag-kapcsolás, Szabvány és Létesítmény")
    if dossziebol_jott and elo_ssz:
        st.success(f"🔗 **Örökölt alapdokumentum sorszáma:** `{elo_ssz}` — A kész jegyzőkönyv automatikusan ennek a dokumentumnak a csomagjába kerül!")
        mentes_mod = "📁 Mentés meglévő dokumentumcsomagba"
        val_cs_kulcs = next((k for k in csomag_map if k.startswith(elo_ssz)), "")
    else:
        mentes_mod = st.radio("Hogyan készüljön a nyomáspróba jegyzőkönyv?", ["📁 Mentés meglévő dokumentumcsomagba", "🆕 Önálló új építésű nyomáspróba (saját sorszámmal)"], horizontal=True)
        val_cs_kulcs = ""
        if mentes_mod.startswith("📁") and csomag_map:
            opciok = list(csomag_map.keys())
            def_i = next((i for i, k in enumerate(opciok) if elo_ssz and k.startswith(elo_ssz)), 0)
            val_cs_kulcs = st.selectbox("Válaszd ki a cél dokumentumcsomagot:", opciok, index=def_i)
            kiv_cs = csomag_map.get(val_cs_kulcs, {})
            if kiv_cs:
                u_kiv = kiv_cs.get("ugyfel", {})
                st.session_state["np_elotolt_nev"] = u_kiv.get("nev", "")
                st.session_state["np_elotolt_cim"] = f"{u_kiv.get('irsz', '')} {u_kiv.get('varos', '')}, {u_kiv.get('utca', '')}".strip(", ")

    kapcs_proj = val_cs_kulcs.split(" — ")[0] if (mentes_mod.startswith("📁") and val_cs_kulcs) else "(Önálló új építésű jegyzőkönyv)"
    val_rendszer = st.selectbox("Rendszertípus és szabvány kiválasztása:", list(SZABVANY_PRESETEK.keys()))
    preset = SZABVANY_PRESETEK[val_rendszer]

    m1, m2 = st.columns(2)
    megr_nev = m1.text_input("Megrendelő / Építtető neve *:", value=st.session_state.get("np_elotolt_nev", ""))
    helyszin = m2.text_input("Létesítmény / Építkezés pontos címe *:", value=st.session_state.get("np_elotolt_cim", ""))

    m3, m4, m5 = st.columns(3)
    szakasz_nev = m3.text_input("Vizsgált szakasz / osztó-gyűjtő:", value="Teljes alapvezeték és felszálló hálózat")
    muszer_tipus = m4.text_input("Mérőműszer típusa:", value="Hitelesített digitális / glicerin-csillapítású manométer")
    kalibralas = m5.text_input("Kalibrálás érvényessége:", value="2027.12.31.")

    st.subheader("2. Mérési adatok és Automatikus Kiértékelés")
    p1, p2, p3, p4 = st.columns(4)
    proba_kozeg = p1.text_input("Próba közege:", value=preset["kozeg"])
    uzemi_ny = p2.number_input("Üzemi nyomás (bar):", value=float(preset["uzemi"]), step=0.1)
    proba_ny = p3.number_input("Előírt próbanyomás (bar):", value=float(preset["proba"]), step=0.1)
    tartas_ido = p4.number_input("Tartási idő (perc):", value=int(preset["ido"]), step=5)

    p5, p6, p7, p8 = st.columns(4)
    kezdo_ny = p5.number_input("Kezdő nyomás (bar):", value=float(preset["proba"]), step=0.05)
    veg_ny = p6.number_input("Befejező nyomás (bar):", value=float(preset["proba"]), step=0.05)
    homerseklet = p7.number_input("Hőmérséklet (°C):", value=20.0, step=0.5)
    nyomaseses = round(kezdo_ny - veg_ny, 2)
    p8.metric("Mért nyomásesés", f"{nyomaseses:.2f} bar", delta=f"Max: {preset['max_eses']} bar", delta_color="inverse")

    auto_megfelelt = (nyomaseses <= preset["max_eses"]) and (veg_ny > 0)
    eredmeny = st.radio("Jegyzőkönyv minősítése:", ["MEGFELELT", "NEM FELELT MEG"], index=0 if auto_megfelelt else 1, horizontal=True)
    megjegyzes = st.text_area("Műszaki észrevétel / Megjegyzés:", placeholder="Pl.: Szemrevételezéssel szivárgás nem tapasztalható, kötések tömörek.")

    st.subheader("3. Manométer és Szakasz Fotódokumentáció (opcionális)")
    fotok = st.file_uploader("Tölts fel fotót a manométerről vagy a lezárt szakaszról (max. 4 kép):", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

    st.subheader("4. Digitális Aláírások & Nyomdakész PDF")
    a1, a2 = st.columns(2)
    with a1:
        st.caption("Kivitelező / Vizsgálatot végző aláírása:")
        vall_hasznal = st.checkbox("Mentett vállalkozói aláírás beillesztése", value=os.path.exists("vallalkozo_alairas.png"), key="np_vall_chk")
        vall_feltolt = st.file_uploader("Vagy tölts fel aláírás képet (PNG/JPG):", type=["png", "jpg", "jpeg"], key="np_vall_up")
    with a2:
        st.caption("Megrendelő / Műszaki ellenőr érintőképernyős aláírása:")
        megr_sig_bytes = _erintokepernyos_alairas_pad("np_megr")
        if megr_sig_bytes:
            st.success("✅ Megrendelő / Műszaki ellenőr aláírása rögzítve a PDF-hez!")

    def _get_vall_sig():
        if vall_feltolt:
            return vall_feltolt.read()
        if vall_hasznal and os.path.exists("vallalkozo_alairas.png"):
            return open("vallalkozo_alairas.png", "rb").read()
        return None

    if st.button("📄 Szabványos Nyomáspróba Jegyzőkönyv Generálása & Mentése", type="primary", use_container_width=True):
        if not megr_nev.strip() or not helyszin.strip():
            st.error("Add meg a Megrendelő nevét és a Munkavégzés pontos címét!")
        else:
            if kapcs_proj != "(Önálló új építésű jegyzőkönyv)":
                ssz = f"{kapcs_proj}-NP{datetime.now().strftime('%H%M')}"
            else:
                ssz = f"NP-{datetime.now().strftime('%Y%m%d-%H%M')}"

            adat = {
                "sorszam": ssz,
                "kapcsolt_projekt": kapcs_proj,
                "rendszer_tipus": val_rendszer,
                "szabvany": preset["szabvany"],
                "megrendelo_nev": megr_nev.strip(),
                "helyszin": helyszin.strip(),
                "szakasz_nev": szakasz_nev.strip(),
                "muszer_tipus": muszer_tipus.strip(),
                "kalibralas": kalibralas.strip(),
                "proba_kozeg": proba_kozeg.strip(),
                "uzemi_nyomas_bar": uzemi_ny,
                "probanyomas_bar": proba_ny,
                "tartas_ido_perc": tartas_ido,
                "kezdo_nyomas_bar": kezdo_ny,
                "veg_nyomas_bar": veg_ny,
                "nyomaseses_bar": nyomaseses,
                "homerseklet_c": homerseklet,
                "eredmeny": eredmeny,
                "megjegyzes": megjegyzes.strip(),
                "datum": datetime.now().strftime("%Y.%m.%d.")
            }
            foto_bytes = [f.read() for f in fotok] if fotok else []
            pdf_bytes = _nyomasproba_pdf_general(adat, _get_vall_sig(), megr_sig_bytes, foto_bytes)

            pdf_fajlnev = f"{ssz}_Nyomasproba_Jegyzokonyv.pdf"
            mentett_cs_ssz = _csomagba_ment_es_frissit(sb, kapcs_proj, ssz, pdf_fajlnev, pdf_bytes, adat)
            st.session_state["np_dosszie_lock"] = False

            conn.execute("""INSERT OR REPLACE INTO nyomasprobak
                (sorszam, kapcsolt_projekt, rendszer_tipus, szabvany, megrendelo_nev, helyszin, proba_kozeg,
                 uzemi_nyomas_bar, probanyomas_bar, tartas_ido_perc, kezdo_nyomas_bar, veg_nyomas_bar,
                 nyomaseses_bar, homerseklet_c, eredmeny, datum, pdf_utvonal)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (ssz, mentett_cs_ssz, val_rendszer, preset["szabvany"], megr_nev, helyszin, proba_kozeg,
                 uzemi_ny, proba_ny, tartas_ido, kezdo_ny, veg_ny, nyomaseses, homerseklet, eredmeny,
                 adat["datum"], os.path.join("Mentett_PDF_Ajanlatok", pdf_fajlnev)))
            conn.commit()

            st.success(f"✅ Szabványos Nyomáspróba Jegyzőkönyv ({ssz}) elkészült és bekerült a **{mentett_cs_ssz}** dokumentumcsomagba!")
            _pdf_oldalkep_mutat(pdf_bytes)
            c_dl, c_nyit = st.columns(2)
            c_dl.download_button("⬇️ Nyomáspróba Jegyzőkönyv Letöltése (PDF)", data=pdf_bytes, file_name=pdf_fajlnev, mime="application/pdf", use_container_width=True)
            if c_nyit.button("📂 Megnyitás a Dokumentumcsomagban most", type="primary", use_container_width=True):
                st.session_state["aktiv_oldal"] = "mentett_dok"
                st.session_state["nyitott_csomag_ssz"] = mentett_cs_ssz
                st.rerun()

    st.divider()
    st.subheader("📚 Korábban kiállított Nyomáspróba Jegyzőkönyvek")
    regiek = conn.execute("SELECT id, sorszam, datum, megrendelo_nev, rendszer_tipus, probanyomas_bar, eredmeny, pdf_utvonal FROM nyomasprobak ORDER BY id DESC").fetchall()
    if not regiek:
        st.info("Még nincs kiállított nyomáspróba jegyzőkönyv.")
    else:
        np_sorok = []
        for r in regiek:
            np_sorok.append({
                "_id": r[0],
                "Sorszám": str(r[1] or ""),
                "Dátum": str(r[2] or ""),
                "Megrendelő": str(r[3] or ""),
                "Rendszer típusa": str(r[4] or ""),
                "Próbanyomás (bar)": str(r[5] or ""),
                "Eredmény": str(r[6] or ""),
                "Törlés": False,
            })

        st.caption(f"Összesen {len(np_sorok)} jegyzőkönyv (kattints bármelyik cellába a szerkesztéshez, vagy pipáld ki a Törlés oszlopot).")
        np_szerk = st.data_editor(
            np_sorok,
            key="nyomasproba_excel_tabla",
            height=400,
            use_container_width=True,
            hide_index=True,
            disabled=["Sorszám"],
            column_order=["Sorszám", "Dátum", "Megrendelő", "Rendszer típusa", "Próbanyomás (bar)", "Eredmény", "Törlés"],
            column_config={
                "Sorszám": st.column_config.TextColumn("Sorszám", width="medium"),
                "Dátum": st.column_config.TextColumn("Dátum", width="small"),
                "Megrendelő": st.column_config.TextColumn("Megrendelő", width="medium"),
                "Rendszer típusa": st.column_config.TextColumn("Rendszer típusa", width="large"),
                "Próbanyomás (bar)": st.column_config.TextColumn("Próbanyomás (bar)", width="small"),
                "Eredmény": st.column_config.TextColumn("Eredmény", width="small"),
                "Törlés": st.column_config.CheckboxColumn("Törlés", width="small"),
            }
        )

        c_ment, c_pdf_sel, c_pdf_btn = st.columns([2.2, 2.5, 1.3])
        if c_ment.button("💾 Táblázat módosításainak mentése / törlése", key="np_excel_ment_gomb", type="primary", use_container_width=True):
            for idx_s, s_adat in enumerate(np_szerk):
                rec_id = regiek[idx_s][0]
                if s_adat.get("Törlés"):
                    conn.execute("DELETE FROM nyomasprobak WHERE id = ?", (rec_id,))
                else:
                    conn.execute(
                        "UPDATE nyomasprobak SET datum = ?, megrendelo_nev = ?, rendszer_tipus = ?, probanyomas_bar = ?, eredmeny = ? WHERE id = ?",
                        (
                            str(s_adat.get("Dátum", "")).strip(),
                            str(s_adat.get("Megrendelő", "")).strip(),
                            str(s_adat.get("Rendszer típusa", "")).strip(),
                            str(s_adat.get("Próbanyomás (bar)", "")).strip(),
                            str(s_adat.get("Eredmény", "")).strip(),
                            rec_id,
                        )
                    )
            conn.commit()
            conn.close()
            st.success("✅ Nyomáspróba jegyzőkönyvek frissítve!")
            st.rerun()

        pdf_opciok = {f"{r[1]} — {r[3]} ({r[2]})": r[7] for r in regiek if r[7] and os.path.exists(r[7])}
        if pdf_opciok:
            val_pdf = c_pdf_sel.selectbox("PDF letöltése:", list(pdf_opciok.keys()), key="np_pdf_valaszto", label_visibility="collapsed")
            utv = pdf_opciok[val_pdf]
            c_pdf_btn.download_button("📄 PDF letöltése", data=open(utv, "rb").read(), file_name=os.path.basename(utv), key="np_dl_kivalasztott", use_container_width=True)

    conn.close()