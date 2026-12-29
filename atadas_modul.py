import kiszallas_kozponti as kk
import os
import json
from datetime import datetime
import streamlit as st
import kozos_motor as km
import dokumentumok as dok
import nyomasproba_modul as npm

ATADAS_OPCIO_FAJL = "atadas_opciok.json"

ALAP_ATADAS_OPCIOK = [
    "A kivitelezés a szerződés és a szabványok szerint hiánytalanul elkészült",
    "A próbaüzem és a rendszerszintű működéspróba sikeresen megtörtént",
    "A kezelési, üzemeltetési és karbantartási útmutató átadásra került",
    "A munkaterület tiszta, rendeltetésszerű használatra alkalmas állapotban átadva",
    "A Megrendelő a teljesítést mennyiségi és minőségi kifogás nélkül átvette"
]

def _opciok_betolt():
    if os.path.exists(ATADAS_OPCIO_FAJL):
        try:
            adat = json.load(open(ATADAS_OPCIO_FAJL, "r", encoding="utf-8"))
            if isinstance(adat, list) and adat:
                return adat
        except Exception:
            pass
    return list(ALAP_ATADAS_OPCIOK)

def _opciok_ment(lista):
    with open(ATADAS_OPCIO_FAJL, "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=2)
def atadas_varazslo_urlap(sb, cs: dict):
    ny_ssz = cs.get("sorszam", "")
    u = cs.get("ugyfel", {})
    tetelek_k = f"at_tetelek_{ny_ssz}"
    if tetelek_k not in st.session_state:
        st.session_state[tetelek_k] = [{"nev": "", "gysz": "", "jot": "36 hónap"}]

    st.markdown(f"<div class='kartya-doboz'><h4 style='color:#D4AF37; margin:0;'>✅ Műszaki Átadás-átvétel & Jótállási Jegy (Alapdokumentum: {ny_ssz})</h4></div>", unsafe_allow_html=True)
    if st.button("❌ Átadás varázsló bezárása", key=f"at_bezar_{ny_ssz}"):
        st.session_state["aldok_mod"] = None
        st.rerun()

    st.markdown("**1. Beépített berendezések, rendszerek és főbb anyagok listája:**")
    tetelek = st.session_state[tetelek_k]
    for idx, t in enumerate(list(tetelek)):
        c1, c2, c3, c4 = st.columns([3.2, 2.3, 1.7, 0.6])
        t["nev"] = c1.text_input("Berendezés / Rendszer / Anyag:", value=t.get("nev", ""), placeholder="pl. Hajdu Z80 EK-1 bojler", key=f"at_n_{ny_ssz}_{idx}")
        t["gysz"] = c2.text_input("Gyári szám / Típus / Menny.:", value=t.get("gysz", ""), placeholder="pl. SN-2026-8841", key=f"at_g_{ny_ssz}_{idx}")
        t["jot"] = c3.text_input("Jótállási időtartam:", value=t.get("jot", "36 hónap"), placeholder="pl. 36 hónap / 10 év", key=f"at_j_{ny_ssz}_{idx}")
        if len(tetelek) > 1:
            c4.write("")
            c4.write("")
            if c4.button("❌", key=f"at_del_{ny_ssz}_{idx}", help="Tétel törlése"):
                tetelek.pop(idx)
                st.rerun()

    if st.button("➕ Új berendezés / rendszer / anyag hozzáadása", key=f"at_add_ber_{ny_ssz}"):
        tetelek.append({"nev": "", "gysz": "", "jot": "36 hónap"})
        st.rerun()

    st.markdown("---")
    st.markdown("**2. Műszaki átadási és jótállási ellenőrzőpontok (szabadon bővíthető):**")
    opciok = _opciok_betolt()
    kijelolt_opciok = []
    for o_idx, op_szov in enumerate(list(opciok)):
        oc1, oc2 = st.columns([6.4, 0.6])
        pipa = oc1.checkbox(f"[ X ] {op_szov}", value=True, key=f"at_op_{ny_ssz}_{o_idx}")
        kijelolt_opciok.append((pipa, op_szov))
        if oc2.button("❌", key=f"at_op_del_{ny_ssz}_{o_idx}", help="Opció végleges törlése"):
            opciok.pop(o_idx)
            _opciok_ment(opciok)
            st.rerun()

    uo1, uo2 = st.columns([5.2, 1.8])
    uj_op = uo1.text_input("Új egyedi opció / feltétel felvétele:", placeholder="Írj be egy új műszaki vagy jótállási feltételt...", key=f"at_uj_op_{ny_ssz}", label_visibility="collapsed")
    if uo2.button("➕ Új opció mentése", key=f"at_uj_op_btn_{ny_ssz}", use_container_width=True):
        if uj_op.strip() and uj_op.strip() not in opciok:
            opciok.append(uj_op.strip())
            _opciok_ment(opciok)
            st.rerun()

    st.markdown("---")
    at_megj = st.text_area("Átadás-átvételi megjegyzés / Egyedi jótállási és karbantartási feltételek:", key=f"at_megj_{ny_ssz}", height=100)

    megr_sig = npm._erintokepernyos_alairas_pad(f"at_megr_{ny_ssz}")

    if st.button("💾 MŰSZAKI ÁTADÁSI JEGYZŐKÖNYV & JÓTÁLLÁS MENTÉSE", type="primary", use_container_width=True, key=f"at_ment_{ny_ssz}"):
        ma_s = datetime.now().strftime("%Y.%m.%d.")
        at_ssz = f"{ny_ssz}-ATD-{len(cs.get('dokumentumok', [])) + 1:02d}"
        ber_sorok = []
        for b_i, b_t in enumerate(tetelek, 1):
            if b_t.get("nev", "").strip() or b_t.get("gysz", "").strip():
                ber_sorok.append(f"{b_i}. {b_t.get('nev') or '-'}  |  Gyári sz./Paraméter: {b_t.get('gysz') or '-'}  |  Jótállás: {b_t.get('jot') or '-'}")
        if not ber_sorok:
            ber_sorok = ["Beépített berendezések / rendszerek: A mellékelt tételes ajánlat / szerződés szerint"]

        szov_lista = ["BEÉPÍTETT BERENDEZÉSEK, RENDSZEREK ÉS ANYAGOK:"] + ber_sorok + ["", "MŰSZAKI ÉS JÓTÁLLÁSI NYILATKOZATOK:"]
        for p_ok, p_txt in kijelolt_opciok:
            szov_lista.append(dok.jelolonegyzet(p_ok, p_txt))
        szov_lista += ["", f"MEGJEGYZÉS / EGYEDI FELTÉTELEK:\n{at_megj}"]

        at_fotok_up = st.file_uploader("📸 Helyszíni fotók csatolása a jegyzőkönyv mellékletébe (opcionális, JPG/PNG):", type=["jpg","jpeg","png"], accept_multiple_files=True, key="at_foto_up")
        at_csatolt_fotok = [{"bytes": f.read(), "cimke": f.name} for f in at_fotok_up] if at_fotok_up else []
        megr_sig_fajl = None
        if megr_sig:
            megr_sig_fajl = f"_tmp_at_sig_{ny_ssz}.png"
            with open(megr_sig_fajl, "wb") as f:
                f.write(megr_sig)

        pb = dok.general_hivatalos_dokumentum({
            "dok_cim": "MŰSZAKI ÁTADÁS-ÁTVÉTELI JEGYZŐKÖNYV ÉS JÓTÁLLÁSI JEGY",
            "sorszam": at_ssz,
            "datum": ma_s,
            "hivatkozas_fejlec": f"Alapdokumentum sorszáma: {ny_ssz}",
            "profil_pillanatkep": cs.get("profil_pillanatkep", {}),
            "ugyfel_nev": u.get("nev", ""),
            "ugyfel_cim": f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}",
            "ugyfel_tel": u.get("tel", ""),
            "ugyfel_email": u.get("email", ""),
            "torzs_szoveg": "\n".join(szov_lista),
            "vallalkozo_alairas": "vallalkozo_alairas.png" if os.path.exists("vallalkozo_alairas.png") else None,
            "ugyfel_alairas": megr_sig_fajl,
            "helyszini_fotok": at_csatolt_fotok
        }).getvalue()

        if megr_sig_fajl and os.path.exists(megr_sig_fajl):
            os.remove(megr_sig_fajl)

        pfn = f"{at_ssz}_Muszaki_Atadas_Jotallas.pdf"
        os.makedirs("Mentett_PDF_Ajanlatok", exist_ok=True)
        with open(os.path.join("Mentett_PDF_Ajanlatok", pfn), "wb") as f:
            f.write(pb)
        try:
            if sb:
                km.biztonsagos_upload(sb, f"csomagok/{ny_ssz}/{pfn}", pb, "application/pdf")
        except Exception:
            pass
        cs.setdefault("dokumentumok", []).append({"cim": f"Műszaki Átadás & Jótállás ({at_ssz})", "fajlnev": pfn, "utvonal": f"csomagok/{ny_ssz}/{pfn}", "datum": ma_s})
        km.csomag_hozzaad_vagy_frissit(sb, cs)
        st.session_state["aldok_mod"] = None
        st.success("✅ Műszaki Átadás-átvételi Jegyzőkönyv & Jótállási Jegy elmentve a dossziéba!")
        st.rerun()