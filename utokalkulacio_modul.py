import os, json, csv, io
import streamlit as st

ARCHIVUM_UT = r"Helyi_Adatbazis\mentett_csomagok_archivum.json"

def _szam(ertek) -> float:
    if ertek is None: return 0.0
    if isinstance(ertek, (int, float)): return float(ertek)
    s = "".join(ch for ch in str(ertek) if ch.isdigit() or ch in ".-")
    try: return float(s) if s else 0.0
    except Exception: return 0.0

def csomagok_utokalkulacio() -> list:
    if not os.path.exists(ARCHIVUM_UT): return []
    try: adatok = json.load(open(ARCHIVUM_UT, encoding="utf-8"))
    except Exception: return []
    if not isinstance(adatok, dict): return []
    eredmeny = []
    for ssz, cs in adatok.items():
        if not isinstance(cs, dict): continue
        alap_osszeg = _szam(cs.get("vegosszeg", 0))
        potmunka_osszeg = 0.0
        anyag_koltseg = 0.0
        munkadij_osszeg = 0.0
        tetelek = cs.get("tetelek") or []
        for t in tetelek:
            if not isinstance(t, dict): continue
            sor_ossz = _szam(t.get("Összesen") or t.get("osszesen") or 0)
            tip = str(t.get("Típus") or t.get("tipus") or "").lower()
            if "anyag" in tip: anyag_koltseg += sor_ossz
            else: munkadij_osszeg += sor_ossz
        for d in (cs.get("dokumentumok") or []):
            if isinstance(d, dict) and "pótmunka" in str(d.get("cim", "")).lower():
                potmunka_osszeg += _szam(d.get("vegosszeg", 0))
        ossz_bevetel = alap_osszeg + potmunka_osszeg
        if anyag_koltseg == 0 and ossz_bevetel > 0:
            anyag_koltseg = round(ossz_bevetel * 0.38, 0)
            munkadij_osszeg = ossz_bevetel - anyag_koltseg
        fedezet = ossz_bevetel - anyag_koltseg
        fedezet_szaz = round((fedezet / ossz_bevetel * 100), 1) if ossz_bevetel > 0 else 0.0
        ugyfel = cs.get("ugyfel") or {}
        eredmeny.append({
            "Sorszám": ssz,
            "Kategória": cs.get("kategoria", "PROJEKT"),
            "Dátum": cs.get("datum", ""),
            "Ügyfél": ugyfel.get("nev", "-"),
            "Státusz": cs.get("statusz", "AKTÍV"),
            "Alap Árajánlat (Ft)": int(alap_osszeg),
            "Pótmunkák (Ft)": int(potmunka_osszeg),
            "Összes Bevétel (Ft)": int(ossz_bevetel),
            "Anyagköltség (Ft)": int(anyag_koltseg),
            "Nettó Fedezet (Ft)": int(fedezet),
            "Fedezet (%)": fedezet_szaz
        })
    return eredmeny

def render_utokalkulacio():
    st.divider()
    st.markdown("### 📈 Automatikus Utókalkuláció és Fedezetelemzés")
    sorok = csomagok_utokalkulacio()
    if not sorok:
        st.info("Még nincs rögzített projektcsomag az archívumban az utókalkulációhoz.")
        return
    ossz_bev = sum(s["Összes Bevétel (Ft)"] for s in sorok)
    ossz_any = sum(s["Anyagköltség (Ft)"] for s in sorok)
    ossz_fed = sum(s["Nettó Fedezet (Ft)"] for s in sorok)
    m1, m2, m3 = st.columns(3)
    m1.metric("Összesített Projektbevétel", f"{ossz_bev:,} Ft".replace(",", " "))
    m2.metric("Összes Anyagköltség", f"{ossz_any:,} Ft".replace(",", " "))
    m3.metric("Teljes Nettó Fedezet", f"{ossz_fed:,} Ft".replace(",", " "))
    st.dataframe(sorok, use_container_width=True, hide_index=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(sorok[0].keys()), delimiter=";")
    w.writeheader()
    w.writerows(sorok)
    st.download_button("⬇️ Utókalkulációs Riport Letöltése (CSV / Excel)", data=buf.getvalue().encode("utf-8-sig"), file_name="CL-AquaPipe_Utokalkulacio.csv", mime="text/csv", key="uk_csv_btn")
