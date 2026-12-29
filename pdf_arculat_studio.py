import os, io, json, copy, fitz
import streamlit as st

SAB_FAJL = os.path.join("Helyi_Adatbazis", "pdf_arculat_sablonok.json")
KEP_MAPPA = os.path.join("Helyi_Adatbazis", "arculat_kepek")

DOK_TIPUSOK = [
    "Tételes Árajánlat",
    "Vállalkozási Szerződés",
    "SOS Hibaelhárítási Munkalap",
    "Műszaki Átadás-Átvételi Jegyzőkönyv",
    "Kivitelezői Megfelelőségi Nyilatkozat",
    "Nyomáspróba Jegyzőkönyv",
    "Pótmunka Megrendelő",
    "Sztornó Bizonylat"
]

FONT_OPCIOK = {
    "Arial (Modern szabványos)": ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf' if __import__("os").path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else r"C:\Windows\Fonts\arial.ttf"),
    "Calibri (Irodai letisztult)": ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf' if __import__("os").path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else r"C:\Windows\Fonts\calibri.ttf"),
    "Times New Roman (Hivatalos klasszikus)": ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf' if __import__("os").path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else r"C:\Windows\Fonts\times.ttf"),
    "Verdana (Széles, jól olvasható)": ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf' if __import__("os").path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else r"C:\Windows\Fonts\verdana.ttf"),
    "Tahoma (Kompakt műszaki)": ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf' if __import__("os").path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else r"C:\Windows\Fonts\tahoma.ttf")
}

def alap_sablon() -> dict:
    return {
        "fejlec_hatter": "#0B2545", "kiemelo_szin": "#D4AF37", "szekcio_szin": "#0B2545",
        "tabla_fej_hatter": "#0B2545", "tabla_fej_szoveg": "#D4AF37", "zebra_hatter": "#F4F7FA",
        "kartya_hatter": "#F2F6FA", "lablec_vonal": "#D4AF37", "betutipus": "Arial (Modern szabványos)",
        "cim_meret": 13.5, "szoveg_meret": 8.6, "egyedi_focim": "", "fejlec_szlogen": "",
        "lablec_szoveg": "Készült a CL-AquaPipe Szabványos Kivitelezői Rendszerrel — Minden jog fenntartva.",
        "egyedi_zaradek": "", "mutat_oldalszam": True, "mutat_logo": True, "logo_pozicio": "Balra",
        "logo_szelesseg_mm": 45, "egyedi_logo_ut": "", "vizjel_tipus": "Nincs",
        "vizjel_szoveg": "CL-AQUAPIPE", "vizjel_kep_ut": "", "vizjel_atlatszosag": 14,
        "mutat_alairas": True, "mutat_zaradek": True
    }

def sablonok_betolt() -> dict:
    os.makedirs("Helyi_Adatbazis", exist_ok=True); os.makedirs(KEP_MAPPA, exist_ok=True)
    adat = json.load(open(SAB_FAJL, encoding="utf-8")) if os.path.exists(SAB_FAJL) else {}
    for dt in DOK_TIPUSOK:
        alap = alap_sablon()
        if dt in adat and isinstance(adat[dt], dict): alap.update(adat[dt])
        adat[dt] = alap
    return adat

def sablonok_ment(adat: dict):
    os.makedirs("Helyi_Adatbazis", exist_ok=True)
    json.dump(adat, open(SAB_FAJL, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def sablon_leker_cim_alapjan(dok_cim: str) -> dict:
    c = str(dok_cim or "").upper()
    kulcs = "Tételes Árajánlat"
    if "SZERZŐDÉS" in c: kulcs = "Vállalkozási Szerződés"
    elif "SOS" in c or "MUNKALAP" in c: kulcs = "SOS Hibaelhárítási Munkalap"
    elif "ÁTADÁS" in c or "JÓTÁLLÁS" in c: kulcs = "Műszaki Átadás-Átvételi Jegyzőkönyv"
    elif "MEGFELELŐSÉGI" in c or "NYILATKOZAT" in c: kulcs = "Kivitelezői Megfelelőségi Nyilatkozat"
    elif "NYOMÁSPRÓBA" in c: kulcs = "Nyomáspróba Jegyzőkönyv"
    elif "PÓTMUNKA" in c: kulcs = "Pótmunka Megrendelő"
    elif "SZTORNÓ" in c: kulcs = "Sztornó Bizonylat"
    try:
        if "_studio_elonezet_cfg" in st.session_state and st.session_state.get("_studio_elonezet_tipus") == kulcs:
            return st.session_state["_studio_elonezet_cfg"]
    except Exception: pass
    return sablonok_betolt().get(kulcs, alap_sablon())

def _fajl_biztonsagos_nev(dok_tipus: str, elotag: str, ext: str) -> str:
    tiszta = "".join(ch if ch.isalnum() else "_" for ch in dok_tipus)
    return os.path.join(KEP_MAPPA, f"{elotag}_{tiszta}.{ext}")

def render_pdf_arculat_studio():
    st.markdown("### 🎨 Interaktív PDF Dokumentum- és Arculat Stúdió (Élő Előnézettel)")
    st.caption("Minden dokumentumtípust külön-külön (vagy egyszerre az összeset) testreszabhatsz. A jobb oldalon élőben látod a kész PDF-et még mentés előtt!")
    osszes = sablonok_betolt()
    val_dok = st.selectbox("📑 Szerkesztendő dokumentumtípus kiválasztása:", DOK_TIPUSOK, key="pas_dok_sel")
    cfg = copy.deepcopy(osszes[val_dok])
    bal, jobb = st.columns([1.15, 1.0], gap="large")
    with bal:
        t_szin, t_betu, t_szov, t_kep = st.tabs(["🎨 Színek & Cellák", "🔤 Betűtípus", "📝 Fejléc, Lábléc & Szöveg", "🖼️ Logó & Vízjel"])
        with t_szin:
            c1, c2 = st.columns(2)
            cfg["fejlec_hatter"] = c1.color_picker("Fejléc háttérszín:", cfg["fejlec_hatter"], key="pas_c1")
            cfg["kiemelo_szin"] = c2.color_picker("Fejléc cím & kiemelő szín:", cfg["kiemelo_szin"], key="pas_c2")
            c3, c4 = st.columns(2)
            cfg["szekcio_szin"] = c3.color_picker("Szekciócím & keret szín:", cfg["szekcio_szin"], key="pas_c3")
            cfg["lablec_vonal"] = c4.color_picker("Lábléc elválasztó vonal:", cfg["lablec_vonal"], key="pas_c4")
            c5, c6 = st.columns(2)
            cfg["tabla_fej_hatter"] = c5.color_picker("Táblázat fejléc háttér:", cfg["tabla_fej_hatter"], key="pas_c5")
            cfg["tabla_fej_szoveg"] = c6.color_picker("Táblázat fejléc betűszín:", cfg["tabla_fej_szoveg"], key="pas_c6")
            c7, c8 = st.columns(2)
            cfg["kartya_hatter"] = c7.color_picker("Adatdobozok háttérszíne:", cfg["kartya_hatter"], key="pas_c7")
            cfg["zebra_hatter"] = c8.color_picker("Táblázat páros sor háttér:", cfg["zebra_hatter"], key="pas_c8")
        with t_betu:
            elerheto_f = [k for k, v in FONT_OPCIOK.items() if os.path.exists(v)] or list(FONT_OPCIOK.keys())
            akt_idx = elerheto_f.index(cfg["betutipus"]) if cfg["betutipus"] in elerheto_f else 0
            cfg["betutipus"] = st.selectbox("Dokumentum betűtípusa (Magyar Unicode):", elerheto_f, index=akt_idx, key="pas_font")
            b1, b2 = st.columns(2)
            cfg["cim_meret"] = b1.slider("Főcím betűméret (pt):", 11.0, 18.0, float(cfg["cim_meret"]), 0.5, key="pas_cm")
            cfg["szoveg_meret"] = b2.slider("Törzsszöveg betűméret (pt):", 7.5, 11.0, float(cfg["szoveg_meret"]), 0.2, key="pas_sm")
            el1, el2 = st.columns(2)
            cfg["mutat_alairas"] = el1.checkbox("✍️ Aláírás blokk megjelenítése", value=cfg["mutat_alairas"], key="pas_al")
            cfg["mutat_zaradek"] = el2.checkbox("📜 Záradékok megjelenítése", value=cfg["mutat_zaradek"], key="pas_zr")
        with t_szov:
            cfg["egyedi_focim"] = st.text_input("Egyedi dokumentum főcím (üres = alapértelmezett):", value=cfg["egyedi_focim"], key="pas_fc")
            cfg["fejlec_szlogen"] = st.text_input("Fejléc kiegészítő sor / szlogen:", value=cfg["fejlec_szlogen"], key="pas_szl")
            cfg["lablec_szoveg"] = st.text_input("Lábléc szöveg (törölhető vagy átírható):", value=cfg["lablec_szoveg"], key="pas_lb")
            cfg["egyedi_zaradek"] = st.text_area("Fix egyedi záradék / szöveg ezen a dokumentumon:", value=cfg["egyedi_zaradek"], height=80, key="pas_ez")
            cfg["mutat_oldalszam"] = st.checkbox("📄 Oldalszámozás megjelenítése a láblécben", value=cfg["mutat_oldalszam"], key="pas_osz")
        with t_kep:
            st.markdown("##### 🏢 Céges Logó Beállítása")
            lg1, lg2, lg3 = st.columns([1.0, 1.1, 1.2])
            cfg["mutat_logo"] = lg1.checkbox("Logó látható", value=cfg["mutat_logo"], key="pas_mlg")
            poz_op = ["Balra", "Jobbra", "Elrejtve"]
            cfg["logo_pozicio"] = lg2.selectbox("Pozíció:", poz_op, index=poz_op.index(cfg["logo_pozicio"]) if cfg["logo_pozicio"] in poz_op else 0, key="pas_lpoz")
            cfg["logo_szelesseg_mm"] = lg3.slider("Méret (mm):", 25, 95, int(cfg["logo_szelesseg_mm"]), key="pas_lsz")
            up_logo = st.file_uploader("Egyedi logó feltöltése ehhez a dokumentumhoz (PNG/JPG):", type=["png", "jpg", "jpeg"], key="pas_uplg")
            if up_logo is not None:
                cel = _fajl_biztonsagos_nev(val_dok, "logo", up_logo.name.split(".")[-1].lower())
                with open(cel, "wb") as f: f.write(up_logo.getvalue())
                cfg["egyedi_logo_ut"] = cel
                st.success("✅ Egyedi logó feltöltve az előnézetbe!")
            if cfg.get("egyedi_logo_ut") and os.path.exists(cfg["egyedi_logo_ut"]):
                if st.button("🗑️ Egyedi logó törlése (vissza a központi logóra)", key="pas_dellg"):
                    try: os.remove(cfg["egyedi_logo_ut"])
                    except Exception: pass
                    cfg["egyedi_logo_ut"] = ""; osszes[val_dok] = cfg; sablonok_ment(osszes); st.rerun()
            st.divider()
            st.markdown("##### 💧 Vízjel Beállítása")
            vz_op = ["Nincs", "Szöveges vízjel", "Képes vízjel"]
            cfg["vizjel_tipus"] = st.selectbox("Vízjel típusa:", vz_op, index=vz_op.index(cfg["vizjel_tipus"]) if cfg["vizjel_tipus"] in vz_op else 0, key="pas_vzt")
            if cfg["vizjel_tipus"] == "Szöveges vízjel":
                cfg["vizjel_szoveg"] = st.text_input("Vízjel szövege:", value=cfg["vizjel_szoveg"], key="pas_vzs")
            elif cfg["vizjel_tipus"] == "Képes vízjel":
                up_vz = st.file_uploader("Vízjel kép feltöltése (PNG/JPG):", type=["png", "jpg", "jpeg"], key="pas_upvz")
                if up_vz is not None:
                    cel_v = _fajl_biztonsagos_nev(val_dok, "vizjel", up_vz.name.split(".")[-1].lower())
                    with open(cel_v, "wb") as f: f.write(up_vz.getvalue())
                    cfg["vizjel_kep_ut"] = cel_v
                    st.success("✅ Vízjel kép feltöltve!")
            if cfg["vizjel_tipus"] != "Nincs":
                cfg["vizjel_atlatszosag"] = st.slider("Vízjel erőssége (%):", 5, 45, int(cfg["vizjel_atlatszosag"]), key="pas_vza")
                if st.button("🗑️ Vízjel törlése / kikapcsolása", key="pas_delvz"):
                    if cfg.get("vizjel_kep_ut") and os.path.exists(cfg["vizjel_kep_ut"]):
                        try: os.remove(cfg["vizjel_kep_ut"])
                        except Exception: pass
                    cfg["vizjel_kep_ut"] = ""; cfg["vizjel_tipus"] = "Nincs"; osszes[val_dok] = cfg; sablonok_ment(osszes); st.rerun()
        st.divider()
        g1, g2, g3 = st.columns(3)
        if g1.button("💾 Mentés erre a dokumentumra", type="primary", use_container_width=True, key="pas_save_one"):
            osszes[val_dok] = cfg; sablonok_ment(osszes)
            st.success(f"✅ A(z) '{val_dok}' arculata elmentve!")
        if g2.button("📋 Alkalmazás MINDEN dokumentumra", use_container_width=True, key="pas_save_all"):
            for k_dt in DOK_TIPUSOK:
                uj_c = copy.deepcopy(cfg); uj_c["egyedi_focim"] = ""; osszes[k_dt] = uj_c
            sablonok_ment(osszes)
            st.success("✅ Mind a 8 dokumentumtípusra alkalmazva!")
        if g3.button("🔄 Gyári alaphelyzet", use_container_width=True, key="pas_reset"):
            osszes[val_dok] = alap_sablon(); sablonok_ment(osszes); st.rerun()
    with jobb:
        st.markdown("#### 👁️ Élő PDF Előnézet (Mentés előtt)")
        st.session_state["_studio_elonezet_tipus"] = val_dok
        st.session_state["_studio_elonezet_cfg"] = cfg
        try:
            import dokumentumok as dok_m
            prof = st.session_state.get("profil", {"cegnev": "CL-AquaPipe Kft.", "szekhely": "6500 Baja, Minta u. 12.", "adoszam": "12345678-1-03", "telefon": "+36 30 123 4567", "email": "info@claquapipe.hu"})
            minta_adat = {"dok_cim": val_dok.upper(), "sorszam": "CLA-2026-MINTA", "datum": "2026.12.28.", "hivatkozas_fejlec": "Élő arculat-előnézet sablon", "profil_pillanatkep": prof, "ugyfel_nev": "Minta Megrendelő Kft.", "ugyfel_cim": "6500 Baja, Példa tér 4.", "ugyfel_adoszam": "87654321-2-03", "ugyfel_tel": "+36 30 987 6543", "ugyfel_email": "ugyfel@minta.hu", "ajanlat_targy": "Épületgépészeti ivóvíz- és fűtési rendszer kivitelezése", "tetelek": [{"Fázis": "1. Alapszerelés", "Típus": "Anyag", "Megnevezés": "Ötrétegű alumíniumbetétes cső 20x2 mm (szigetelt)", "Mennyiség": 45, "Egység": "fm", "Egységár": 1850, "Összesen": 83250}, {"Fázis": "1. Alapszerelés", "Típus": "Munkadíj", "Megnevezés": "Csőhálózat kiépítése, présidomos kötésekkel", "Mennyiség": 1, "Egység": "rendszer", "Egységár": 125000, "Összesen": 125000}], "vegosszeg": "208 250", "zaradek_szoveg": "A kivitelezés az MSZ EN 806 szabvány előírásai szerint készül."}
            pdf_buf = dok_m.general_hivatalos_dokumentum(minta_adat)
            p_doc = fitz.open(stream=pdf_buf.getvalue(), filetype="pdf")
            pix = p_doc[0].get_pixmap(dpi=135)
            st.image(pix.tobytes("png"), caption=f"Élő előnézet: {val_dok} (1. oldal)", use_container_width=True)
        except Exception as e:
            st.warning(f"Előnézet frissítés alatt: {e}")
