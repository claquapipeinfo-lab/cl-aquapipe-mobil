import os
import re
import json
import imaplib
import smtplib
import email
import xml.etree.ElementTree as ET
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
SMTP_HOST = "smtp." + "gmail.com"
IMAP_HOST = "imap." + "gmail.com"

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

# ÉPÍTÉSI NORMAGYŰJTEMÉNY (ÖN / TERC ETALON 2026) — ÉPÜLETGÉPÉSZETI NORMAIDŐK ÉS REZSIÓRADÍJAK
EVOSZ_2026_REZSIORADIJ = 10800

TERC_2026_NORMA_TETELEK = [
    {"kod": "ÖN-26-4110", "nev": "Ötrétegű vízvezeték szerelése falhoronyban DN16-20", "egyseg": "fm", "norma_ora": 0.45, "rezsi": 10800},
    {"kod": "ÖN-26-4115", "nev": "Ötrétegű vízvezeték szerelése aljzatban védőcsőben DN16-26", "egyseg": "fm", "norma_ora": 0.35, "rezsi": 10800},
    {"kod": "ÖN-26-4120", "nev": "Hideg-meleg víz kiállás kiépítése falikoronggal", "egyseg": "kiállás", "norma_ora": 1.60, "rezsi": 10800},
    {"kod": "ÖN-26-4210", "nev": "PVC/PP szennyvíz lefolyócső szerelése DN50", "egyseg": "fm", "norma_ora": 0.40, "rezsi": 10800},
    {"kod": "ÖN-26-4215", "nev": "PVC/PP szennyvíz alapvezeték szerelése DN110", "egyseg": "fm", "norma_ora": 0.65, "rezsi": 10800},
    {"kod": "ÖN-26-4310", "nev": "Lapradiátor felszerelése szelepekkel, bekötéssel", "egyseg": "db", "norma_ora": 2.20, "rezsi": 10800},
    {"kod": "ÖN-26-4325", "nev": "Padlófűtési cső fektetése rendszerlemezbe DN16-17", "egyseg": "m2", "norma_ora": 0.32, "rezsi": 10800},
    {"kod": "ÖN-26-4340", "nev": "Padlófűtési osztó-gyűjtő szekrény szerelése, bekötése", "egyseg": "db", "norma_ora": 3.50, "rezsi": 10800},
    {"kod": "ÖN-26-4410", "nev": "Elektromos vízmelegítő (bojler) 80-120L csere kompletten", "egyseg": "db", "norma_ora": 3.80, "rezsi": 10800},
    {"kod": "ÖN-26-4425", "nev": "Kondenzációs gázkazán felszerelése, hidraulikus bekötése", "egyseg": "db", "norma_ora": 7.50, "rezsi": 11500},
    {"kod": "ÖN-26-4510", "nev": "Falba épített WC tartály (Geberit) szerelése, csészével", "egyseg": "db", "norma_ora": 3.20, "rezsi": 10800},
    {"kod": "ÖN-26-4520", "nev": "Mosdó vagy mosogató felszerelése csapteleppel, szifonnal", "egyseg": "db", "norma_ora": 1.80, "rezsi": 10800},
    {"kod": "ÖN-26-4610", "nev": "MSZ EN 806-4 műszeres nyomáspróba és jegyzőkönyvezés", "egyseg": "alkalom", "norma_ora": 1.50, "rezsi": 10800},
    {"kod": "ÖN-26-4710", "nev": "SOS csőtörés hibafeltárás, szakaszolás és helyreállítás", "egyseg": "alkalom", "norma_ora": 3.00, "rezsi": 12500}
]

def terc_kalkulacio(kosar: list) -> dict:
    munka = sum(szam_tisztit(x.get("Összesen", 0)) for x in kosar if x.get("Típus") == "Munkadíj")
    anyag = sum(szam_tisztit(x.get("Összesen", 0)) for x in kosar if x.get("Típus") == "Anyag")
    norma_ora = 0.0
    for x in kosar:
        nev = str(x.get("Megnevezés", "")).lower()
        menny = float(x.get("Mennyiség", 1) or 1)
        if x.get("NormaOra"):
            norma_ora += float(x["NormaOra"]) * menny
        elif x.get("Típus") == "Munkadíj":
            talalt = next((t["norma_ora"] for t in TERC_2026_NORMA_TETELEK if any(s in nev for s in t["nev"].lower().split() if len(s) > 3)), 1.0)
            norma_ora += talalt * menny
    return {
        "munkadij": munka, "anyag": anyag, "vegosszeg": munka + anyag,
        "norma_ora": round(norma_ora, 2),
        "rezsi_oradij": int(munka / norma_ora) if norma_ora > 0 else EVOSZ_2026_REZSIORADIJ
    }
def ertesitesek_lekerdezese(sb) -> list:
    lista = []
    ma = date.today()
    holnap = ma + timedelta(days=1)
    try:
        for r in (sb.table("naptar").select("*").execute().data or []):
            if r.get("nap_zarolva"):
                continue
            d_str = str(r.get("datum", ""))
            if d_str == str(ma):
                lista.append({"cim": f"⏰ MA ({r.get('idosav')})", "szoveg": f"{r.get('ugyfel')} — {r.get('feladat')}"})
            elif d_str == str(holnap):
                lista.append({"cim": f"⏰ HOLNAP ({r.get('idosav')})", "szoveg": f"{r.get('ugyfel')} — {r.get('feladat')}"})
    except Exception:
        pass
    try:
        for a in (sb.table("ajanlatok").select("*").execute().data or []):
            st_txt = str(a.get("statusz", "")).lower()
            if "ügyfél által elfogadva" in st_txt:
                lista.append({"cim": f"✅ ELFOGADVA ({a.get('sorszam','')})", "szoveg": f"{a.get('ugyfel')} — {a.get('vegosszeg')} HUF"})
            elif "ügyfél által elutasítva" in st_txt:
                lista.append({"cim": f"❌ ELUTASÍTVA ({a.get('sorszam','')})", "szoveg": f"{a.get('ugyfel')} — {a.get('vegosszeg')} HUF"})
    except Exception:
        pass
    return lista

def gmail_fiok_betolt(sb) -> dict:
    if os.path.exists("gmail_fiok.json"):
        try:
            d = json.load(open("gmail_fiok.json", "r", encoding="utf-8"))
            if d.get("email") and d.get("jelszo"):
                return d
        except Exception:
            pass
    try:
        adat = sb.storage.from_(BUCKET_NEV).download("rendszer/gmail_fiok.json")
        if adat:
            d = json.loads(adat.decode("utf-8"))
            with open("gmail_fiok.json", "w", encoding="utf-8") as fp:
                json.dump(d, fp)
            return d
    except Exception:
        pass
    return {"email": "", "jelszo": os.environ.get("SMTP_JELSZO", "")}

def gmail_fiok_ment(sb, email_cim: str, app_jelszo: str):
    adat = {"email": email_cim.strip(), "jelszo": app_jelszo.replace(" ", "").strip()}
    with open("gmail_fiok.json", "w", encoding="utf-8") as fp:
        json.dump(adat, fp)
    try:
        sb.storage.from_(BUCKET_NEV).upload("rendszer/gmail_fiok.json", json.dumps(adat).encode("utf-8"), {"x-upsert": "true"})
    except Exception:
        pass

def email_kuldes_valaszgombokkal(felado: str, jelszo: str, cimzett: str, targy: str, szoveg: str, sorszam: str, csatolmanyok: list):
    msg = EmailMessage()
    msg["Subject"] = targy
    msg["From"] = felado.strip()
    msg["To"] = cimzett.strip()
    msg.set_content(szoveg)
    elf_u = f"mailto:{felado.strip()}?subject={urllib.parse.quote(f'ELFOGADVA [{sorszam}]')}&body={urllib.parse.quote(f'A(z) {sorszam} ajánlatot ELFOGADOM.')}"
    elu_u = f"mailto:{felado.strip()}?subject={urllib.parse.quote(f'ELUTASITVA [{sorszam}]')}&body={urllib.parse.quote(f'A(z) {sorszam} ajánlatot ELUTASÍTOM.')}"
    html_b = f"<div style='font-family:Arial;max-width:600px;margin:auto;border:2px solid #0B2545;border-radius:10px;'><div style='background:#0B2545;color:#D4AF37;padding:14px;text-align:center;'><h3>CL-AquaPipe ({sorszam})</h3></div><div style='padding:16px;white-space:pre-line;'>{szoveg}</div><div style='padding:14px;text-align:center;background:#F1F5F9;'><a href='{elf_u}' style='background:#16A34A;color:#FFF;padding:12px 20px;text-decoration:none;border-radius:6px;font-weight:bold;margin:4px;'>✅ ELFOGADÁS</a><a href='{elu_u}' style='background:#DC2626;color:#FFF;padding:12px 20px;text-decoration:none;border-radius:6px;font-weight:bold;margin:4px;'>❌ ELUTASÍTÁS</a></div></div>"
    msg.add_alternative(html_b, subtype="html")
    for fnev, fbytes in csatolmanyok:
        mt, stp = ("image", "jpeg") if fnev.lower().endswith((".jpg", ".jpeg")) else (("image", "png") if fnev.lower().endswith(".png") else ("application", "pdf"))
        msg.add_attachment(fbytes, maintype=mt, subtype=stp, filename=fnev)
    with smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=20) as smtp:
        smtp.login(felado.strip(), jelszo.replace(" ", "").strip())
        smtp.send_message(msg)

def gmail_szinkron_es_valaszok(felado: str, jelszo: str, sb, limit: int = 12) -> list:
    levelek = []
    mail = imaplib.IMAP4_SSL(IMAP_HOST, 993)
    mail.login(felado.strip(), jelszo.replace(" ", "").strip())
    mail.select("INBOX")
    _, data = mail.search(None, "ALL")
    for num in reversed(data[0].split()[-limit:]):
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
            sb.table("ajanlatok").update({"statusz": "✅ Ügyfél által elfogadva"}).eq("sorszam", m_elf.group(1).upper()).execute()
        elif m_elu and sb:
            sb.table("ajanlatok").update({"statusz": "❌ Ügyfél által elutasítva"}).eq("sorszam", m_elu.group(1).upper()).execute()
        else:
            levelek.append({"felado": frm, "targy": subj, "datum": dat, "szoveg": body[:1000]})
    mail.logout()
    return levelek
def elo_web_keres(kerdes: str, max_db: int = 8) -> list:
    eredm = []
    try:
        qw = urllib.parse.quote(kerdes)
        wh = "hu." + "wikipedia.org"
        wurl = f"https://{wh}/w/api.php?action=query&list=search&srsearch={qw}&format=json&utf8=1"
        wd = json.loads(urllib.request.urlopen(urllib.request.Request(wurl, headers={"User-Agent": "CL-AquaPipe/4.0"}), timeout=6).read().decode("utf-8"))
        for sr in wd.get("query", {}).get("search", [])[:5]:
            title = sr.get("title", "")
            snip = re.sub(r"<.*?>", "", sr.get("snippet", ""))
            eredm.append({"cim": f"Műszaki Tudástár: {title}", "leiras": snip, "ar": 0})
    except Exception:
        pass
    try:
        q = urllib.parse.quote(kerdes)
        host = "news." + "google.com"
        url = f"https://{host}/rss/search?q={q}&hl=hu&gl=HU&ceid=HU:hu"
        root = ET.fromstring(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=6).read())
        for item in root.findall(".//item")[:max_db]:
            c = (item.findtext("title") or "").strip()
            d = re.sub(r"<.*?>", "", item.findtext("description") or "").strip()
            ar_m = re.search(r"(\d[\d\s\.]{1,8})\s*(Ft|HUF)", f"{c} {d}", re.IGNORECASE)
            if c:
                eredm.append({"cim": c, "leiras": d[:250], "ar": szam_tisztit(ar_m.group(1)) if ar_m else 0})
    except Exception:
        pass
    return eredm

def online_anyag_kereses(keresoszo: str) -> list:
    lista = elo_web_keres(f"{keresoszo} épületgépészet", max_db=6)
    katalogus = [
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
        {"Megnevezes": "Iszapleválasztó mágneses 3/4\" (Fernox TF1)", "Egyseg": "db", "Ar": 42900}
    ]
    for a in katalogus:
        if any(szo in a["Megnevezes"].lower() for szo in keresoszo.lower().split() if len(szo) > 2):
            lista.insert(0, {"cim": f"{a['Megnevezes']} ({a['Egyseg']})", "leiras": "2026-os irányadó magyar épületgépészeti listaár", "ar": a["Ar"]})
    return lista

def online_terc_2026_kereses(munka_nev: str) -> list:
    talalatok = []
    for t in TERC_2026_NORMA_TETELEK:
        if any(s in t["nev"].lower() or s in t["kod"].lower() for s in munka_nev.lower().split() if len(s) > 2):
            dij = int(t["norma_ora"] * t["rezsi"])
            talalatok.append({"cim": f"[{t['kod']}] {t['nev']} ({t['norma_ora']} normaóra / {t['egyseg']})", "leiras": f"2026 ÉVOSZ rezsióradíj: {t['rezsi']:,} Ft/ó | Számított egységár: {dij:,} Ft", "ar": dij, "norma_ora": t["norma_ora"]})
    for w in elo_web_keres(f"Építési normagyűjtemény 2026 TERC {munka_nev}", max_db=4):
        talalatok.append({"cim": f"[Online 2026] {w['cim']}", "leiras": w["leiras"], "ar": w["ar"], "norma_ora": 1.0})
    return talalatok

def ai_asszisztens_valasz(kerdes: str) -> str:
    tudas = {}
    if os.path.exists(AI_TUDAS_FAJL):
        try:
            tudas = json.load(open(AI_TUDAS_FAJL, "r", encoding="utf-8"))
        except Exception:
            tudas = {}
    k_low = kerdes.lower().strip()
    if k_low in tudas:
        return f"🧠 **Mentett tudásbázisból:**\n\n{tudas[k_low]}"

    web = elo_web_keres(kerdes, max_db=8)
    if web:
        valasz = "\n\n".join([f"• **{x['cim']}**\n  {x['leiras']}" for x in web])
        tudas[k_low] = valasz
        try:
            json.dump(tudas, open(AI_TUDAS_FAJL, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        except Exception:
            pass
        return f"🌐 **Élő online szakmai találatok (automatikusan elmentve):**\n\n{valasz}"
    return "ℹ️ Nem érkezett válasz az internetről — ellenőrizd a hálózati kapcsolatot!"
