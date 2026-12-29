import kiszallas_kozponti as kk
import os
import json
from datetime import datetime
import streamlit as st
from fpdf import FPDF
import nyomasproba_modul as npm

def _profil_adat():
    return npm._profil_betolt()

def _mentes_csomagba(sb, cs: dict, uj_ssz: str, cim: str, pdf_nev: str, pdf_bytes: bytes):
    import kozos_motor as km
    os.makedirs("Mentett_PDF_Ajanlatok", exist_ok=True)
    with open(os.path.join("Mentett_PDF_Ajanlatok", pdf_nev), "wb") as f:
        f.write(pdf_bytes)

    cel_azon = cs.get("sorszam", uj_ssz)
    utv = f"csomagok/{cel_azon}/{pdf_nev}"
    try:
        if sb:
            km.biztonsagos_upload(sb, utv, pdf_bytes, "application/pdf")
    except Exception:
        pass

    cs.setdefault("dokumentumok", []).append({
        "cim": cim,
        "fajlnev": pdf_nev,
        "utvonal": utv,
        "datum": datetime.now().strftime("%Y.%m.%d.")
    })

    if os.path.exists("dokumentum_csomagok.json"):
        try:
            lista = json.load(open("dokumentum_csomagok.json", "r", encoding="utf-8"))
            for item in lista:
                if item.get("sorszam") == cel_azon:
                    item["dokumentumok"] = cs["dokumentumok"]
            json.dump(lista, open("dokumentum_csomagok.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        except Exception:
            pass
    try:
        if sb:
            km.csomag_hozzaad_vagy_frissit(sb, cs)
    except Exception:
        pass

def _pdf_fejlec(pdf: FPDF, cim: str, sorszam: str, jogszabaly: str):
    _fn_hu = npm._hu_font_init(pdf)
    prof = _profil_adat()
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_draw_color(212, 175, 55)
    pdf.set_line_width(0.8)
    pdf.line(0, 34, 210, 34)

    pdf.set_xy(12, 8)
    pdf.set_text_color(212, 175, 55)
    pdf.set_font(_fn_hu, "B", 14)
    pdf.cell(125, 7, npm._pdf_szoveg(cim), ln=False)
    pdf.set_font(_fn_hu, "B", 10)
    pdf.cell(60, 7, npm._pdf_szoveg(f"Sorszám: {sorszam}"), align="R", ln=True)

    pdf.set_x(12)
    pdf.set_text_color(226, 232, 240)
    pdf.set_font(_fn_hu, "", 9)
    pdf.cell(125, 6, npm._pdf_szoveg(f"Kivitelező: {prof['cegnev']} | Adószám: {prof['adoszam']}"), ln=False)
    pdf.cell(60, 6, npm._pdf_szoveg(f"Dátum: {datetime.now().strftime('%Y.%m.%d.')}"), align="R", ln=True)

    pdf.set_x(12)
    pdf.cell(185, 5, npm._pdf_szoveg(f"Jogszabályi hivatkozás: {jogszabaly}"), ln=True)
    pdf.ln(10)
    pdf.set_text_color(15, 23, 42)
def _alairas_blokk_pdf(pdf: FPDF, vall_png: bytes, megr_png: bytes):
    _fn_hu = npm._hu_font_init(pdf)
    pdf.ln(4)
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(212, 175, 55)
    pdf.set_font(_fn_hu, "B", 10)
    pdf.cell(186, 7, npm._pdf_szoveg("  DIGITÁLIS ALÁÍRÁSOK ÉS HITELESÍTÉS"), border="L", ln=True, fill=True)
    pdf.ln(3)
    y_sig = pdf.get_y()
    pdf.rect(14, y_sig, 84, 26)
    pdf.rect(110, y_sig, 84, 26)
    for idx, sb_img in enumerate([vall_png, megr_png]):
        if sb_img:
            tmp = f"_tmp_jo_sig_{idx}.png"
            with open(tmp, "wb") as f:
                f.write(sb_img)
            pdf.image(tmp, x=24 if idx == 0 else 120, y=y_sig + 2, w=64, h=20)
            os.remove(tmp)
    pdf.set_y(y_sig + 27)
    pdf.set_font(_fn_hu, "", 8.5)
    pdf.cell(96, 5, npm._pdf_szoveg("Vállalkozó / Kivitelező (Felelős műszaki vezető)"), align="C")
    pdf.cell(90, 5, npm._pdf_szoveg("Megrendelő / Építtető"), align="C", ln=True)

def megfelelosegi_nyilatkozat_urlap(sb, cs: dict):
    ny_ssz = cs.get("sorszam", "")
    u = cs.get("ugyfel", {})
    cim_alap = f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", ")

    c_fej, c_bez = st.columns([5, 1])
    c_fej.markdown("### 📜 Kivitelezői Megfelelőségi Nyilatkozat (191/2009. (IX. 15.) Korm. rendelet 14. §)")
    if c_bez.button("❌ Bezárás", key=f"mn_close_{ny_ssz}", use_container_width=True):
        st.session_state["aldok_mod"] = None
        st.rerun()
    st.info(f"Kapcsolt projekt-dosszié: **{ny_ssz}** | Megrendelő: **{u.get('nev', '')}**")

    c1, c2 = st.columns(2)
    megr_nev = c1.text_input("Megrendelő / Építtető neve:", value=u.get("nev", ""), key=f"mn_nev_{ny_ssz}")
    helyszin = c2.text_input("Építési munkavégzés helyszíne:", value=cim_alap, key=f"mn_hely_{ny_ssz}")

    c3, c4 = st.columns(2)
    fmv_nev = c3.text_input("Felelős műszaki vezető / Kivitelező neve:", value=_profil_adat()["cegnev"], key=f"mn_fmv_{ny_ssz}")
    fmv_szam = c4.text_input("Névjegyzéki / Vállalkozói nyilvántartási szám:", value="", key=f"mn_nyilv_{ny_ssz}")

    munka_leiras = st.text_area(
        "Elvégzett épületgépészeti kivitelezési tevékenység megnevezése:",
        value="Épületen belüli hideg- és melegvíz-ellátó, szennyvíz-elvezető és fűtési csőhálózat, valamint szerelvények szakszerű kivitelezése és üzemi próbája.",
        key=f"mn_leir_{ny_ssz}"
    )
    c5, c6 = st.columns(2)
    alap_dok_mn = c5.text_input("Alapdokumentum / Szerződés hivatkozás:", value=ny_ssz, key=f"mn_alap_{ny_ssz}")
    jogszab_mn = c6.text_input("Jogszabályi hivatkozás:", value="191/2009. (IX. 15.) Korm. rendelet 14. §", key=f"mn_jog_{ny_ssz}")

    nyilatkozat_szoveg_inp = st.text_area(
        "Törvényi megfelelőségi nyilatkozat és beépített termékek (DoP / CE) szövege (szabadon szerkeszthető):",
        value=(
            "Alulírott kivitelező felelősségem tudatában kijelentem, hogy a fenti létesítményben elvégzett "
            "épületgépészeti kivitelezési munkákat a vonatkozó jogszabályok, az országos építési követelmények (OTÉK), "
            "a szakmai és biztonsági szabványok (MSZ / MBSZ), valamint a kivitelezési dokumentáció előírásainak "
            "megfelelően végeztem el. Minden beépített csővezeték, idom, szerelvény és berendezés rendelkezik érvényes "
            "Teljesítménynyilatkozattal (DoP) és CE-jelöléssel, a gyártói előírásoknak megfelelően került beépítésre. "
            "A rendszer rendeltetésszerű és biztonságos használatra alkalmas."
        ),
        height=130,
        key=f"mn_nyilszov_{ny_ssz}"
    )

    a1, a2 = st.columns(2)
    with a1:
        vall_chk = st.checkbox("Mentett vállalkozói aláírás beillesztése", value=os.path.exists("vallalkozo_alairas.png"), key=f"mn_vchk_{ny_ssz}")
    with a2:
        megr_sig = npm._erintokepernyos_alairas_pad(f"mn_megr_{ny_ssz}")

    if st.button("📄 Kivitelezői Megfelelőségi Nyilatkozat Generálása & Dossziéba Mentése", type="primary", use_container_width=True, key=f"mn_gen_{ny_ssz}"):
        ssz = f"{ny_ssz}-NYIL{datetime.now().strftime('%H%M')}"
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.add_page()
        _pdf_fejlec(pdf, "KIVITELEZŐI MEGFELELŐSÉGI NYILATKOZAT", ssz, jogszab_mn)

        pdf.set_font(_fn_hu, "B", 10)
        pdf.cell(186, 7, npm._pdf_szoveg("1. ÉPÍTÉSI MUNKAVÉDELMI ÉS LÉTESÍTMÉNY ADATOK"), ln=True)
        pdf.set_font(_fn_hu, "", 9.5)
        pdf.cell(186, 6, npm._pdf_szoveg(f"Megrendelő / Építtető: {megr_nev}"), ln=True)
        pdf.cell(186, 6, npm._pdf_szoveg(f"Munkavégzés pontos címe: {helyszin}"), ln=True)
        pdf.cell(186, 6, npm._pdf_szoveg(f"Kivitelező / Felelős műszaki vezető: {fmv_nev} (Nyilv. szám: {fmv_szam or '-'}) | Alapdok.: {alap_dok_mn}"), ln=True)
        pdf.ln(3)

        pdf.set_font(_fn_hu, "B", 10)
        pdf.cell(186, 7, npm._pdf_szoveg("2. ELVÉGZETT KIVITELEZÉSI TEVÉKENYSÉG"), ln=True)
        pdf.set_font(_fn_hu, "", 9.5)
        pdf.multi_cell(186, 5.5, npm._pdf_szoveg(munka_leiras))
        pdf.ln(3)

        pdf.set_font(_fn_hu, "B", 10)
        pdf.cell(186, 7, npm._pdf_szoveg("3. TÖRVÉNYI NYILATKOZAT (191/2009. Korm. rendelet 14. §)"), ln=True)
        pdf.set_font(_fn_hu, "", 9.5)
        pdf.multi_cell(186, 5.5, npm._pdf_szoveg(nyilatkozat_szoveg_inp))

        vall_png = open("vallalkozo_alairas.png", "rb").read() if (vall_chk and os.path.exists("vallalkozo_alairas.png")) else None
        _alairas_blokk_pdf(pdf, vall_png, megr_sig)

        pdf_bytes = bytes(pdf.output())
        pdf_nev = f"{ssz}_Kivitelezoi_Megfelelosegi_Nyilatkozat.pdf"
        _mentes_csomagba(sb, cs, ssz, f"Kivitelezői Megfelelőségi Nyilatkozat ({ssz})", pdf_nev, pdf_bytes)
        st.success(f"✅ Kivitelezői Megfelelőségi Nyilatkozat ({ssz}) elkészült és bekerült a dossziéba!")
        npm._pdf_oldalkep_mutat(pdf_bytes)
        st.download_button("⬇️ Nyilatkozat Letöltése (PDF)", data=pdf_bytes, file_name=pdf_nev, mime="application/pdf", use_container_width=True)

def teljesitesigazolas_urlap(sb, cs: dict):
    ny_ssz = cs.get("sorszam", "")
    u = cs.get("ugyfel", {})
    cim_alap = f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", ")
    osszeg_alap = int(cs.get("vegosszeg", 0) or 0)

    c_fej, c_bez = st.columns([5, 1])
    c_fej.markdown("### ✍️ Munkalap & Kétoldalú Teljesítésigazolás (Ptk. 6:247. § & Áfa tv.)")
    if c_bez.button("❌ Bezárás", key=f"ti_close_{ny_ssz}", use_container_width=True):
        st.session_state["aldok_mod"] = None
        st.rerun()
    st.info(f"Kapcsolt projekt-dosszié: **{ny_ssz}** | Végösszeg: **{osszeg_alap:,} Ft**".replace(",", " "))

    t1, t2 = st.columns(2)
    megr_nev = t1.text_input("Megrendelő neve:", value=u.get("nev", ""), key=f"ti_nev_{ny_ssz}")
    helyszin = t2.text_input("Teljesítés helyszíne:", value=cim_alap, key=f"ti_hely_{ny_ssz}")

    t3, t4, t5 = st.columns(3)
    telj_datum = t3.text_input("Teljesítés időpontja:", value=datetime.now().strftime("%Y.%m.%d."), key=f"ti_dat_{ny_ssz}")
    vegosszeg = t4.number_input("Igazolt teljesítés összege (Ft):", value=osszeg_alap, step=1000, key=f"ti_ossz_{ny_ssz}")
    afa_mod = t5.selectbox("Összeg jellege:", ["Bruttó (ÁFA-val)", "Nettó (+ ÁFA)", "Alanyi adómentes (AAM)"], key=f"ti_afa_{ny_ssz}")

    t6, t7 = st.columns(2)
    alap_dok_ti = t6.text_input("Alapdokumentum / Szerződés sorszáma:", value=ny_ssz, key=f"ti_alap_{ny_ssz}")
    jogszab_ti = t7.text_input("Jogszabályi hivatkozás:", value="Ptk. 6:247. § és 2007. évi CXXVII. tv. (Áfa tv.)", key=f"ti_jog_{ny_ssz}")

    elvegzett = st.text_area(
        "Elvégzett munkák és beépített anyagok részletes leírása (szabadon szerkeszthető):",
        value=f"A {ny_ssz} számú árajánlat / vállalkozási szerződés szerinti épületgépészeti munkálatok teljes körű, hiba- és hiánymentes elvégzése.",
        key=f"ti_munk_{ny_ssz}"
    )
    zaradek_ti = st.text_area(
        "Átvételi és teljesítési záradék szövege (szabadon szerkeszthető):",
        value=(
            "Megrendelő jelen munkalap és teljesítésigazolás aláírásával elismeri, hogy a Vállalkozó a fenti "
            "munkálatokat szerződésszerűen, első osztályú minőségben, hiba- és hiánymentesen elvégezte, a munkaterületet "
            "tisztán átadta. Jelen okirat a Vállalkozó számlakiállításának jogszerű alapját képezi."
        ),
        height=100,
        key=f"ti_zar_{ny_ssz}"
    )

    a1, a2 = st.columns(2)
    with a1:
        vall_chk = st.checkbox("Mentett vállalkozói aláírás beillesztése", value=os.path.exists("vallalkozo_alairas.png"), key=f"ti_vchk_{ny_ssz}")
    with a2:
        megr_sig = npm._erintokepernyos_alairas_pad(f"ti_megr_{ny_ssz}")

    if st.button("📄 Munkalap & Teljesítésigazolás Generálása & Dossziéba Mentése", type="primary", use_container_width=True, key=f"ti_gen_{ny_ssz}"):
        ssz = f"{ny_ssz}-TIG{datetime.now().strftime('%H%M')}"
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.add_page()
        _pdf_fejlec(pdf, "MUNKALAP ÉS TELJESÍTÉSIGAZOLÁS", ssz, jogszab_ti)

        pdf.set_font(_fn_hu, "B", 10)
        pdf.cell(186, 7, npm._pdf_szoveg("1. SZERZŐDŐ FELEK ÉS TELJESÍTÉS ADATAI"), ln=True)
        pdf.set_font(_fn_hu, "", 9.5)
        pdf.cell(186, 6, npm._pdf_szoveg(f"Megrendelő: {megr_nev}"), ln=True)
        pdf.cell(186, 6, npm._pdf_szoveg(f"Teljesítés helyszíne: {helyszin}"), ln=True)
        pdf.cell(93, 6, npm._pdf_szoveg(f"Teljesítés dátuma: {telj_datum}"), ln=False)
        pdf.cell(93, 6, npm._pdf_szoveg(f"Alapdokumentum: {alap_dok_ti}"), ln=True)
        pdf.ln(3)

        pdf.set_font(_fn_hu, "B", 10)
        pdf.cell(186, 7, npm._pdf_szoveg("2. ELVÉGZETT MUNKÁK LEÍRÁSA"), ln=True)
        pdf.set_font(_fn_hu, "", 9.5)
        pdf.multi_cell(186, 5.5, npm._pdf_szoveg(elvegzett))
        pdf.ln(3)

        pdf.set_fill_color(220, 252, 231)
        pdf.set_text_color(22, 101, 52)
        pdf.set_font(_fn_hu, "B", 11)
        ossz_str = f"{int(vegosszeg):,} Ft".replace(",", " ")
        pdf.cell(186, 10, npm._pdf_szoveg(f"IGAZOLT TELJESÍTÉS ÉRTÉKE: {ossz_str} ({afa_mod})"), border=1, ln=True, align="C", fill=True)
        pdf.set_text_color(15, 23, 42)
        pdf.ln(3)

        pdf.set_font(_fn_hu, "", 9.5)
        pdf.multi_cell(186, 5.5, npm._pdf_szoveg(zaradek_ti))

        vall_png = open("vallalkozo_alairas.png", "rb").read() if (vall_chk and os.path.exists("vallalkozo_alairas.png")) else None
        _alairas_blokk_pdf(pdf, vall_png, megr_sig)

        pdf_bytes = bytes(pdf.output())
        pdf_nev = f"{ssz}_Munkalap_Teljesitesigazolas.pdf"
        _mentes_csomagba(sb, cs, ssz, f"Munkalap & Teljesítésigazolás ({ssz})", pdf_nev, pdf_bytes)
        st.success(f"✅ Munkalap & Teljesítésigazolás ({ssz}) elkészült és bekerült a dossziéba!")
        npm._pdf_oldalkep_mutat(pdf_bytes)
        st.download_button("⬇️ Teljesítésigazolás Letöltése (PDF)", data=pdf_bytes, file_name=pdf_nev, mime="application/pdf", use_container_width=True)
