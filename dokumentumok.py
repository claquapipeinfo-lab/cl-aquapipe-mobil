
import io
import os
import fitz

def jelolonegyzet(pipa: bool, szoveg: str) -> str:
    return f"[ X ]  {szoveg}" if pipa else f"[   ]  {szoveg}"

def _biztonsagos_int(ertek) -> int:
    try:
        return int(float(str(ertek or 0).replace(" ", "").replace(",", ".")))
    except Exception:
        return 0

def _get_font():
    for ut in [r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(ut):
            return "f_reg", ut
    return "helv", None

def _uj_oldal_fejlec(doc, cim: str, sorszam: str, datum: str, hivatkozas: str = ""):
    page = doc.new_page(width=595, height=842)
    fn, fut = _get_font()
    if fut:
        page.insert_font(fontname=fn, fontfile=fut)

    # Sötétkék fejléc sáv + arany szegély
    page.draw_rect(fitz.Rect(0, 0, 595, 86), color=(0.04, 0.15, 0.27), fill=(0.04, 0.15, 0.27))
    page.draw_line((0, 86), (595, 86), color=(0.83, 0.69, 0.22), width=2.5)

    if os.path.exists("logo.png"):
        try:
            page.insert_image(fitz.Rect(28, 12, 92, 74), filename="logo.png", keep_proportion=True)
        except Exception:
            pass

    page.insert_text((105, 36), cim.upper(), fontsize=13.5, fontname=fn, color=(0.83, 0.69, 0.22))
    page.insert_text((105, 56), f"Dokumentum sorszáma: {sorszam}   |   Kiállítás dátuma: {datum}", fontsize=9.5, fontname=fn, color=(1, 1, 1))
    if hivatkozas:
        page.insert_text((105, 72), hivatkozas, fontsize=8.5, fontname=fn, color=(0.95, 0.85, 0.45))
    return page, fn, 104

def _szoveg_blokk_ir(doc, page, fn: str, y: float, szoveg: str, fsize: float = 9.5, szin=(0.1, 0.12, 0.16), x_bal: float = 36, max_kar: int = 92, labjegyzet: str = ""):
    for nyers_sor in str(szoveg or "").split("\n"):
        if not nyers_sor.strip():
            y += 7
            continue
        szavak = nyers_sor.split(" ")
        akt = ""
        for sz in szavak:
            if len(akt) + len(sz) + 1 <= max_kar:
                akt = f"{akt} {sz}".strip()
            else:
                if y > 775:
                    _labjegyzet_ir(page, fn, labjegyzet)
                    page, fn, y = _uj_oldal_fejlec(doc, "FOLYTATÁS — HIVATALOS MELLÉKLET", "", "")
                page.insert_text((x_bal, y), akt, fontsize=fsize, fontname=fn, color=szin)
                y += fsize + 4.2
                akt = sz
        if akt:
            if y > 775:
                _labjegyzet_ir(page, fn, labjegyzet)
                page, fn, y = _uj_oldal_fejlec(doc, "FOLYTATÁS — HIVATALOS MELLÉKLET", "", "")
            page.insert_text((x_bal, y), akt, fontsize=fsize, fontname=fn, color=szin)
            y += fsize + 4.2
    return page, y

def _labjegyzet_ir(page, fn: str, labjegyzet: str):
    page.draw_line((36, 795), (559, 795), color=(0.83, 0.69, 0.22), width=1.0)
    alap_lab = "Készült a CL-AquaPipe Szabványos Kivitelezői Rendszerrel — Minden jog fenntartva."
    page.insert_text((36, 809), labjegyzet if labjegyzet else alap_lab, fontsize=8.0, fontname=fn, color=(0.35, 0.38, 0.42))
def general_hivatalos_dokumentum(adat: dict) -> io.BytesIO:
    doc = fitz.open()
    cim = adat.get("dok_cim", "HIVATALOS DOKUMENTUM")
    sorszam = adat.get("sorszam", "")
    datum = adat.get("datum", "")
    hiv = adat.get("hivatkozas_fejlec", "")
    lab = adat.get("labjegyzet", "")
    prof = adat.get("profil_pillanatkep", {})

    page, fn, y = _uj_oldal_fejlec(doc, cim, sorszam, datum, hiv)

    # 1. VÁLLALKOZÓI ÉS MEGRENDELŐI ADATBLOKK (KÉT OSZLOPBAN)
    page.draw_rect(fitz.Rect(36, y, 290, y + 118), color=(0.04, 0.15, 0.27), fill=(0.96, 0.97, 0.99), width=1)
    page.draw_rect(fitz.Rect(305, y, 559, y + 118), color=(0.04, 0.15, 0.27), fill=(0.96, 0.97, 0.99), width=1)

    szekhely = prof.get("szekhely") or prof.get("cim") or ""
    nyilv = prof.get("nyilvantartasi_szam") or prof.get("evny") or ""

    page.insert_text((44, y + 15), "VÁLLALKOZÓ / KIVITELEZŐ ADATAI:", fontsize=9.5, fontname=fn, color=(0.04, 0.15, 0.27))
    v_sorok = [
        f"Név: {prof.get('cegnev', '')}",
        f"Székhely: {szekhely}",
        f"Adószám: {prof.get('adoszam', '')} | Nyilv.: {nyilv}",
        f"Bankszámla: {prof.get('bankszamla', '')}",
        f"Felelős: {prof.get('felelos_nev', '')} ({prof.get('igazolvany_szam', '')})",
        f"Elérhetőség: {prof.get('telefon', '')} | {prof.get('email', '')}"
    ]
    vy = y + 30
    for vs in v_sorok:
        page.insert_text((44, vy), vs[:52], fontsize=8.2, fontname=fn, color=(0.12, 0.14, 0.18))
        vy += 13

    page.insert_text((313, y + 15), "MEGRENDELŐ / ÜGYFÉL ADATAI:", fontsize=9.5, fontname=fn, color=(0.04, 0.15, 0.27))
    m_sorok = [
        f"Név: {adat.get('ugyfel_nev', '')}",
        f"Helyszín / Cím: {adat.get('ugyfel_cim', '')}",
        f"Telefonszám: {adat.get('ugyfel_tel', '')}",
        f"E-mail cím: {adat.get('ugyfel_email', '')}",
        f"Adószám: {adat.get('ugyfel_adoszam', '-')}",
        f"Fizetési mód: {adat.get('fizetes', 'Készpénz / Átutalás')}"
    ]
    my = y + 30
    for ms in m_sorok:
        page.insert_text((313, my), ms[:52], fontsize=8.2, fontname=fn, color=(0.12, 0.14, 0.18))
        my += 13

    y += 128
    szakma_txt = adat.get("szakma_blokk", "")
    if szakma_txt:
        page, y = _szoveg_blokk_ir(doc, page, fn, y, f"Vállalkozó tevékenységi körei: {szakma_txt}", fsize=8.5, szin=(0.04, 0.15, 0.27), labjegyzet=lab)
        y += 4
    # 2. TÉTELES KÖLTSÉGVETÉS / MUNKATÉTELEK (HA VANNAK)
    tetelek = adat.get("tetelek", [])
    if tetelek:
        page.draw_rect(fitz.Rect(36, y, 559, y + 18), color=(0.04, 0.15, 0.27), fill=(0.04, 0.15, 0.27))
        page.insert_text((42, y + 13), "Típus", fontsize=8.5, fontname=fn, color=(0.83, 0.69, 0.22))
        page.insert_text((105, y + 13), "Megnevezés", fontsize=8.5, fontname=fn, color=(0.83, 0.69, 0.22))
        page.insert_text((385, y + 13), "Menny.", fontsize=8.5, fontname=fn, color=(0.83, 0.69, 0.22))
        page.insert_text((435, y + 13), "Egységár", fontsize=8.5, fontname=fn, color=(0.83, 0.69, 0.22))
        page.insert_text((500, y + 13), "Összesen", fontsize=8.5, fontname=fn, color=(0.83, 0.69, 0.22))
        y += 22
        for it in tetelek:
            if y > 740:
                _labjegyzet_ir(page, fn, lab)
                page, fn, y = _uj_oldal_fejlec(doc, f"{cim} (Folytatás)", sorszam, datum, hiv)
            page.insert_text((42, y + 10), str(it.get("Típus", ""))[:10], fontsize=8.5, fontname=fn)
            page.insert_text((105, y + 10), str(it.get("Megnevezés", ""))[:48], fontsize=8.5, fontname=fn)
            egys = str(it.get("Egység", "db"))
            egyseg_ar = _biztonsagos_int(it.get("Egységár", 0))
            osszesen_ar = _biztonsagos_int(it.get("Összesen", 0))
            page.insert_text((368, y + 10), f"{it.get('Mennyiség', 1)} {egys}"[:13], fontsize=8.0, fontname=fn)
            page.insert_text((435, y + 10), f"{egyseg_ar:,} Ft/{egys[:5]}".replace(",", " "), fontsize=7.8, fontname=fn)
            page.insert_text((500, y + 10), f"{osszesen_ar:,} Ft".replace(",", " "), fontsize=8.5, fontname=fn)
            page.draw_line((36, y + 14), (559, y + 14), color=(0.88, 0.90, 0.92), width=0.6)
            y += 17

        y += 6
        page.draw_rect(fitz.Rect(330, y, 559, y + 22), color=(0.83, 0.69, 0.22), fill=(0.98, 0.96, 0.90), width=1.2)
        page.insert_text((338, y + 15), f"MINDÖSSZESEN:  {adat.get('vegosszeg', '0')} Ft", fontsize=10.5, fontname=fn, color=(0.04, 0.15, 0.27))
        y += 32

    # 3. SZAKMASPECIFIKUS ZÁRADÉKOK, JELÖLŐNÉGYZETEK ÉS MEGJEGYZÉS
    torzs = adat.get("torzs_szoveg", "")
    if torzs:
        page, y = _szoveg_blokk_ir(doc, page, fn, y, torzs, fsize=9.0, labjegyzet=lab)

    # 4. KÉTOLDALI ALÁÍRÁSI BLOKK
    if y > 685:
        _labjegyzet_ir(page, fn, lab)
        page, fn, y = _uj_oldal_fejlec(doc, f"{cim} — ALÁÍRÁSOK", sorszam, datum, hiv)
    y += 16
    if adat.get("ugyfel_alairas") and os.path.exists(adat["ugyfel_alairas"]):
        try:
            page.insert_image(fitz.Rect(55, y, 215, y + 52), filename=adat["ugyfel_alairas"], keep_proportion=True)
        except Exception:
            pass
    if adat.get("vallalkozo_alairas") and os.path.exists(adat["vallalkozo_alairas"]):
        try:
            page.insert_image(fitz.Rect(365, y, 525, y + 52), filename=adat["vallalkozo_alairas"], keep_proportion=True)
        except Exception:
            pass
    y += 56
    page.draw_line((45, y), (235, y), color=(0.2, 0.2, 0.2), width=1)
    page.draw_line((355, y), (545, y), color=(0.2, 0.2, 0.2), width=1)
    page.insert_text((85, y + 13), "Megrendelő / Ügyfél aláírása", fontsize=8.5, fontname=fn)
    page.insert_text((395, y + 13), "Vállalkozó / Kivitelező aláírása", fontsize=8.5, fontname=fn)

    _labjegyzet_ir(page, fn, lab)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    buf.seek(0)
    return buf

def general_fotodokumentacio_pdf(adat: dict, fotok: list, fazis_cim: str = "HELYSZÍNI FOTÓDOKUMENTÁCIÓ") -> io.BytesIO:
    doc = fitz.open()
    sorszam = adat.get("sorszam", "")
    datum = adat.get("datum", "")
    lab = adat.get("labjegyzet", "")
    page, fn, y = _uj_oldal_fejlec(doc, f"FOTÓDOKUMENTÁCIÓ — {fazis_cim}", sorszam, datum)

    page.insert_text((36, y), f"Ügyfél: {adat.get('ugyfel_nev', '')}   |   Helyszín: {adat.get('ugyfel_cim', '')}", fontsize=10, fontname=fn, color=(0.04, 0.15, 0.27))
    y += 20

    for idx, fk in enumerate(fotok):
        if y > 560:
            _labjegyzet_ir(page, fn, lab)
            page, fn, y = _uj_oldal_fejlec(doc, f"FOTÓDOKUMENTÁCIÓ — {fazis_cim}", sorszam, datum)
        page.insert_text((36, y), f"{idx + 1}. {fk.get('nev', 'Helyszíni felvétel')}", fontsize=10, fontname=fn, color=(0.04, 0.15, 0.27))
        y += 8
        try:
            page.insert_image(fitz.Rect(36, y, 360, y + 195), stream=fk["bytes"], keep_proportion=True)
            y += 212
        except Exception:
            y += 18

    _labjegyzet_ir(page, fn, lab)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    buf.seek(0)
    return buf