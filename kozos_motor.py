import os
import re
import json
import imaplib
import smtplib
import email
from email.header import decode_header
from email.message import EmailMessage
from datetime import datetime, date, timedelta
import urllib.request
import urllib.parse
from supabase import create_client

SUPABASE_URL = "https://" + "wveiouzslaqeihyhkcaw.supabase.co"
SUPABASE_KEY = "sb_publishable_yjYJuPNcPYrH2_bYJpheOg_71U67WKZ"
BUCKET_NEV = "cl-aquapipe-fajlok"
AI_TUDAS_FAJL = "ai_tanult_tudas.json"

def get_sb():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def szam_tisztit(ertek) -> int:
    s = re.sub(r"[^\d]", "", str(ertek or "0"))
    return int(s) if s else 0

def uj_ajanlat_sorszam(sb) -> str:
    ev = datetime.now().year
    try:
        sorok = sb.table("ajanlatok").select("id").execute().data or []
        kov = len(sorok) + 1
    except Exception:
        kov = int(datetime.now().strftime("%m%d%H%M"))
    return f"CLA-{ev}-{kov:04d}"

ALAP_ANYAGOK = [
    {"Megnevezes": "Ötrétegű cső 16x2 mm (szigetelt)", "Egyseg": "fm", "Ar": 890},
    {"Megnevezes": "Ötrétegű cső 20x2 mm (szigetelt)", "Egyseg": "fm", "Ar": 1190},
    {"Megnevezes": "Ötrétegű press T-idom 16x16x16", "Egyseg": "db", "Ar": 1450},
    {"Megnevezes": "Ötrétegű press könyök 16x1/2\" falikorong", "Egyseg": "db", "Ar": 1690},
    {"Megnevezes": "Sarokszelep 1/2\"-3/8\" kerámiabetétes", "Egyseg": "db", "Ar": 2490},
    {"Megnevezes": "Golyóscsap 1/2\" BB pillangókaros", "Egyseg": "db", "Ar": 2890},
    {"Megnevezes": "Golyóscsap 3/4\" BB pillangókaros", "Egyseg": "db", "Ar": 4190},
    {"Megnevezes": "Biztonsági szelep 1/2\" 6 bar (bojlerhez)", "Egyseg": "db", "Ar": 3490},
    {"Megnevezes": "Flexibilis bekötőcső 3/8\"-1/2\" 50 cm", "Egyseg": "db", "Ar": 1850},
    {"Megnevezes": "PVC lefolyócső DN50 (1 m)", "Egyseg": "db", "Ar": 1150},
    {"Megnevezes": "PVC lefolyócső DN110 (1 m)", "Egyseg": "db", "Ar": 2490},
    {"Megnevezes": "Mosdó szifon búraszifon 1 1/4\" fehér", "Egyseg": "db", "Ar": 2690},
    {"Megnevezes": "Geberit falon kívüli öblítőtartály", "Egyseg": "db", "Ar": 24900},
    {"Megnevezes": "Hajdu Z80 EK-1 elektromos vízmelegítő 80L", "Egyseg": "db", "Ar": 118900},
    {"Megnevezes": "Hajdu Z120 EK-1 elektromos vízmelegítő 120L", "Egyseg": "db", "Ar": 139900},
    {"Megnevezes": "Thermostatikus radiátorszelep készlet 1/2\"", "Egyseg": "db", "Ar": 8990},
    {"Megnevezes": "Iszapleválasztó mágneses 3/4\" (Fernox TF1)", "Egyseg": "db", "Ar": 42900},
    {"Megnevezes": "Teflon szalag + Loctite 55 csőmenettömítő", "Egyseg": "db", "Ar": 3200}
]
TERC_NORMA_ORAK = {
    "víz": 1.2, "cső": 0.6, "gerinc": 0.8, "bojler": 3.5, "kazán": 6.0,
    "radiátor": 2.0, "padlófűtés": 0.5, "csaptelep": 1.0, "wc": 1.5,
    "mosdó": 1.5, "kiszállás": 0.5, "nyomáspróba": 1.5, "dugulás": 1.5
}

def terc_kalkulacio(kosar: list) -> dict:
    munka = sum(szam_tisztit(x.get("Összesen", 0)) for x in kosar if x.get("Típus") == "Munkadíj")
    anyag = sum(szam_tisztit(x.get("Összesen", 0)) for x in kosar if x.get("Típus") == "Anyag")
    osszes = munka + anyag
    norma_ora = 0.0
    for x in kosar:
        nev = str(x.get("Megnevezés", "")).lower()
        menny = float(x.get("Mennyiség", 1) or 1)
        szorzo = 1.0
        for kulcs, ora in TERC_NORMA_ORAK.items():
            if kulcs in nev:
                szorzo = ora
                break
        if x.get("Típus") == "Munkadíj":
            norma_ora += szorzo * menny
    rezsi_oradij = int(munka / norma_ora) if norma_ora > 0 else 0
    return {"munkadij": munka, "anyag": anyag, "vegosszeg": osszes, "norma_ora": round(norma_ora, 1), "rezsi_oradij": rezsi_oradij}

TERC_CSOMAGOK = {
    "Villanybojler csere kompletten (TERC csomag)": [
        {"Típus": "Munkadíj", "Megnevezés": "Régi bojler víztelenítése, leszerelése (db)", "Mennyiség": 1, "Egységár": 15000, "Összesen": 15000},
        {"Típus": "Munkadíj", "Megnevezés": "Új villanybojler felszerelése, bekötése, biztonsági szelep csere (db)", "Mennyiség": 1, "Egységár": 35000, "Összesen": 35000},
        {"Típus": "Munkadíj", "Megnevezés": "Nyomáspróba és beüzemelési jegyzőkönyv (alkalom)", "Mennyiség": 1, "Egységár": 12000, "Összesen": 12000}
    ],
    "Fürdőszoba alapvezetékelés (Víz + Szennyvíz 4 kiállás)": [
        {"Típus": "Munkadíj", "Megnevezés": "Hideg-meleg víz kiállás kiépítése (kiállás)", "Mennyiség": 4, "Egységár": 28000, "Összesen": 112000},
        {"Típus": "Munkadíj", "Megnevezés": "Szennyvíz lefolyó kiállás szerelése (kiállás)", "Mennyiség": 4, "Egységár": 18000, "Összesen": 72000},
        {"Típus": "Munkadíj", "Megnevezés": "MSZ EN 806-4 műszeres nyomáspróba (alkalom)", "Mennyiség": 1, "Egységár": 20000, "Összesen": 20000}
    ],
    "SOS Csőtörés elhárítás & Helyreállítás": [
        {"Típus": "Munkadíj", "Megnevezés": "SOS hibafeltárás és szakaszolás (alkalom)", "Mennyiség": 1, "Egységár": 25000, "Összesen": 25000},
        {"Típus": "Munkadíj", "Megnevezés": "Sérült csőszakasz kiváltása idomokkal (db)", "Mennyiség": 1, "Egységár": 32000, "Összesen": 32000}
    ]
}

def ertesitesek_lekerdezese(sb) -> list:
    lista = []
    ma = date.today()
    holnap = ma + timedelta(days=1)
    try:
        naptar = sb.table("naptar").select("*").execute().data or []
        for r in naptar:
            if r.get("nap_zarolva"):
                continue
            d_str = str(r.get("datum", ""))
            if d_str == str(ma):
                lista.append({"szint": "warning", "tipus": "naptar", "cim": f"⏰ 24 ÓRÁN BELÜLI MUNKA MA ({r.get('idosav')})", "szoveg": f"{r.get('ugyfel')} — {r.get('helyszin')} | {r.get('feladat')}"})
            elif d_str == str(holnap):
                lista.append({"szint": "info", "tipus": "naptar", "cim": f"⏰ 24 ÓRÁN BELÜLI MUNKA HOLNAP ({r.get('idosav')})", "szoveg": f"{r.get('ugyfel')} — {r.get('helyszin')} | {r.get('feladat')}"})
    except Exception:
        pass
    try:
        ajanlatok = sb.table("ajanlatok").select("*").execute().data or []
        for a in ajanlatok:
            st_txt = str(a.get("statusz", "")).lower()
            if "ügyfél által elfogadva" in st_txt:
                lista.append({"szint": "success", "tipus": "ajanlat", "cim": f"✅ ÜGYFÉL ELFOGADTA ({a.get('sorszam','')})", "szoveg": f"{a.get('ugyfel')} — {a.get('vegosszeg')} HUF"})
            elif "ügyfél által elutasítva" in st_txt:
                lista.append({"szint": "error", "tipus": "ajanlat", "cim": f"❌ ÜGYFÉL ELUTASÍTOTTA ({a.get('sorszam','')})", "szoveg": f"{a.get('ugyfel')} — {a.get('vegosszeg')} HUF"})
    except Exception:
        pass
    try:
        jot = sb.table("jotallasok").select("*").execute().data or []
        for j in jot:
            lej = str(j.get("lejarat_datum", "")).replace(".", "-").strip("-")
            try:
                dt_l = datetime.strptime(lej[:10], "%Y-%m-%d").date()
                napok = (dt_l - ma).days
                if 0 <= napok <= 30:
                    lista.append({"szint": "error", "tipus": "jotallas", "cim": f"🛡️ JÓTÁLLÁS LEJÁR ({napok} nap múlva)", "szoveg": f"{j.get('ugyfel_nev')} — {j.get('berendezes')}"})
            except Exception:
                pass
    except Exception:
        pass
    return lista
def email_kuldes_valaszgombokkal(felado: str, jelszo: str, cimzett: str, targy: str, szoveg: str, sorszam: str, pdf_lista: list):
    msg = EmailMessage()
    msg["Subject"] = targy
    msg["From"] = felado
    msg["To"] = cimzett
    msg.set_content(szoveg)

    elfogad_url = f"mailto:{felado}?subject={urllib.parse.quote(f'ELFOGADVA [{sorszam}]')}&body={urllib.parse.quote(f'Tisztelt CL-AquaPipe! A(z) {sorszam} azonosítójú ajánlatot ELFOGADOM.')}"
    elutasit_url = f"mailto:{felado}?subject={urllib.parse.quote(f'ELUTASITVA [{sorszam}]')}&body={urllib.parse.quote(f'Tisztelt CL-AquaPipe! A(z) {sorszam} azonosítójú ajánlatot ELUTASÍTOM.')}"

    html_body = f"""
    <div style="font-family:Arial,sans-serif;max-width:620px;margin:auto;border:2px solid #0B2545;border-radius:12px;overflow:hidden;">
        <div style="background:#0B2545;color:#D4AF37;padding:18px;text-align:center;">
            <h2 style="margin:0;">CL-AquaPipe Épületgépészet</h2>
            <p style="margin:4px 0 0 0;color:#FFFFFF;font-size:13px;">Dokumentum azonosító: {sorszam}</p>
        </div>
        <div style="padding:20px;color:#1E293B;line-height:1.6;white-space:pre-line;">{szoveg}</div>
        <div style="padding:18px;background:#F8FAFC;text-align:center;border-top:1px solid #E2E8F0;">
            <p style="font-weight:bold;color:#0B2545;margin-bottom:14px;">Kérjük, egyetlen kattintással jelezze döntését:</p>
            <a href="{elfogad_url}" style="display:inline-block;background:#16A34A;color:#FFFFFF;padding:14px 24px;text-decoration:none;border-radius:8px;font-weight:bold;margin:6px;">✅ AJÁNLAT ELFOGADÁSA</a>
            <a href="{elutasit_url}" style="display:inline-block;background:#DC2626;color:#FFFFFF;padding:14px 24px;text-decoration:none;border-radius:8px;font-weight:bold;margin:6px;">❌ AJÁNLAT ELUTASÍTÁSA</a>
        </div>
    </div>
    """
    msg.add_alternative(html_body, subtype="html")
    for fnev, pdf_bytes in pdf_lista:
        msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=fnev)

    with smtplib.SMTP_SSL("https://gmail.com", 465, timeout=15) as smtp:
        smtp.login(felado, jelszo)
        smtp.send_message(msg)

def gmail_szinkron_es_valaszok(felado: str, jelszo: str, sb, limit: int = 15) -> list:
    levelek = []
    if not felado or not jelszo:
        return levelek
    mail = imaplib.IMAP4_SSL("https://gmail.com", 993)
    mail.login(felado, jelszo)
    mail.select("INBOX")
    _, data = mail.search(None, "ALL")
    ids = data[0].split()[-limit:]
    for num in reversed(ids):
        _, msg_data = mail.fetch(num, "(RFC822)")
        msg = email.message_from_bytes(msg_data[0][1])
        subj_raw, enc = decode_header(msg["Subject"] or "")[0]
        subj = subj_raw.decode(enc or "utf-8", errors="ignore") if isinstance(subj_raw, bytes) else str(subj_raw)
        frm = str(msg.get("From", ""))
        dat = str(msg.get("Date", ""))[:22]
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode("utf-8", errors="ignore")
                    break
        else:
            body = msg.get_payload(decode=True).decode("utf-8", errors="ignore")

        m_elf = re.search(r"ELFOGADVA\s*\[(CLA-\d{4}-\d+)\]", subj, re.IGNORECASE)
        m_elu = re.search(r"ELUTASITVA\s*\[(CLA-\d{4}-\d+)\]", subj, re.IGNORECASE)
        if m_elf and sb:
            ssz = m_elf.group(1).upper()
            sb.table("ajanlatok").update({"statusz": "✅ Ügyfél által elfogadva"}).eq("sorszam", ssz).execute()
        elif m_elu and sb:
            ssz = m_elu.group(1).upper()
            sb.table("ajanlatok").update({"statusz": "❌ Ügyfél által elutasítva"}).eq("sorszam", ssz).execute()
        else:
            levelek.append({"felado": frm, "targy": subj, "datum": dat, "szoveg": body[:1200]})
    mail.logout()
    return levelek
def online_anyag_kereses(keresoszo: str) -> list:
    talalatok = []
    q = urllib.parse.quote(f"{keresoszo} ár HUF épületgépészet")
    try:
        req = urllib.request.Request(f"https://duckduckgo.com{q}", headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
        cimek = re.findall(r'class="result__a"[^>]*>(.*?)</a>', html)
        leirasok = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', html)
        for i in range(min(6, len(cimek))):
            cim_t = re.sub(r"<.*?>", "", cimek[i]).strip()
            leir_t = re.sub(r"<.*?>", "", leirasok[i]).strip() if i < len(leirasok) else ""
            ar_m = re.search(r"(\d[\d\s\.]{1,8})\s*(Ft|HUF)", f"{cim_t} {leir_t}", re.IGNORECASE)
            becsult_ar = szam_tisztit(ar_m.group(1)) if ar_m else 0
            talalatok.append({"cim": cim_t, "leiras": leir_t, "becsult_ar": becsult_ar})
    except Exception:
        pass
    return talalatok

def ai_asszisztens_valasz(kerdes: str) -> str:
    tudas = {}
    if os.path.exists(AI_TUDAS_FAJL):
        try:
            tudas = json.load(open(AI_TUDAS_FAJL, "r", encoding="utf-8"))
        except Exception:
            tudas = {}

    k_low = kerdes.lower().strip()
    for kulcs, val in tudas.items():
        if kulcs in k_low:
            return f"🧠 **Mentett saját szakmai tudásbázisból:**\n{val}"

    szabvany_tudastar = {
        "nyomáspróba": "📐 **MSZ EN 806-4 Ivóvíz nyomáspróba előírás:**\n• Üzemi nyomás 1,5-szerese, de minimum **10 bar** (PEX-AL-PEX / PP-R rendszereknél előfeszítéssel: 30 perc alatt max. 0,6 bar nyomásesés, majd további 120 perc alatt max. 0,2 bar esés).\n• Vizuális tömörségi ellenőrzés kötelező minden kötésnél.",
        "lejtés": "📐 **Szennyvíz lefolyócső lejtési szabvány (MSZ EN 12056):**\n• Általános irányadó lejtés: **1% – 2%** (1–2 cm / méter).\n• DN50 vezeték: 1,5–2 cm/m | DN110 alapvezeték: 1–1,5 cm/m. Túl nagy lejtésnél a víz elfut a szilárd anyag mellől!",
        "csőméret": "📐 **Irányadó vízvezeték csőméretek (PEX-AL-PEX):**\n• Egyedi csapoló (mosdó, WC tartály): **16x2 mm**\n• Kád, zuhanyzó, kombi kazán hideg/meleg betáp: **20x2 mm**\n• Családi ház fő felszálló / osztó gerinc: **25x2,5 mm vagy 32x3 mm**.",
        "bojler": "📐 **Villanybojler telepítési követelmények:**\n• Kötelező a **6 bar-os kombinált biztonsági szelep** beépítése közvetlenül a hidegvíz-csonkra (elzáró szelep nem lehet közte!).\n• Javasolt nyomáscsökkentő 4 bar feletti hálózati nyomásnál és tágulási tartály (8–12 L) beépítése."
    }
    for kulcs, szoveg in szabvany_tudastar.items():
        if kulcs in k_low:
            return szoveg

    web = online_anyag_kereses(f"{kerdes} épületgépészet szabvány méretezés")
    if web:
        osszegzes = "\n\n".join([f"• **{w['cim']}**: {w['leiras']}" for w in web[:3]])
        return f"🌐 **Élő internetes műszaki találatok:**\n\n{osszegzes}"
    return "ℹ️ Írd be a pontos műszaki kérdést vagy tanítsd meg az AI-nak a 'Tanítás' mezőben, és azonnal megjegyzi!"

def ai_tanitas_mentese(kulcsszo: str, valasz: str):
    tudas = {}
    if os.path.exists(AI_TUDAS_FAJL):
        try:
            tudas = json.load(open(AI_TUDAS_FAJL, "r", encoding="utf-8"))
        except Exception:
            tudas = {}
    tudas[kulcsszo.lower().strip()] = valasz.strip()
    with open(AI_TUDAS_FAJL, "w", encoding="utf-8") as fp:
        json.dump(tudas, fp, ensure_ascii=False, indent=2)
