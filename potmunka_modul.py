import kiszallas_kozponti as kk

import os
import csv
import fitz
from datetime import datetime
import streamlit as st
import kozos_motor as km
import dokumentumok as dok
import nyomasproba_modul as npm

def _arlista_betolt():
    tetelek = []
    if os.path.exists("anyaglista.csv"):
        try:
            with open("anyaglista.csv", "r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f, delimiter=";"):
                    nev = (row.get("nev") or "").strip()
                    kat = (row.get("kategoria") or "Anyag").strip()
                    marka = (row.get("marka") or "").strip()
                    ar = int(km.szam_tisztit(row.get("brutto_ar", 0)))
                    if nev:
                        cimke = f"[ANYAG] {nev} ({marka}) — {ar:,} Ft".replace(",", " ")
                        tetelek.append({"cimke": cimke, "nev": nev, "tipus": "Anyag", "egyseg": "db", "ar": ar, "kat": kat})
        except Exception:
            pass
    if os.path.exists("sajat_munkadijak.csv"):
        try:
            with open("sajat_munkadijak.csv", "r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f, delimiter=";"):
                    nev = (row.get("Megnevezes") or "").strip()
                    kat = (row.get("Kategoria") or "Munkadíj").strip()
                    egy = (row.get("Egyseg") or "db").strip()
                    tol = int(km.szam_tisztit(row.get("Tol", 0)))
                    ig = int(km.szam_tisztit(row.get("Ig", 0)))
                    ar = ig if ig > 0 else tol
                    if nev:
                        cimke = f"[MUNKADÍJ] {nev} ({egy}) — {ar:,} Ft".replace(",", " ")
                        tetelek.append({"cimke": cimke, "nev": nev, "tipus": "Munkadíj", "egyseg": egy, "ar": ar, "kat": kat})
        except Exception:
            pass
    return tetelek
def _pm_pdf_epites(cs: dict, pmv: dict, ssz_elo: str, ma_s: str, sig_fajl=None):
    u = cs.get("ugyfel", {})
    tetelek_szov = []
    ossz_netto = 0
    for idx, t in enumerate(pmv.get("tetelek", []), 1):
        menny = float(t.get("mennyiseg", 1))
        ear = int(km.szam_tisztit(t.get("egysegar", 0)))
        sor_oss = int(round(menny * ear))
        ossz_netto += sor_oss
        tetelek_szov.append(
            f"{idx}. [{t.get('tipus', 'Tétel')}] {t.get('megnevezes', '')} — "
            f"{menny:g} {t.get('egyseg', 'db')} x {ear:,} Ft = {sor_oss:,} Ft".replace(",", " ")
        )
    if not tetelek_szov:
        tetelek_szov = ["1. Egyedi pótmunka tétel (részletezés az indoklásban)"]

    afa_kulcs = int(pmv.get("afa_kulcs", 27))
    afa_oss = int(round(ossz_netto * afa_kulcs / 100.0))
    brutto_oss = ossz_netto + afa_oss

    pipa_sorok = [
        dok.jelolonegyzet(pmv.get("p_helyszin", True), "A pótmunka szükségessége a helyszíni feltárás / megrendelői igény alapján igazoltan felmerült"),
        dok.jelolonegyzet(pmv.get("p_ar", True), "A Megrendelő a pótmunka tételes díjazását és elszámolási módját elfogadja"),
        dok.jelolonegyzet(pmv.get("p_hatarido", True), "A pótmunka elvégzésével arányosan a kivitelezési határidő módosul")
    ]

    torzs = "\n".join([
        f"PÓTMUNKA TÁRGYA: {pmv.get('targy', 'Szerződésen felüli épületgépészeti pótmunka')}",
        f"MŰSZAKI INDOKLÁS:\n{pmv.get('indoklas', '')}",
        "",
        "TÉTELES PÓTMUNKA KALKULÁCIÓ:",
        *tetelek_szov,
        "",
        f"PÓTMUNKA ÖSSZESEN (Nettó): {ossz_netto:,} Ft".replace(",", " "),
        f"ÁFA ({afa_kulcs}%): {afa_oss:,} Ft".replace(",", " "),
        f"PÓTMUNKA VÉGÖSSZEG (Bruttó): {brutto_oss:,} Ft".replace(",", " "),
        "",
        "NYILATKOZATOK ÉS ZÁRADÉK:",
        *pipa_sorok,
        pmv.get("zaradek", "")
    ])

    cs_adat = {
        "dok_cim": "PÓTMUNKA-MEGRENDELŐ ÉS DÍJMEGÁLLAPODÁS",
        "sorszam": ssz_elo,
        "datum": ma_s,
        "hivatkozas_fejlec": f"Alapdokumentum / Szerződés sorszáma: {cs.get('sorszam', '')}",
        "profil_pillanatkep": cs.get("profil_pillanatkep", {}),
        "ugyfel_nev": u.get("nev", ""),
        "ugyfel_cim": f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}",
        "ugyfel_tel": u.get("tel", ""),
        "ugyfel_email": u.get("email", ""),
        "torzs_szoveg": torzs,
        "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else None,
        "ugyfel_alairas": sig_fajl
    }
    return dok.general_hivatalos_dokumentum(cs_adat).getvalue(), brutto_oss
def potmunka_varazslo_urlap(sb, cs: dict):
    ny_ssz = cs.get("sorszam", "")
    pm_k = f"pm_varazslo_{ny_ssz}"
    if pm_k not in st.session_state:
        st.session_state[pm_k] = {
            "lepes": 0,
            "targy": "Szerződésen felüli épületgépészeti pótmunka",
            "indoklas": "Helyszíni feltárás / megrendelői módosítási igény alapján szükségessé vált többletmunka.",
            "tetelek": [{"megnevezes": "", "tipus": "Munkadíj", "mennyiseg": 1.0, "egyseg": "db", "egysegar": 0}],
            "afa_kulcs": 27,
            "p_helyszin": True,
            "p_ar": True,
            "p_hatarido": True,
            "zaradek": "Megrendelő a fenti pótmunkát és annak díjazását megrendeli. A pótmunka ellenértéke a végszámlával / külön részszámlával egyidejűleg esedékes."
        }
    pmv = st.session_state[pm_k]

    st.markdown(f"<div class='kartya-doboz'><h4 style='color:#D4AF37; margin:0;'>➕ Pótmunka-megrendelő Varázsló (Alapdokumentum: {ny_ssz})</h4></div>", unsafe_allow_html=True)
    if st.button("❌ Pótmunka varázsló bezárása", key=f"pm_bezar_{ny_ssz}"):
        st.session_state["aldok_mod"] = None
        st.rerun()

    l1, l2, l3 = st.columns(3)
    if l1.button("1. Tételek & Árlista", type="primary" if pmv["lepes"] == 0 else "secondary", use_container_width=True, key=f"pm_tab0_{ny_ssz}"):
        pmv["lepes"] = 0
        st.rerun()
    if l2.button("2. Indoklás & Feltételek", type="primary" if pmv["lepes"] == 1 else "secondary", use_container_width=True, key=f"pm_tab1_{ny_ssz}"):
        pmv["lepes"] = 1
        st.rerun()
    if l3.button("3. Oldalnézet, Aláírás & Mentés", type="primary" if pmv["lepes"] == 2 else "secondary", use_container_width=True, key=f"pm_tab2_{ny_ssz}"):
        pmv["lepes"] = 2
        st.rerun()

    st.markdown("---")
    with st.container(key=f"pm_step_box_{ny_ssz}_{pmv['lepes']}"):
        if pmv["lepes"] == 0:
            st.subheader("1. Pótmunka tételek (Központi árlista + Egyedi tételek)")
            osszes_ar = _arlista_betolt()
            if osszes_ar:
                st.markdown("**🔍 Gyors tétel-beemelés a Központi Anyaglistából és Saját Munkadíjakból:**")
                ak1, ak2 = st.columns([4.5, 1.5])
                ker = ak1.text_input("Keresés név, márka vagy kategória szerint:", placeholder="pl. cső, csaptelep, kiszállás, szerelés...", key=f"pm_ker_inp_{ny_ssz}")
                menny_be = ak2.number_input("Mennyiség:", min_value=0.1, value=1.0, step=1.0, key=f"pm_menny_inp_{ny_ssz}")
                szurt = [x for x in osszes_ar if not ker.strip() or ker.strip().lower() in x["cimke"].lower() or ker.strip().lower() in x["kat"].lower()]
                if szurt:
                    _rk_m = {}
                    try:
                        import sqlite3 as _sq
                        _rkp = os.path.join('Helyi_Adatbazis', 'epuletgepeszet_raktar.db')
                        if os.path.exists(_rkp):
                            _c = _sq.connect(_rkp)
                            _rk_m = {str(r[0]).lower(): float(r[1] or 0) for r in _c.execute('SELECT megnevezes, SUM(keszlet) FROM raktar_tetelek GROUP BY megnevezes').fetchall()}
                            _c.close()
                    except Exception:
                        pass
                    def _rk_j(s_txt):
                        nv = s_txt.split(' — ', 1)[0].strip().lower()
                        db = _rk_m.get(nv, 0)
                        return f'{s_txt}  [✅ Raktár: {int(db) if db.is_integer() else db}]' if db != 0 else f'{s_txt}  [⚠️ Raktár: 0]'
                    val_c_m = st.selectbox(f"Találatok ({len(szurt)} db):", [_rk_j(x["cimke"]) for x in szurt[:80]], key=f"pm_sel_box_{ny_ssz}")
                    val_c = val_c_m.split('  [', 1)[0]
                    val_o = next((x for x in szurt if x["cimke"] == val_c), None)
                    if val_o and st.button("➕ Kiválasztott árlistás tétel beemelése", key=f"pm_add_ar_btn_{ny_ssz}", use_container_width=True):
                        if len(pmv["tetelek"]) == 1 and not pmv["tetelek"][0].get("megnevezes", "").strip() and pmv["tetelek"][0].get("egysegar", 0) == 0:
                            pmv["tetelek"] = []
                        pmv["tetelek"].append({
                            "megnevezes": val_o["nev"],
                            "tipus": val_o["tipus"],
                            "mennyiseg": menny_be,
                            "egyseg": val_o["egyseg"],
                            "egysegar": val_o["ar"]
                        })
                        st.toast(f"Beemelve: {val_o['nev']}", icon="✅")
                        st.rerun()
            st.markdown("---")
            st.markdown("**📋 Pótmunka tétellista (szabadon szerkeszthető):**")
            for idx, t in enumerate(list(pmv["tetelek"])):
                c1, c2, c3, c4, c5, c6 = st.columns([3.0, 1.2, 1.0, 1.0, 1.4, 0.5])
                t["megnevezes"] = c1.text_input("Megnevezés:", value=t.get("megnevezes", ""), key=f"pm_tn_{ny_ssz}_{idx}")
                tip_op = ["Anyag", "Munkadíj", "Egyéb"]
                t_idx = tip_op.index(t.get("tipus", "Munkadíj")) if t.get("tipus") in tip_op else 1
                t["tipus"] = c2.selectbox("Típus:", tip_op, index=t_idx, key=f"pm_tt_{ny_ssz}_{idx}")
                t["mennyiseg"] = c3.number_input("Menny.:", min_value=0.0, value=float(t.get("mennyiseg", 1.0)), step=1.0, key=f"pm_tm_{ny_ssz}_{idx}")
                t["egyseg"] = c4.text_input("Egység:", value=t.get("egyseg", "db"), key=f"pm_te_{ny_ssz}_{idx}")
                t["egysegar"] = c5.number_input("Egységár (Ft):", min_value=0, value=int(t.get("egysegar", 0)), step=500, key=f"pm_ta_{ny_ssz}_{idx}")
                if len(pmv["tetelek"]) > 1:
                    c6.write("")
                    c6.write("")
                    if c6.button("❌", key=f"pm_tdel_{ny_ssz}_{idx}"):
                        pmv["tetelek"].pop(idx)
                        st.rerun()

            if st.button("➕ Új egyedi kézi tétel hozzáadása", key=f"pm_add_manual_{ny_ssz}"):
                pmv["tetelek"].append({"megnevezes": "", "tipus": "Munkadíj", "mennyiseg": 1.0, "egyseg": "db", "egysegar": 0})
                st.rerun()

            netto_sum = sum(int(round(float(x.get("mennyiseg", 0)) * int(x.get("egysegar", 0)))) for x in pmv["tetelek"])
            afa_op = [27, 0]
            pmv["afa_kulcs"] = st.selectbox("ÁFA kulcs (%):", afa_op, index=0 if pmv.get("afa_kulcs", 27) == 27 else 1, key=f"pm_afa_{ny_ssz}")
            brutto_sum = int(round(netto_sum * (1 + pmv["afa_kulcs"] / 100.0)))
            st.info(f"💰 Pótmunka összesen — Nettó: **{netto_sum:,} Ft** | Bruttó: **{brutto_sum:,} Ft**".replace(",", " "))

            if st.button("➡️ Tovább: Indoklás & Feltételek", type="primary", use_container_width=True, key=f"pm_next0_{ny_ssz}"):
                pmv["lepes"] = 1
                st.rerun()

        elif pmv["lepes"] == 1:
            st.subheader("2. Pótmunka Tárgya, Műszaki Indoklása és Feltételek")
            pmv["targy"] = st.text_input("Pótmunka tárgya:", value=pmv.get("targy", ""), key=f"pm_targy_{ny_ssz}")
            pmv["indoklas"] = st.text_area("Műszaki indoklás / Helyszíni feltárás leírása:", value=pmv.get("indoklas", ""), height=110, key=f"pm_indok_{ny_ssz}")
            pmv["p_helyszin"] = st.checkbox("[ X ] A pótmunka szükségessége a helyszíni feltárás / megrendelői igény alapján igazoltan felmerült", value=pmv.get("p_helyszin", True), key=f"pm_ph_{ny_ssz}")
            pmv["p_ar"] = st.checkbox("[ X ] A Megrendelő a pótmunka tételes díjazását és elszámolási módját elfogadja", value=pmv.get("p_ar", True), key=f"pm_pa_{ny_ssz}")
            pmv["p_hatarido"] = st.checkbox("[ X ] A pótmunka elvégzésével arányosan a kivitelezési határidő módosul", value=pmv.get("p_hatarido", True), key=f"pm_pt_{ny_ssz}")
            pmv["zaradek"] = st.text_area("Pénzügyi és teljesítési záradék (szabadon szerkeszthető):", value=pmv.get("zaradek", ""), height=100, key=f"pm_zar_{ny_ssz}")

            b1, b2 = st.columns(2)
            if b1.button("⬅️ Vissza: Tételek & Árlista", use_container_width=True, key=f"pm_prev1_{ny_ssz}"):
                pmv["lepes"] = 0
                st.rerun()
            if b2.button("➡️ Tovább: Oldalnézet, Aláírás & Mentés", type="primary", use_container_width=True, key=f"pm_next1_{ny_ssz}"):
                pmv["lepes"] = 2
                st.rerun()
        elif pmv["lepes"] == 2:
            st.subheader("3. Dokumentum Oldalnézet, Megrendelői Aláírás és Mentés a Csomagba")
            ma_s = datetime.now().strftime("%Y.%m.%d.")
            ssz_elo = f"{ny_ssz}-POT-{len(cs.get('dokumentumok', [])) + 1:02d}"

            megr_sig = npm._erintokepernyos_alairas_pad(f"pm_megr_{ny_ssz}")
            sig_tmp = None
            if megr_sig:
                sig_tmp = f"_tmp_pm_sig_{ny_ssz}.png"
                with open(sig_tmp, "wb") as f:
                    f.write(megr_sig)

            pdf_bytes, brutto_oss = _pm_pdf_epites(cs, pmv, ssz_elo, ma_s, sig_fajl=sig_tmp)

            with st.expander("👁️ Teljes A4-es Pótmunka-megrendelő Oldalnézet (150 DPI)", expanded=True):
                doc_v = fitz.open(stream=pdf_bytes, filetype="pdf")
                for pi in range(len(doc_v)):
                    st.image(doc_v.load_page(pi).get_pixmap(dpi=150).tobytes("png"), use_container_width=True)
                doc_v.close()

            m1, m2 = st.columns([1.3, 2.7])
            if m1.button("⬅️ Vissza a szerkesztéshez", use_container_width=True, key=f"pm_prev2_{ny_ssz}"):
                if sig_tmp and os.path.exists(sig_tmp):
                    os.remove(sig_tmp)
                pmv["lepes"] = 1
                st.rerun()

            if m2.button("💾 PÓTMUNKA-MEGRENDELŐ MENTÉSE A CSOMAGBA", type="primary", use_container_width=True, key=f"pm_save_{ny_ssz}"):
                if sig_tmp and os.path.exists(sig_tmp):
                    os.remove(sig_tmp)
                pfn = f"{ssz_elo}_Potmunka_Megrendelo.pdf"
                os.makedirs("Mentett_PDF_Ajanlatok", exist_ok=True)
                with open(os.path.join("Mentett_PDF_Ajanlatok", pfn), "wb") as f:
                    f.write(pdf_bytes)
                try:
                    if sb:
                        km.biztonsagos_upload(sb, f"csomagok/{ny_ssz}/{pfn}", pdf_bytes, "application/pdf")
                except Exception:
                    pass
                cs.setdefault("dokumentumok", []).append({
                    "cim": f"Pótmunka-megrendelő ({ssz_elo})",
                    "fajlnev": pfn,
                    "utvonal": f"csomagok/{ny_ssz}/{pfn}",
                    "datum": ma_s
                })
                cs["vegosszeg"] = int(km.szam_tisztit(cs.get("vegosszeg", 0))) + int(brutto_oss)
                km.csomag_hozzaad_vagy_frissit(sb, cs)
                del st.session_state[pm_k]
                st.session_state["aldok_mod"] = None
                st.success(f"✅ A(z) {ssz_elo} sorszámú Pótmunka-megrendelő elmentve a dossziéba!")
                st.rerun()


            try:
                import raktar_auto_levonas as _ral
                _ral.render_modul_keszlet_levonas(pmv.get("tetelek", []), ssz_elo, f"pm_levon_{ny_ssz}")
            except Exception:
                pass
