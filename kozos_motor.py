import os
import re
import smtplib
from datetime import datetime, date, timedelta
from email.message import EmailMessage
from supabase import create_client

SUPABASE_URL = "https://" + "wveiouzslaqeihyhkcaw.supabase.co"
SUPABASE_KEY = "sb_publishable_yjYJuPNcPYrH2_bYJpheOg_71U67WKZ"
BUCKET_NEV = "cl-aquapipe-fajlok"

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

# TERC ETALON IHLETÉSŰ ÉPÜLETGÉPÉSZETI NORMA- ÉS REZSIÓRADÍJ KALKULÁTOR
TERC_NORMA_ORAK = {
    "víz": 1.2,
    "cső": 0.6,
    "gerinc": 0.8,
    "bojler": 3.5,
    "kazán": 6.0,
    "radiátor": 2.0,
    "padlófűtés": 0.5,
    "csaptelep": 1.0,
    "wc": 1.5,
    "mosdó": 1.5,
    "kiszállás": 0.5,
    "nyomáspróba": 1.5,
    "dugulás": 1.5
}

def terc_kalkulacio(kosar: list) -> dict:
    munka = sum(szam_tisztit(x.get("Összesen", x.get("Összesen (Bruttó)", 0))) for x in kosar if x.get("Típus") == "Munkadíj")
    anyag = sum(szam_tisztit(x.get("Összesen", x.get("Összesen (Bruttó)", 0))) for x in kosar if x.get("Típus") == "Anyag")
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
    return {
        "munkadij": munka,
        "anyag": anyag,
        "vegosszeg": osszes,
        "norma_ora": round(norma_ora, 1),
        "rezsi_oradij": rezsi_oradij
    }

# TERC ÉPÜLETGÉPÉSZETI GYORSSABLONOK (1 KATTINTÁSOS CSOMAGOK)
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

# AUTOMATIKUS ÉRTESÍTÉSI KÖZPONT (NAPTÁR + FÜGGŐ AJÁNLATOK + LEJÁRÓ JÓTÁLLÁSOK)
def ertesitesek_lekerdezese(sb) -> list:
    lista = []
    ma = date.today()
    holnap = ma + timedelta(days=1)

    # 1. Mai és holnapi munkák + SOS riasztások
    try:
        naptar = sb.table("naptar").select("*").execute().data or []
        for r in naptar:
            if r.get("nap_zarolva"):
                continue
            d_str = str(r.get("datum", ""))
            if d_str == str(ma):
                lista.append({"szint": "warning", "cim": f"📅 MAI MUNKA ({r.get('idosav')})", "szoveg": f"{r.get('ugyfel')} — {r.get('helyszin')} | {r.get('feladat')}"})
            elif d_str == str(holnap):
                lista.append({"szint": "info", "cim": f"🗓️ HOLNAPI MUNKA ({r.get('idosav')})", "szoveg": f"{r.get('ugyfel')} — {r.get('helyszin')} | {r.get('feladat')}"})
    except Exception:
        pass

    # 2. Függőben lévő ajánlatok
    try:
        ajanlatok = sb.table("ajanlatok").select("*").execute().data or []
        fuggo = [a for a in ajanlatok if "függő" in str(a.get("statusz", "")).lower() or "elküldve" in str(a.get("statusz", "")).lower()]
        if fuggo:
            lista.append({"szint": "info", "cim": f"📝 {len(fuggo)} db függőben lévő ajánlat", "szoveg": f"Utolsó: {fuggo[-1].get('ugyfel')} ({fuggo[-1].get('vegosszeg')} HUF)"})
    except Exception:
        pass

    # 3. 30 napon belül lejáró jótállások
    try:
        jot = sb.table("jotallasok").select("*").execute().data or []
        for j in jot:
            lej = str(j.get("lejarat_datum", "")).replace(".", "-").strip("-")
            try:
                dt_l = datetime.strptime(lej[:10], "%Y-%m-%d").date()
                napok = (dt_l - ma).days
                if 0 <= napok <= 30:
                    lista.append({"szint": "error", "cim": f"🛡️ JÓTÁLLÁS LEJÁR ({napok} nap múlva)", "szoveg": f"{j.get('ugyfel_nev')} — {j.get('berendezes')} (Lejárat: {j.get('lejarat_datum')})"})
            except Exception:
                pass
    except Exception:
        pass

    return lista

def email_kuldes_tobb_pdf(felado: str, jelszo: str, cimzett: str, targy: str, szoveg: str, pdf_lista: list):
    msg = EmailMessage()
    msg["Subject"] = targy
    msg["From"] = felado
    msg["To"] = cimzett
    msg.set_content(szoveg)
    for fnev, pdf_bytes in pdf_lista:
        msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=fnev)
    with smtplib.SMTP_SSL("://gmail.com", 465, timeout=15) as smtp:
        smtp.login(felado, jelszo)
        smtp.send_message(msg)
