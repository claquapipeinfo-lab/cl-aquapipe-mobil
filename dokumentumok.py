import io
import os
import textwrap
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors

CEG_NEV = "Szabó László Egyéni Vállalkozó (CL-AquaPipe)"
CEG_CIM = "2545 Dunaalmás, Hunyadi u. 29."
CEG_ADOSZAM = "92285398-1-31 (Alanyi adómentes – AAM)"
CEG_EVNY = "62679192"
CEG_BANKSZAMLA = "10300002-10598002-49010010"
CEG_KAMARA = "KEMKIK / NAV"
CEG_TEL = "+36 30 657 5044"
CEG_EMAIL = "claquapipe.info@gmail.com"
CEG_WEB = "www.claquapipe.hu"
LOGO_FAJL = "logo.png"

SZIN_KÉK = colors.HexColor("#0B2545")
SZIN_ARANY = colors.HexColor("#C9A227")
SZIN_KÁRTYA_BG = colors.HexColor("#F8FAFC")
SZIN_KÁRTYA_KERET = colors.HexColor("#E2E8F0")
SZIN_SZÖVEG = colors.HexColor("#1E293B")
SZIN_HALVÁNY = colors.HexColor("#64748B")

def _jel(allapot):
    return "[X]" if allapot else "[   ]"

class TobbOldalasDok:
    def __init__(self, cim, alszoveg, sorszam_cimke):
        self.buffer = io.BytesIO()
        self.c = canvas.Canvas(self.buffer, pagesize=A4)
        self.sz, self.m = A4
        self.cim = cim
        self.alszoveg = alszoveg
        self.sorszam_cimke = sorszam_cimke
        self.fn = "Helvetica"
        self.fb = "Helvetica-Bold"
        if os.path.exists("C:\\Windows\\Fonts\\arial.ttf") and os.path.exists("C:\\Windows\\Fonts\\arialbd.ttf"):
            pdfmetrics.registerFont(TTFont("ArialHU", "C:\\Windows\\Fonts\\arial.ttf"))
            pdfmetrics.registerFont(TTFont("ArialHU-Bold", "C:\\Windows\\Fonts\\arialbd.ttf"))
            self.fn = "ArialHU"
            self.fb = "ArialHU-Bold"
        self._fejlec_es_lablec(elso_oldal=True)
        self.y = self.m - 98

    def _fejlec_es_lablec(self, elso_oldal=True):
        c, sz, m = self.c, self.sz, self.m
        if os.path.exists(LOGO_FAJL):
            try:
                c.saveState()
                c.setFillAlpha(0.04)
                c.drawImage(LOGO_FAJL, (sz - 420) / 2, (m - 420) / 2 - 20, width=420, height=420, preserveAspectRatio=True, mask='auto')
                c.restoreState()
            except Exception:
                pass

        if elso_oldal:
            c.setFillColor(SZIN_KÉK)
            c.rect(0, m - 80, sz, 80, fill=1, stroke=0)
            c.setFillColor(SZIN_ARANY)
            c.rect(0, m - 82.5, sz, 2.5, fill=1, stroke=0)
            c.setFillColor(colors.white)
            c.setFont(self.fb, 13.5)
            c.drawString(40, m - 28, self.cim)
            c.setFont(self.fn, 8.4)
            c.setFillColor(colors.HexColor("#E6C65C"))
            c.drawString(40, m - 42, self.alszoveg)
            c.setFillColor(colors.HexColor("#CBD5E1"))
            c.setFont(self.fn, 7.6)
            c.drawString(40, m - 58, f"Tel: {CEG_TEL}   •   E-mail: {CEG_EMAIL}   •   Web: {CEG_WEB}")
            c.setFillColor(colors.white)
            c.setFont(self.fb, 7.9)
            c.drawString(40, m - 71, self.sorszam_cimke)
            if os.path.exists(LOGO_FAJL):
                try:
                    c.drawImage(LOGO_FAJL, sz - 106, m - 75, width=62, height=60, preserveAspectRatio=True, mask='auto')
                except Exception:
                    pass
        else:
            c.setFillColor(SZIN_KÉK)
            c.rect(0, m - 42, sz, 42, fill=1, stroke=0)
            c.setFillColor(SZIN_ARANY)
            c.rect(0, m - 44, sz, 2, fill=1, stroke=0)
            c.setFillColor(colors.white)
            c.setFont(self.fb, 10.5)
            c.drawString(40, m - 22, f"{self.cim} (Folytatás)")
            c.setFont(self.fn, 7.6)
            c.setFillColor(colors.HexColor("#E6C65C"))
            c.drawString(40, m - 34, self.sorszam_cimke)

        c.setStrokeColor(SZIN_KÁRTYA_KERET)
        c.setLineWidth(0.6)
        c.line(40, 32, sz - 40, 32)
        c.setFont(self.fn, 6.9)
        c.setFillColor(SZIN_HALVÁNY)
        c.drawString(40, 20, f"{CEG_NEV}  •  {CEG_CIM}  •  EVNY: {CEG_EVNY}  •  Adószám: {CEG_ADOSZAM}  •  {CEG_WEB}")

    def uj_oldal(self):
        self.c.showPage()
        self._fejlec_es_lablec(elso_oldal=False)
        self.y = self.m - 62

    def hely_ellenorzes(self, szukseges_magassag):
        if self.y - szukseges_magassag < 52:
            self.uj_oldal()

    def szekcio(self, szoveg):
        self.hely_ellenorzes(34)
        self.c.setFillColor(SZIN_ARANY)
        self.c.roundRect(40, self.y - 2, 3, 11.5, 1.5, fill=1, stroke=0)
        self.c.setFillColor(SZIN_KÉK)
        self.c.setFont(self.fb, 9.1)
        self.c.drawString(49, self.y, szoveg)
        self.c.setStrokeColor(SZIN_KÁRTYA_KERET)
        self.c.setLineWidth(0.7)
        self.c.line(40, self.y - 5.5, self.sz - 40, self.y - 5.5)
        self.c.setFillColor(SZIN_SZÖVEG)
        self.y -= 17

    def sor_ir(self, szoveg, x=44, meret=8.2, felkover=False, szin=SZIN_SZÖVEG, lep=13.5):
        self.hely_ellenorzes(lep + 4)
        self.c.setFont(self.fb if felkover else self.fn, meret)
        self.c.setFillColor(szin)
        self.c.drawString(x, self.y, szoveg)
        self.y -= lep

    def felek_blokk(self, adatok):
        self.szekcio("1. SZERZŐDŐ FELEK ADATAI ÉS MUNKAVÉGZÉS HELYSZÍNE")
        doboz_w = (self.sz - 92) / 2
        doboz_h = 84
        self.hely_ellenorzes(doboz_h + 10)
        c = self.c
        c.setStrokeColor(SZIN_KÁRTYA_KERET)
        c.setLineWidth(0.75)
        c.setFillColor(SZIN_KÁRTYA_BG)
        c.roundRect(40, self.y - doboz_h + 6, doboz_w, doboz_h, 6, fill=1, stroke=1)
        c.roundRect(52 + doboz_w, self.y - doboz_h + 6, doboz_w, doboz_h, 6, fill=1, stroke=1)

        bx = 48
        c.setFillColor(SZIN_KÉK)
        c.setFont(self.fb, 8.2)
        c.drawString(bx, self.y - 6, "VÁLLALKOZÓ (SZOLGÁLTATÓ)")
        c.setFillColor(SZIN_SZÖVEG)
        c.setFont(self.fn, 7.7)
        sorok_bal = (
            f"Név: {CEG_NEV}",
            f"Székhely: {CEG_CIM}",
            f"Adószám: {CEG_ADOSZAM}",
            f"EVNY: {CEG_EVNY}   •   Kamara: {CEG_KAMARA}",
            f"Bankszámla: {CEG_BANKSZAMLA}",
            f"Elérhetőség: {CEG_TEL}  |  {CEG_EMAIL}"
        )
        sy = self.y - 18.5
        for s in sorok_bal:
            c.drawString(bx, sy, s)
            sy -= 10.8

        jx = 60 + doboz_w
        c.setFillColor(SZIN_KÉK)
        c.setFont(self.fb, 8.2)
        c.drawString(jx, self.y - 6, "MEGRENDELŐ (ÜGYFÉL)")
        c.setFillColor(SZIN_SZÖVEG)
        c.setFont(self.fn, 7.7)
        sorok_jobb = (
            f"Név / Cégnév: {adatok.get('ugyfel_nev', '')}",
            f"Cím / Helyszín: {adatok.get('ugyfel_cim', '')[:44]}",
            f"Tel / E-mail: {adatok.get('ugyfel_tel', '')} | {adatok.get('ugyfel_email', '')}",
            f"Cég Adószám: {adatok.get('ceg_adoszam', '-')}  •  Képviselő: {adatok.get('kapcsolattarto', '-')}",
            f"Ingatlan típusa: {adatok.get('ingatlan_tipus', 'Családi ház / Lakás')}",
            f"Hivatkozási sz.: {adatok.get('sorszam', '-')}"
        )
        sy = self.y - 18.5
        for s in sorok_jobb:
            c.drawString(jx, sy, s)
            sy -= 10.8
        self.y -= (doboz_h + 8)

    def dinamikus_leiras(self, szoveg, sorszamozott=False):
        nyers_sorok = [s.strip() for s in str(szoveg).split("\n") if s.strip()]
        if not nyers_sorok:
            nyers_sorok = ["-"]
        tordelt_sorok = []
        for idx, sor in enumerate(nyers_sorok):
            prefix = f"{idx + 1}. " if sorszamozott else "• "
            csomagolt = textwrap.wrap(prefix + sor, width=102)
            tordelt_sorok.extend(csomagolt if csomagolt else [prefix])
        i = 0
        while i < len(tordelt_sorok):
            max_fer = max(3, int((self.y - 62) / 13))
            if max_fer < 3:
                self.uj_oldal()
                max_fer = int((self.y - 62) / 13)
            blokk = tordelt_sorok[i:i + max_fer]
            doboz_h = max(36, len(blokk) * 13 + 12)
            self.c.setStrokeColor(SZIN_KÁRTYA_KERET)
            self.c.setLineWidth(0.75)
            self.c.setFillColor(SZIN_KÁRTYA_BG)
            self.c.roundRect(40, self.y - doboz_h + 6, self.sz - 80, doboz_h, 6, fill=1, stroke=1)
            self.c.setFillColor(SZIN_SZÖVEG)
            self.c.setFont(self.fn, 8.1)
            ty = self.y - 7
            for b_sor in blokk:
                self.c.drawString(49, ty, b_sor)
                ty -= 13
            self.y -= (doboz_h + 8)
            i += len(blokk)

    def vegso_alairas(self, jogi_sorok, bal_cimke, jobb_cimke, adatok=None):
        szukseges = len(jogi_sorok) * 10.5 + 88
        if self.y - szukseges < 44:
            self.uj_oldal()
        self.c.setFont(self.fn, 7.0)
        self.c.setFillColor(SZIN_HALVÁNY)
        for js in jogi_sorok:
            self.c.drawString(40, self.y, js)
            self.y -= 10.2
        al_y = 58
        if adatok:
            bal_kep = adatok.get("bal_alairas_kep", "")
            jobb_kep = adatok.get("jobb_alairas_kep", "")
            if bal_kep and os.path.exists(bal_kep):
                try:
                    self.c.drawImage(bal_kep, 75, al_y + 2, width=145, height=44, preserveAspectRatio=True, mask='auto')
                except Exception:
                    pass
            if jobb_kep and os.path.exists(jobb_kep):
                try:
                    self.c.drawImage(jobb_kep, 370, al_y + 2, width=145, height=44, preserveAspectRatio=True, mask='auto')
                except Exception:
                    pass
        self.c.setStrokeColor(SZIN_HALVÁNY)
        self.c.setLineWidth(0.8)
        self.c.line(58, al_y, 235, al_y)
        self.c.line(355, al_y, 532, al_y)
        self.c.setFont(self.fb, 8.2)
        self.c.setFillColor(SZIN_KÉK)
        self.c.drawCentredString(146.5, al_y - 12, bal_cimke)
        self.c.drawCentredString(443.5, al_y - 12, jobb_cimke)

    def befejez(self):
        self.c.save()
        self.buffer.seek(0)
        import fitz
        pdf_doc = fitz.open(stream=self.buffer.getvalue(), filetype="pdf")
        osszes = len(pdf_doc)
        for idx in range(osszes):
            page = pdf_doc[idx]
            rect = page.rect
            page.insert_text((rect.width - 96, rect.height - 20), f"Oldal: {idx + 1} / {osszes}", fontsize=7.5, color=(0.39, 0.45, 0.55))
        vegso_buf = io.BytesIO()
        pdf_doc.save(vegso_buf)
        pdf_doc.close()
        vegso_buf.seek(0)
        return vegso_buf

def general_megrendelolap(adatok):
    ma = datetime.now().strftime("%Y.%m.%d.")
    d = TobbOldalasDok("MUNKA MEGRENDELŐLAP", "Épületgépészeti, vízvezeték- és csatornaszerelési munkák megrendeléséhez", f"Nyilvántartási sz.: {adatok.get('sorszam', '')}   •   Kiállítás dátuma: {ma}   •   Prioritás: {adatok.get('prioritas', 'Normál')}")
    d.felek_blokk(adatok)
    d.szekcio("2. IDŐPONT, HELYSZÍNI FELTÉTELEK ÉS IGÉNYELT SZOLGÁLTATÁSOK")
    d.sor_ir(f"Tervezett kezdés: {adatok.get('kezdes', '')} ({adatok.get('kezdes_ora', '08:00')})    •    Várható befejezés: {adatok.get('befejezes', '')}")
    felt = adatok.get("helyszin_feltetelek", list())
    d.sor_ir(f"Helyszín biztosítása:  {_jel('230V áram biztosított' in felt)} 230V áram   {_jel('Vízvételi lehetőség van' in felt)} Vízvétel   {_jel('Parkolás biztosított' in felt)} Parkolás   {_jel('Főelzáró működőképes' in felt)} Főelzáró működik", lep=15)
    kivalasztott_szolg = adatok.get("szolgaltatasok", list())
    opciok = (
        "Csőtörés, szivárgás javítás", "Duguláselhárítás", "Szerelvényezés (csap, szifon)",
        "Új hálózat kiépítése", "Készülékcsere (bojler, kazán)", "Fűtési rendszer mosás/javítás",
        "Karbantartás / Tisztítás", "Felmérés / Tanácsadás", "Egyéb gépészeti munka"
    )
    d.hely_ellenorzes(45)
    d.c.setFont(d.fn, 8.2)
    d.c.setFillColor(SZIN_SZÖVEG)
    for i, op in enumerate(opciok):
        d.c.drawString(44 + (i % 3) * 172, d.y, f"{_jel(op in kivalasztott_szolg)}  {op}")
        if i % 3 == 2:
            d.y -= 13.5
    d.y -= 6
    d.szekcio("3. A MUNKA ÉS A BEÉPÍTENDŐ ANYAGOK RÉSZLETES LEÍRÁSA")
    d.dinamikus_leiras(adatok.get("leiras", ""))
    d.szekcio("4. PÉNZÜGYI MEGÁLLAPODÁS, ANYAGBESZERZÉS ÉS FIZETÉSI MÓD (AAM)")
    d.sor_ir(f"Munkadíj: {adatok.get('munka_ar', '0')} Ft   •   Anyagköltség: {adatok.get('anyag_ar', '0')} Ft   •   Kiszállás: {adatok.get('kiszallas_ar', '0')} Ft   •   Anyag: {adatok.get('anyag_beszerzes', 'Vállalkozó')}")
    d.sor_ir(f"VÁRHATÓ VÉGÖSSZEG (Bruttó / AAM): {adatok.get('vegosszeg', '0')} Ft", meret=9.3, felkover=True, szin=SZIN_KÉK, lep=15)
    fiz = adatok.get("fizetes", "")
    hatarido = adatok.get("fizetesi_hatarido", "8")
    d.sor_ir(f"Fizetési mód:  {_jel(fiz == 'Készpénz')} Készpénz   {_jel(fiz == 'Azonnali banki átutalás')} Azonnali átutalás   {_jel('Átutalásos' in fiz)} Átutalás ({hatarido} nap)   •   Bontás/sitt: {adatok.get('sitt_kezeles', 'Megrendelő')}", lep=16)
    jogi = [
        "ÁSZF, Vis Maior és GDPR: Megrendelő biztosítja a munkaterületre való bejutást, a vizet és a 230V áramot. Rejtett hibák miatti többletmunka",
        "a Megrendelőt terheli. Megrendelő aláírásával igazolja, hogy a www.claquapipe.hu oldalon elérhető ÁSZF-et és GDPR tájékoztatót elfogadta."
    ]
    d.vegso_alairas(jogi, "Megrendelő (Aláírás)", "Szabó László E.V. (Vállalkozó)", adatok)
    return d.befejez()

def general_vallalkozasi_szerzodes(adatok):
    ma = datetime.now().strftime("%Y.%m.%d.")
    d = TobbOldalasDok("VÁLLALKOZÁSI SZERZŐDÉS", "Ütemezett vízvezeték-szerelési és épületgépészeti munkálatok elvégzésére", f"Szerződés sz.: VSZ-{adatok.get('sorszam', '')}   •   Kelt: {ma}")
    d.felek_blokk(adatok)
    d.szekcio("2. A KIVITELEZÉS ÜTEMEZÉSE ÉS MŰSZAKI TARTALMA")
    aktiv_utemek = adatok.get("utemek", ("I. ütem", "II. ütem", "III. ütem", "IV. ütem"))
    utem_sorok = (
        ("I. ütem", "I. ütem – Előkészítés: Meglévő hálózat bontása, nyomvonalak kijelölése, falhornyok marása és vésése."),
        ("II. ütem", "II. ütem – Szennyvíz- és csatornahálózat: Lefolyóvezetékek, kiállások és fő gyűjtőcsatorna kiépítése."),
        ("III. ütem", "III. ütem – Nyomóvíz-hálózat és nyomáspróba: Hideg-melegvíz vezetékek, kiállások szerelése + nyomáspróba."),
        ("IV. ütem", "IV. ütem – Szerelvényezés (véglegesítés): Szaniterek, csaptelepek, sarokszelepek felszerelése és beüzemelése.")
    )
    for kulcs, szoveg in utem_sorok:
        d.sor_ir(f"{_jel(kulcs in aktiv_utemek)}  {szoveg}", meret=8.0, lep=12.8)
    d.y -= 4
    d.szekcio("3. RÉSZLETES MŰSZAKI TARTALOM ÉS TÉTELES KIMUTATÁS")
    d.dinamikus_leiras(adatok.get("leiras", ""))
    d.szekcio("4. VÁLLALKOZÓI DÍJ, FIZETÉSI ÜTEMEZÉS ÉS HATÁRIDŐK (AAM)")
    d.sor_ir(f"Teljes vállalkozói díj (AAM): {adatok.get('vegosszeg', '0')} Ft   (Munkadíj: {adatok.get('munka_ar', '0')} Ft • Anyag: {adatok.get('anyag_ar', '0')} Ft • Kiszállás: {adatok.get('kiszallas_ar', '0')} Ft)", meret=9.0, felkover=True, szin=SZIN_KÉK, lep=14)
    d.sor_ir(f"Kezdés: {adatok.get('kezdes', '')}   •   Befejezés: {adatok.get('befejezes', '')}   •   Anyagelőleg: {adatok.get('eloleg', '0 Ft')}   •   Ütemezés: {adatok.get('fizetesi_utem', '100% átadáskor')}")
    d.sor_ir(f"Anyagbeszerzés: {adatok.get('anyag_beszerzes', 'Vállalkozó')}   •   Késedelmi kötbér: {adatok.get('kotber', '0,5% / nap (max. 10%)')}   •   Fizetés: {adatok.get('fizetes', '')}", lep=15)
    nyil = adatok.get("szerzodes_nyilatkozatok", list())
    jogi = [
        f"{_jel('Falban futó vezetékekről tájékoztatva' in nyil)} Megrendelő nyilatkozott a falban futó vezetékekről   •   {_jel('Tervdokumentáció / vázlat átadva' in nyil)} Műszaki vázlat / terv átadva",
        f"• Jótállás (ÁSZF 8. pont és Ptk.): 10–100e Ft: 1 év; 100–250e Ft: 2 év; 250e Ft felett: 3 év kötelező jótállás (vállalt: {adatok.get('vallalt_jotallas', '1–3 év')}).",
        "• Megrendelő aláírásával kijelenti, hogy a www.claquapipe.hu oldalon elérhető ÁSZF-et és Adatkezelési Tájékoztatót (GDPR) elfogadta."
    ]
    d.vegso_alairas(jogi, "Megrendelő (Aláírás)", "Szabó László E.V. (Vállalkozó)", adatok)
    return d.befejez()

def general_potmunka(adatok):
    ma = datetime.now().strftime("%Y.%m.%d.")
    d = TobbOldalasDok("PÓTMUNKA-MEGRENDELŐ ÉS SZERZŐDÉSMÓDOSÍTÁS", "Alapszerződés / Munkamegbízás kiegészítése többletmunkák és plusz anyagok rögzítéséhez", f"Pótmunka sz.: PM-{adatok.get('sorszam', '')}   •   Alapszerződés: {adatok.get('alapszerzodes', '-')}   •   Dátum: {ma}")
    d.felek_blokk(adatok)
    d.szekcio("2. PÓTMUNKA INDOKA, ÉRINTETT SZAKASZ ÉS RÉSZLETEZÉSE")
    pm_ok = adatok.get("potmunka_ok", "")
    d.sor_ir(f"Indoklás:  {_jel(pm_ok == 'Megrendelői igényváltozás')} Megrendelői igényváltozás   {_jel(pm_ok == 'Rejtett hiba feltárása')} Rejtett hiba feltárása   {_jel(pm_ok == 'Műszaki szükségszerűség')} Műszaki szükségszerűség")
    d.sor_ir(f"Érintett helyiség / szakasz: {adatok.get('erintett_szakasz', '-')}    •    Munkavégzés jellege: {adatok.get('potmunka_jelleg', 'Tételes többletmunka')}", lep=15)
    d.dinamikus_leiras(adatok.get("leiras", ""), sorszamozott=True)
    d.szekcio("3. PÉNZÜGYI ÖSSZESÍTÉS ÉS HATÁRIDŐ MÓDOSÍTÁS (AAM)")
    d.sor_ir(f"Pótmunka munkadíja: {adatok.get('munka_ar', '0')} Ft   •   Többletanyagok: {adatok.get('anyag_ar', '0')} Ft   •   Kiszállás: {adatok.get('kiszallas_ar', '0')} Ft   •   Rezsióradíj: {adatok.get('rezsi_oradij', '12 000 Ft/óra')}")
    d.sor_ir(f"PÓTMUNKA MINDÖSSZESEN (Bruttó / AAM): {adatok.get('vegosszeg', '0')} Ft    •    Fizetés: {adatok.get('fizetes', '')}", meret=9.3, felkover=True, szin=SZIN_KÉK, lep=15)
    d.sor_ir(f"Módosított befejezési határidő: {adatok.get('befejezes', '')}    •    Határidő-hosszabbítás: +{adatok.get('plusz_nap', '0')} munkanap", lep=16)
    jogi = [
        "Jognyilatkozat, jótállás és GDPR: A pótmunka az alapszerződés elválaszthatatlan része, az ÁSZF 8. pontja szerinti jótállással (1–3 év),",
        "kellékszavatossággal (2/5 év), valamint a www.claquapipe.hu oldalon elérhető ÁSZF és Adatkezelési Tájékoztató (GDPR) elfogadásával."
    ]
    d.vegso_alairas(jogi, "Szabó László E.V. (Vállalkozó)", "Megrendelő (Jóváhagyó aláírás)", adatok)
    return d.befejez()

def general_nyomasproba(adatok):
    ma = datetime.now().strftime("%Y.%m.%d.")
    d = TobbOldalasDok("NYOMÁSPRÓBA JEGYZŐKÖNYV", "Épületgépészeti csőhálózat tömörségi és szilárdsági vizsgálatáról (MSZ EN 806-4)", f"Jegyzőkönyv sz.: NYP-{adatok.get('sorszam', '')}   •   Vizsgálat dátuma: {ma}   •   Környezeti hőm.: {adatok.get('homerseklet', '20 °C')}")
    d.felek_blokk(adatok)
    d.szekcio("2. A VIZSGÁLT CSŐHÁLÓZAT ÉS RENDSZER PARAMÉTEREI")
    rendszer = adatok.get("vizsgalt_rendszer", "")
    d.sor_ir(f"Vizsgált rendszer:   {_jel(rendszer == 'Hideg- és melegvíz nyomóhálózat')} Hideg- és melegvíz nyomóhálózat     {_jel(rendszer == 'Fűtési csőhálózat')} Fűtési csőhálózat     {_jel(rendszer == 'Kültéri nyomóvezeték')} Kültéri nyomóvezeték")
    cso = adatok.get("cso_tipus", "")
    egyeb_cso = adatok.get("egyeb_cso", "______________")
    d.sor_ir(f"Csővezeték anyaga:   {_jel(cso == 'Ötrétegű (PEX-AL-PEX)')} Ötrétegű (PEX-AL-PEX)     {_jel(cso == 'PP-R')} PP-R     {_jel(cso == 'Réz')} Réz     {_jel(cso == 'KPE')} KPE     {_jel(cso == 'Egyéb')} Egyéb: {egyeb_cso}")
    kozeg = adatok.get("proba_kozeg", "")
    allapot = adatok.get("horony_allapot", "")
    d.sor_ir(f"Próba közege és állapot:   {_jel(kozeg == 'Ivóvíz')} Ivóvíz     {_jel(kozeg == 'Sűrített levegő')} Sűrített levegő     •     {_jel(allapot == 'Falhorony nyitott')} Falhorony nyitott     {_jel(allapot == 'Zárt rendszer')} Zárt rendszer")
    d.sor_ir(f"Mérőműszer / Kalibráció: {adatok.get('meromuszer', 'Hitelesített manométer (0 – 16 bar)')}   •   Üzemi nyomás: {adatok.get('uzemi_nyomas', '4.0')} bar   •   Próbanyomás: {adatok.get('proba_nyomas', '10.0')} bar", lep=16)
    d.szekcio("3. MÉRT ÉRTÉKEK (MSZ EN 806-4) ÉS MINŐSÍTÉS")
    d.sor_ir(f"1. Elővizsgálat (min. 10 perc):   Idő: {adatok.get('elo_ido', '08:00 – 08:15')}   •   Kezdő: {adatok.get('elo_kezdo', '10.0')} bar   ➔   Záró: {adatok.get('elo_zaro', '10.0')} bar")
    d.sor_ir(f"2. Fővizsgálat (30–120 perc):    Idő: {adatok.get('fo_ido', '08:15 – 09:15')}   •   Kezdő: {adatok.get('fo_kezdo', '10.0')} bar   ➔   Záró: {adatok.get('fo_zaro', '10.0')} bar   (Max. megengedett esés: 0,2 bar)")

    d.sor_ir(f"{_jel(adatok.get('szemrevetelezes', False))}  Szemrevételezéses ellenőrzés: A kötéseknél, idomoknál szivárgás, csepegés, alakváltozás nem tapasztalható.", lep=15)
    minosit = adatok.get("nyomas_minosites", "")
    d.sor_ir(f"Minősítés:   {_jel(minosit == 'MEGFELELT')} MEGFELELT (A falhornyok visszazárhatók)       {_jel(minosit == 'NEM FELELT MEG')} NEM FELELT MEG (Javítás szükséges)", felkover=True, szin=SZIN_KÉK, lep=16)
    d.szekcio("4. VIZSGÁLT SZAKASZOK ÉS HELYSZÍNI ÉSZREVÉTELEK")
    d.dinamikus_leiras(adatok.get("leiras", ""))
    jogi = [
        "Jelen jegyzőkönyv 2 eredeti példányban készült (1 pld. Megrendelő, 1 pld. Kivitelező). Felek a méréseket közös helyszíni ellenőrzés után aláírással igazolják."
    ]
    d.vegso_alairas(jogi, "Szabó László E.V. (Mérést végezte)", "Megrendelő / Helyszíni képviselő (Átvevő)", adatok)
    return d.befejez()

def general_atadas_atveteli(adatok):
    ma = datetime.now().strftime("%Y.%m.%d.")
    d = TobbOldalasDok("MŰSZAKI ÁTADÁS-ÁTVÉTELI JEGYZŐKÖNYV", "Épületgépészeti, vízvezeték- és csatornaszerelési munkák befejezéséhez", f"Jegyzőkönyv sz.: ATV-{adatok.get('sorszam', '')}   •   Befejezés dátuma: {ma}")
    d.felek_blokk(adatok)
    d.szekcio("2. ÁTADOTT MUNKAFOLYAMATOK ÉS MŰSZAKI ELLENŐRZÉS")
    megfelelo_lista = adatok.get("atadas_megfelelo", list())
    ellenorzesek = (
        "Nyomóoldali vízvezeték-hálózat, elzárók, idomok",
        "Nyomáspróba és tömörségvizsgálat elvégzése",
        "Szennyvíz- és lefolyóhálózat (lejtés, tömítettség)",
        "Gépészeti berendezések (bojler, szivattyú, tágulási)",
        "Szaniterek és csaptelepek rögzítése, bekötése",
        "Üzempróba (nyitás-zárás, lefolyás, üzemi nyomás)",
        "Munkaterület tisztasága, hulladék elszállítása"
    )
    for elem in ellenorzesek:
        d.hely_ellenorzes(16)
        is_ok = elem in megfelelo_lista
        d.c.setFont(d.fn, 8.1)
        d.c.setFillColor(SZIN_SZÖVEG)
        d.c.drawString(44, d.y, f"•  {elem}")
        d.c.drawRightString(548, d.y, f"{_jel(is_ok)} Megfelelő      {_jel(not is_ok)} Nem releváns")
        d.y -= 13
    d.y -= 4
    d.szekcio("3. ÁTADOTT DOKUMENTÁCIÓK, MÉRŐÓRÁK ÉS ELSZÁMOLÁS")
    atadott_dok = adatok.get("atadott_dokok", list())
    d.sor_ir(f"Dokumentumok:   {_jel('Tételes számla' in atadott_dok)} Tételes számla     {_jel('Nyomáspróba jkv.' in atadott_dok)} Nyomáspróba jkv.     {_jel('Gyári jótállási jegyek' in atadott_dok)} Gyári jótállási jegyek     {_jel('Nyomvonal fotók' in atadott_dok)} Nyomvonal fotók")
    d.sor_ir(f"Vízóra állás: {adatok.get('vizora_allas', '-')} m³   •   Kulcsátadás: {adatok.get('kulcs_atadas', 'Nem volt kulcsátadás')}")
    atad_eredmeny = adatok.get("atadas_eredmeny", "")
    potlas_hatarido = adatok.get("potlas_hatarido", "______________")
    d.sor_ir(f"Átadás eredménye:   {_jel(atad_eredmeny == 'Hiánytalanul átvéve')} Hiánytalanul átvéve       {_jel(atad_eredmeny == 'Hiánypótlással átvéve')} Hiánypótlással átvéve (határidő: {potlas_hatarido})")
    fiz = adatok.get("fizetes", "")
    d.sor_ir(f"Elszámolt végösszeg (Bruttó / AAM): {adatok.get('vegosszeg', '0')} Ft   •   {_jel(fiz == 'Készpénz')} Készpénz   {_jel('átutalás' in fiz.lower())} Átutalás   {_jel(fiz == 'Korábban rendezve')} Korábban rendezve", meret=9.0, felkover=True, szin=SZIN_KÉK, lep=15)
    d.szekcio("4. MEGJEGYZÉSEK ÉS ÁTADOTT TÉTELEK")
    d.dinamikus_leiras(adatok.get("leiras", ""))
    jogi = [
        "Jótállás és GDPR (ÁSZF 8. pont és Ptk.): 10–100e Ft: 1 év; 100–250e Ft: 2 év; 250e Ft felett: 3 év kötelező jótállás, valamint 2/5 év kellékszavatosság.",
        "Hozott anyagok esetén a felelősség kizárólag a szakszerű beépítésre terjed ki. Készült 2 eredeti példányban."
    ]
    d.vegso_alairas(jogi, "Szabó László E.V. (Vállalkozó / Átadó)", "Megrendelő (Vevő / Átvevő)", adatok)
    return d.befejez()

def general_fotomelleklet(adatok, fotok_lista):
    ma = datetime.now().strftime("%Y.%m.%d.")
    d = TobbOldalasDok(
        "HELYSZÍNI FOTÓDOKUMENTÁCIÓ ÉS NYOMVONAL-MELLÉKLET",
        "Kivitelezési állapotok, rejtett csőnyomvonalak és nyomáspróba-eredmények igazolására",
        f"Melléklet sz.: FOT-{adatok.get('sorszam', '')}   •   Kiállítás dátuma: {ma}   •   Képek száma: {len(fotok_lista)} db"
    )
    d.felek_blokk(adatok)
    d.szekcio("2. RÖGZÍTETT HELYSZÍNI FOTÓK ÉS NYOMVONAL-AZONOSÍTÁS")

    if not fotok_lista:
        d.sor_ir("Nincs csatolt fénykép a dokumentációhoz.")
    else:
        kep_w = 246
        kep_h = 165
        sor_magassag = kep_h + 36
        for idx in range(0, len(fotok_lista), 2):
            d.hely_ellenorzes(sor_magassag + 6)
            for oszlop in range(2):
                if idx + oszlop >= len(fotok_lista):
                    break
                elem = fotok_lista[idx + oszlop]
                kx = 42 + oszlop * (kep_w + 19)
                ky = d.y - kep_h + 4

                # Finom kártya keret a fotó köré
                d.c.setStrokeColor(SZIN_KÁRTYA_KERET)
                d.c.setLineWidth(0.8)
                d.c.setFillColor(SZIN_KÁRTYA_BG)
                d.c.roundRect(kx - 3, ky - 24, kep_w + 6, kep_h + 28, 5, fill=1, stroke=1)

                kep_ut = elem.get("utvonal", "")
                if kep_ut and os.path.exists(kep_ut):
                    try:
                        d.c.drawImage(kep_ut, kx, ky, width=kep_w, height=kep_h, preserveAspectRatio=True, anchor='c', mask='auto')
                    except Exception:
                        pass

                d.c.setFillColor(SZIN_KÉK)
                d.c.setFont(d.fb, 7.6)
                kat_szov = f"{idx + oszlop + 1}. [{elem.get('kategoria', 'Fotó')}]"
                d.c.drawString(kx + 2, ky - 11, kat_szov)

                d.c.setFillColor(SZIN_SZÖVEG)
                d.c.setFont(d.fn, 7.4)
                leir_szov = str(elem.get("leiras", ""))[:46]
                d.c.drawString(kx + 2, ky - 20, leir_szov)

            d.y -= (sor_magassag + 8)

    jogi = [
        "Nyomvonal- és garanciális záradék: A jelen fotómelléklet rögzíti a falhoronyban és padlóban futó csővezetékek pontos nyomvonalát.",
        "Utólagos fúrásból vagy bontásból eredő sérülésekért a Vállalkozó nem vállal felelősséget. Készült 2 eredeti példányban."
    ]
    d.vegso_alairas(jogi, "Szabó László E.V. (Kivitelező)", "Megrendelő (Átvevő)", adatok)
    return d.befejez()
# ==============================================================================
# KIEGÉSZÍTŐ MODUL: [X] JELÖLŐNÉGYZETEK ÉS SOS KÁRMENTÉSI MEGBÍZÁS / MUNKALAP
# ==============================================================================
def jelolonegyzet_szoveg(pipa: bool, felirat: str) -> str:
    jel = "[ X ]" if pipa else "[   ]"
    return f"{jel} {felirat}"

def general_sos_karmentesi_munkalap(adatok: dict):
    k1 = jelolonegyzet_szoveg(adatok.get("sos_elzaras", True), "Azonnali vízelzárás / szakaszolás elvégezve")
    k2 = jelolonegyzet_szoveg(adatok.get("sos_bontas", False), "Hibahely feltárása / fal- vagy burkolatbontás szükséges")
    k3 = jelolonegyzet_szoveg(adatok.get("sos_ideiglenes", False), "Ideiglenes helyreállítás / csőszakasz kiváltás elvégezve")
    k4 = jelolonegyzet_szoveg(adatok.get("sos_vegleges", True), "Végleges javítás és nyomáspróba elvégezve")
    k5 = jelolonegyzet_szoveg(adatok.get("sos_biztosito", False), "Biztosítói kárrendezéshez fotódokumentáció és szakvélemény készült")

    sos_blokk = (
        f"SOS KÁRMENTÉSI ÉS HIBAELHÁRÍTÁSI JEGYZŐKÖNYV / MUNKALAP\n"
        f"{k1}\n{k2}\n{k3}\n{k4}\n{k5}\n"
        f"------------------------------------------------------------\n"
        f"{adatok.get('leiras', '')}"
    )
    uj_adatok = dict(adatok)
    uj_adatok["leiras"] = sos_blokk
    return general_megrendelolap(uj_adatok)
def general_fotodokumentacio_pdf(adatok: dict, fotok: list):
    import io
    import fitz
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    y = 50
    page.insert_text((45, y), "CL-AQUAPIPE HELYSZÍNI FOTÓDOKUMENTÁCIÓS MELLÉKLET", fontsize=14, fontname="helv", color=(0.04, 0.15, 0.27))
    y += 22
    page.insert_text((45, y), f"Ügyfél: {adatok.get('ugyfel_nev', '')} | Cím: {adatok.get('ugyfel_cim', '')} | Dátum: {adatok.get('kezdes', '')}", fontsize=10, fontname="helv")
    y += 20
    page.draw_line((45, y), (550, y), color=(0.83, 0.69, 0.22), width=1.5)
    y += 20

    for idx, fk in enumerate(fotok):
        if y > 580:
            page = doc.new_page(width=595, height=842)
            y = 50
        page.insert_text((45, y), f"{idx + 1}. {fk.get('nev', 'Helyszíni fotó')}", fontsize=11, fontname="helv")
        y += 10
        try:
            rect = fitz.Rect(45, y, 345, y + 190)
            page.insert_image(rect, stream=fk["bytes"])
            y += 205
        except Exception:
            y += 20

    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    buf.seek(0)
    return buf


