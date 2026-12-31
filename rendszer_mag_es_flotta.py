# -*- coding: utf-8 -*-
import json
import os
import sqlite3
from datetime import datetime
import streamlit as st
import kozos_motor as km

KONFIG_FAJL = "rendszer_kapcsolat.json"

def konfig_betolt():
    alap = {
        "ceg_kod": "CLAQUAPIPE-01",
        "ceg_nev": "CL-AquaPipe – Szabó László E.V.",
        "adoszam": "92285398-1-31",
        "tarolo_mod": "FELHO_ES_HELYI",
        "nas_utvonal": "",
        "okosotthon_api_aktiv": False,
        "szamlazo_tipus": "NINCS_BEKOTVE",
        "elo_kovetes_aktiv": False,
    }
    if os.path.exists(KONFIG_FAJL):
        try:
            with open(KONFIG_FAJL, "r", encoding="utf-8") as f:
                adat = json.load(f)
                alap.update(adat)
        except Exception:
            pass
    return alap

def konfig_ment(uj_adat):
    akt = konfig_betolt()
    akt.update(uj_adat)
    with open(KONFIG_FAJL, "w", encoding="utf-8") as f:
        json.dump(akt, f, ensure_ascii=False, indent=2)
    return akt

def adatbazis_init():
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS raktar (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        megnevezes TEXT NOT NULL,
        mennyiseg REAL DEFAULT 0,
        egyseg TEXT DEFAULT 'db'
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS szervizautok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        auto_kod TEXT UNIQUE NOT NULL,
        megnevezes TEXT NOT NULL,
        rendszam TEXT,
        sofor_nev TEXT,
        pin_kod TEXT,
        aktiv INTEGER DEFAULT 1,
        letrehozva TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS auto_keszlet (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        auto_kod TEXT NOT NULL,
        raktar_id INTEGER,
        megnevezes TEXT NOT NULL,
        mennyiseg REAL DEFAULT 0,
        min_mennyiseg REAL DEFAULT 2,
        egyseg TEXT DEFAULT 'db'
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS raktar_selejt (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        datum TEXT,
        raktar_id INTEGER,
        megnevezes TEXT,
        mennyiseg REAL,
        egyseg TEXT,
        ok TEXT,
        rogzitette TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS segedanyag_csomagok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        csomag_kod TEXT UNIQUE NOT NULL,
        csomag_nev TEXT NOT NULL,
        munka_kategoria TEXT,
        leiras TEXT,
        osszetevok_json TEXT,
        csomag_ar_ft INTEGER DEFAULT 0,
        munkadij_ft INTEGER DEFAULT 0,
        aktiv_ugyfel_appban INTEGER DEFAULT 1
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS regionalis_partnerek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT UNIQUE NOT NULL,
        ceg_nev TEXT NOT NULL,
        adoszam TEXT NOT NULL,
        nyilvantartasi_szam TEXT,
        biztositas_kotveny TEXT,
        irsz_kozpont TEXT,
        hatosugar_km INTEGER DEFAULT 30,
        statusz TEXT DEFAULT 'ELBIRALAS_ALATT',
        regisztralva TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS okosotthon_esemenyek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        forras_rendszer TEXT,
        esemeny_tipus TEXT,
        ugyfel_azonosito TEXT,
        cim TEXT,
        gps_lat REAL,
        gps_lon REAL,
        statusz TEXT DEFAULT 'UJ_RIASZTAS',
        idopont TEXT
    )""")

    conn.commit()
    conn.close()

def nas_fajl_utvonal(almappa, fajlnev):
    cfg = konfig_betolt()
    alap_dir = cfg.get("nas_utvonal", "").strip() if cfg.get("tarolo_mod") == "NAS_ES_FELHO" and cfg.get("nas_utvonal") else "."
    cel_dir = os.path.join(alap_dir, almappa)
    os.makedirs(cel_dir, exist_ok=True)
    return os.path.join(cel_dir, fajlnev)
def render_flotta_selejt_es_bom_kozpont():
    adatbazis_init()
    cfg = konfig_betolt()
    ceg_kod = cfg.get("ceg_kod", "CLAQUAPIPE-01")

    st.markdown(
        f"<div style='background:#0B2545;color:#fff;padding:12px 16px;border-radius:10px;border-left:5px solid #D4AF37;margin-bottom:12px;'>"
        f"<b>🏢 Vállalati Azonosító (CEG_KOD):</b> <span style='color:#D4AF37;font-size:17px;font-weight:900;'>{ceg_kod}</span> "
        f"&nbsp;|&nbsp; <b>Tároló:</b> {cfg.get('tarolo_mod')}</div>",
        unsafe_allow_html=True,
    )

    t1, t2, t3, t4 = st.tabs([
        "🚐 Szervizautó Flotta & Áttárolás",
        "📦 Segédanyag Csomagok (BOM)",
        "🗑️ Selejt Leírás & Napló",
        "🔌 NAS, Okosotthon & Partner Kapu",
    ])

    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)

    with t1:
        st.subheader("🚐 Szervizautók kezelése (Rendszám & Sorszám alapú szinkron)")
        with st.form("uj_szervizauto_form"):
            c1, c2, c3, c4 = st.columns([1.3, 1, 1.2, 0.8])
            a_nev = c1.text_input("Szervizautó neve:", placeholder="pl. 01-es Szervizautó")
            a_rsz = c2.text_input("Rendszám:", placeholder="pl. ABC-123")
            a_sof = c3.text_input("Szerelő / Sofőr:", placeholder="pl. Szabó László")
            a_pin = c4.text_input("Mobil PIN:", value="1234", max_chars=8)
            if st.form_submit_button("➕ Új szervizautó hozzáadása", type="primary", use_container_width=True):
                if a_nev.strip():
                    auto_kod = f"AUTO-{a_rsz.strip().upper() or int(datetime.now().timestamp())}"
                    try:
                        conn.execute(
                            "INSERT INTO szervizautok (ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod, aktiv, letrehozva) VALUES (?,?,?,?,?,?,1,?)",
                            (ceg_kod, auto_kod, a_nev.strip(), a_rsz.strip().upper(), a_sof.strip(), a_pin.strip(), datetime.now().strftime("%Y-%m-%d")),
                        )
                        conn.commit()
                        st.success(f"Szervizautó rögzítve! Kód: {auto_kod}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Hiba: {e}")

        autok = conn.execute("SELECT id, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod, aktiv FROM szervizautok WHERE ceg_kod=?", (ceg_kod,)).fetchall()
        if autok:
            for a in autok:
                with st.expander(f"🚐 {a[2]} ({a[3] or 'Nincs rendszám'}) — Kód: {a[1]} | Sofőr: {a[4] or '-'} | Mobil PIN: {a[5] or '-'}"):
                    ea1, ea2, ea3, ea4, ea5 = st.columns([1.3, 0.9, 1.1, 0.8, 1.0])
                    uj_nev = ea1.text_input("Átnevezés:", value=a[2], key=f"anev_{a[0]}")
                    uj_rsz = ea2.text_input("Rendszám:", value=a[3] or "", key=f"arsz_{a[0]}")
                    uj_sof = ea3.text_input("Sofőr:", value=a[4] or "", key=f"asof_{a[0]}")
                    uj_pin = ea4.text_input("Mobil PIN:", value=a[5] or "", max_chars=8, key=f"apin_{a[0]}")
                    if ea5.button("💾 Módosítás mentése", key=f"asave_{a[0]}", use_container_width=True):
                        conn.execute("UPDATE szervizautok SET megnevezes=?, rendszam=?, sofor_nev=?, pin_kod=? WHERE id=?", (uj_nev.strip(), uj_rsz.strip().upper(), uj_sof.strip(), uj_pin.strip(), a[0]))
                        conn.commit()
                        st.success("Autó adatai frissítve!")
                        st.rerun()
                    if ea3.button("🗑️ Szervizautó törlése", key=f"adel_{a[0]}", use_container_width=True):
                        conn.execute("DELETE FROM auto_keszlet WHERE auto_kod=?", (a[1],))
                        conn.execute("DELETE FROM szervizautok WHERE id=?", (a[0],))
                        conn.commit()
                        st.warning(f"Szervizautó törölve: {a[2]} ({a[1]})")
                        st.rerun()

            st.markdown("#### 🔄 Készlet áttárolása Központi Raktárból Szervizautóba")
            raktar_sorok = conn.execute("SELECT id, megnevezes, mennyiseg, egyseg FROM raktar WHERE mennyiseg > 0 ORDER BY megnevezes").fetchall()
            if raktar_sorok:
                ca1, ca2, ca3, ca4 = st.columns([1.4, 1.4, 0.8, 0.8])
                cel_auto = ca1.selectbox("Cél szervizautó:", [f"{x[2]} ({x[1]})" for x in autok], key="attar_auto")
                sel_auto_kod = autok[[f"{x[2]} ({x[1]})" for x in autok].index(cel_auto)][1]
                val_tetel = ca2.selectbox("Raktári anyag:", [f"{r[1]} ({r[2]:g} {r[3]})" for r in raktar_sorok], key="attar_tetel")
                r_obj = raktar_sorok[[f"{r[1]} ({r[2]:g} {r[3]})" for r in raktar_sorok].index(val_tetel)]
                attar_db = ca3.number_input("Mennyiség:", min_value=0.1, max_value=float(r_obj[2]), value=1.0, step=1.0, key="attar_db")
                min_db = ca4.number_input("Min. riasztás:", min_value=0.0, value=2.0, step=1.0, key="attar_min")
                if st.button("🚚 Áttárolás a szervizautóba", type="primary", use_container_width=True, key="attar_btn"):
                    conn.execute("UPDATE raktar SET mennyiseg = MAX(0, mennyiseg - ?) WHERE id=?", (float(attar_db), int(r_obj[0])))
                    meglevo_ak = conn.execute("SELECT id FROM auto_keszlet WHERE ceg_kod=? AND auto_kod=? AND raktar_id=?", (ceg_kod, sel_auto_kod, int(r_obj[0]))).fetchone()
                    if meglevo_ak:
                        conn.execute("UPDATE auto_keszlet SET mennyiseg = mennyiseg + ?, min_mennyiseg=? WHERE id=?", (float(attar_db), float(min_db), meglevo_ak[0]))
                    else:
                        conn.execute(
                            "INSERT INTO auto_keszlet (ceg_kod, auto_kod, raktar_id, megnevezes, mennyiseg, min_mennyiseg, egyseg) VALUES (?,?,?,?,?,?,?)",
                            (ceg_kod, sel_auto_kod, int(r_obj[0]), r_obj[1], float(attar_db), float(min_db), r_obj[3] or "db"),
                        )
                    conn.commit()
                    st.success(f"Áttárolva ({attar_db:g} {r_obj[3]} {r_obj[1]}) -> {cel_auto}")
                    st.rerun()

            ak_lista = conn.execute("SELECT auto_kod, megnevezes, mennyiseg, min_mennyiseg, egyseg FROM auto_keszlet WHERE ceg_kod=?", (ceg_kod,)).fetchall()
            for ak in ak_lista:
                alacsony = float(ak[2]) <= float(ak[3])
                if alacsony:
                    st.warning(f"⚠️ FOGYÁS RIASZTÁS [{ak[0]}]: **{ak[1]}** — Csak **{ak[2]:g} {ak[4]}** maradt (Minimum: {ak[3]:g} {ak[4]})!")
                else:
                    st.caption(f"✅ [{ak[0]}] {ak[1]}: **{ak[2]:g} {ak[4]}**")
        else:
            st.info("Még nincs felvett szervizautó. Vedd fel az elsőt a fenti űrlapon!")

    with t2:

        # === VALODI 457 TETELES KOZPONTI RAKTARBOL BOM CSOMAG OSSZEALLITAS & MENTESE RAKTARBA ===
        st.markdown("---")
        st.markdown("### 📦 Új Segédanyag Csomag (BOM) összeállítása a Központi Raktárkészletből")
        import kozos_motor as _km_bom
        _sb_bom = _km_bom.get_sb()
        import kozponti_torzs_es_ar_hid as _hid_bom
        _raktar_lista = _hid_bom.valodi_raktar_457_betolt()
        if "bom_kosar" not in st.session_state:
            st.session_state["bom_kosar"] = []

        if _raktar_lista:
            _rk_keres = st.text_input("🔍 Keresés a központi raktárkészletben (név, méret, gyártó):", key="bom_rk_keres").strip().lower()
            _szurt_rk = [
                x for x in _raktar_lista
                if not _rk_keres or _rk_keres in f"{x.get('nev','')} {x.get('megnevezes','')} {x.get('gyarto','')} {x.get('meret','')}".lower()
            ]
            if _szurt_rk:
                bc1, bc2, bc3 = st.columns([3.0, 1.0, 1.2])
                _val_rk = bc1.selectbox(
                    "Válassz raktári tételt a csomaghoz:",
                    range(len(_szurt_rk)),
                    format_func=lambda i: f"{_szurt_rk[i].get('nev') or _szurt_rk[i].get('megnevezes')} ({_szurt_rk[i].get('meret','')}) — {_km_bom.szam_tisztit(_szurt_rk[i].get('eladasi_ar') or _szurt_rk[i].get('ar') or 0):,} Ft/{_szurt_rk[i].get('egyseg','db')}",
                    key="bom_sel_rk",
                )
                _val_menny = bc2.number_input("Mennyiség:", min_value=0.5, value=1.0, step=0.5, key="bom_menny_rk")
                if bc3.button("➕ Hozzáadás a csomaghoz", use_container_width=True, key="bom_add_item"):
                    it = _szurt_rk[_val_rk]
                    st.session_state["bom_kosar"].append({
                        "nev": f"{it.get('nev') or it.get('megnevezes')} {it.get('meret','')}".strip(),
                        "mennyiseg": float(_val_menny),
                        "egyseg": str(it.get("egyseg") or "db"),
                        "ar_ft": int(_km_bom.szam_tisztit(it.get("eladasi_ar") or it.get("ar") or 0)),
                    })
                    st.rerun()

        if st.session_state["bom_kosar"]:
            st.info("📋 **Összeállított csomag tartalma:**")
            _ossz_csomag_ar = 0
            for elem in st.session_state["bom_kosar"]:
                sor_ar = int(elem["ar_ft"] * elem["mennyiseg"])
                _ossz_csomag_ar += sor_ar
                st.write(f"• **{elem['nev']}** — {elem['mennyiseg']} {elem['egyseg']} ({sor_ar:,} Ft)")
            st.success(f"💰 Csomag teljes értéke: **{_ossz_csomag_ar:,} Ft**")

            bn1, bn2, bn3 = st.columns([2.2, 1.3, 1.0])
            _cs_nev = bn1.text_input("Csomag elnevezése (pl. Csaptelep szerelő készlet):", key="bom_uj_csomag_nev").strip()
            _cs_kat = bn2.selectbox("Kategória:", ["Vízszerelés", "Fűtésszerelés", "Duguláselhárítás", "SOS Kárelhárítás"], key="bom_uj_csomag_kat")
            _cs_db = bn3.number_input("Raktárba kerülő csomag (db):", min_value=1, value=1, step=1, key="bom_cs_raktar_db")

            s_col1, s_col2 = st.columns([2.5, 1.0])
            if s_col1.button("💾 Csomag Mentése & Rögzítése a Központi Raktárkészletbe (Áttárolható)", type="primary", use_container_width=True, key="bom_save_all"):
                if not _cs_nev:
                    st.error("⚠️ Add meg a csomag nevét!")
                else:
                    leiras_s = ", ".join(f"{x['nev']} ({x['mennyiseg']} {x['egyseg']})" for x in st.session_state["bom_kosar"])
                    c_b = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
                    c_b.execute(
                        "INSERT INTO bom_csomagok (ceg_kod, csomag_nev, kategoria, tetelek_json, leiras, letrehozva) VALUES (?,?,?,?,?,?)",
                        (ceg_kod, _cs_nev, _cs_kat, json.dumps(st.session_state["bom_kosar"], ensure_ascii=False), leiras_s, datetime.now().strftime("%Y-%m-%d %H:%M")),
                    )
                    c_b.commit()
                    c_b.close()
                    rk_akt = _km_bom.raktar_betolt(_sb_bom) or []
                    rk_akt.append({
                        "cikkszam": f"CSOMAG-{datetime.now().strftime('%H%M%S')}",
                        "gyarto": "CL-AquaPipe BOM",
                        "nev": f"[CSOMAG] {_cs_nev}",
                        "megnevezes": f"[CSOMAG] {_cs_nev}",
                        "fokategoria": "Segédanyag Csomag (BOM)",
                        "anyag": "Vegyes készlet",
                        "jeloles": "CSOMAG",
                        "meret": f"{len(st.session_state['bom_kosar'])} tétel",
                        "egyseg": "csomag",
                        "keszlet": int(_cs_db),
                        "min_keszlet": 1,
                        "beszerzesi_ar": int(_ossz_csomag_ar * 0.8),
                        "eladasi_ar": int(_ossz_csomag_ar),
                    })
                    _km_bom.raktar_ment(_sb_bom, rk_akt)
                    _hid_bom.valodi_raktar_csomag_ment(_cs_nev, int(_cs_db), int(_ossz_csomag_ar), len(st.session_state['bom_kosar']))
                    st.session_state["bom_kosar"] = []
                    st.success(f"✅ '{_cs_nev}' elmentve a BOM csomagok közé ÉS rögzítve a Központi Raktárkészletbe ({int(_cs_db)} csomag)!")
                    st.rerun()
            if s_col2.button("🧹 Csomag ürítése", use_container_width=True, key="bom_clear"):
                st.session_state["bom_kosar"] = []
                st.rerun()

        st.subheader("📦 Segédanyag Készlet / Előre Csomagolt Szerelési Egységcsomag (BOM)")
        with st.form("uj_bom_form"):
            b1, b2 = st.columns([1.5, 1])
            b_nev = b1.text_input("Csomag neve:", placeholder="pl. Standard csaptelep felújító készlet")
            b_kat = b2.selectbox("Munkatípus:", ["Csőtörés elhárítás", "Duguláselhárítás", "Csaptelep / Sarokszelep csere", "WC tartály javítás", "Általános szerelés"])
            b_ossz = st.text_area("Csomag tartalma (tételek):", placeholder="pl. 2 db 1/2-3/8 sarokszelep, 2 db flexicső, 1 tekercs teflonszalag, tömítéskészlet")
            bp1, bp2 = st.columns(2)
            b_anyag_ft = bp1.number_input("Csomag anyagára (Ft):", min_value=0, value=8500, step=500)
            b_munka_ft = bp2.number_input("Kapcsolt munkadíj egységár (Ft):", min_value=0, value=18000, step=1000)
            if st.form_submit_button("💾 Segédanyag csomag mentése", type="primary", use_container_width=True):
                if b_nev.strip():
                    ckod = f"BOM-{int(datetime.now().timestamp())}"
                    conn.execute(
                        "INSERT INTO segedanyag_csomagok (ceg_kod, csomag_kod, csomag_nev, munka_kategoria, leiras, osszetevok_json, csomag_ar_ft, munkadij_ft, aktiv_ugyfel_appban) VALUES (?,?,?,?,?,?,?,?,1)",
                        (ceg_kod, ckod, b_nev.strip(), b_kat, b_ossz.strip(), json.dumps([b_ossz.strip()], ensure_ascii=False), int(b_anyag_ft), int(b_munka_ft)),
                    )
                    conn.commit()
                    st.success(f"Segédanyag készlet elmentve: {b_nev} ({ckod})")
                    st.rerun()

        bomok = conn.execute("SELECT id, csomag_kod, csomag_nev, munka_kategoria, leiras, csomag_ar_ft, munkadij_ft FROM segedanyag_csomagok WHERE ceg_kod=?", (ceg_kod,)).fetchall()
        for bm in bomok:
            st.info(f"📦 **{bm[2]}** ({bm[1]}) | Kategória: *{bm[3]}* | Anyag: **{bm[5]:,} Ft** + Munkadíj: **{bm[6]:,} Ft**\n\nTartalom: {bm[4]}".replace(",", " "))

    with t3:
        st.subheader("🗑️ Raktárkészlet — Selejt Leírás")
        raktar_s = conn.execute("SELECT id, megnevezes, mennyiseg, egyseg FROM raktar WHERE mennyiseg > 0 ORDER BY megnevezes").fetchall()
        if raktar_s:
            sc1, sc2, sc3 = st.columns([1.5, 0.8, 1.5])
            s_val = sc1.selectbox("Selejtezendő tétel:", [f"{r[1]} (Készlet: {r[2]:g} {r[3]})" for r in raktar_s], key="sel_tetel")
            sr_obj = raktar_s[[f"{r[1]} (Készlet: {r[2]:g} {r[3]})" for r in raktar_s].index(s_val)]
            s_db = sc2.number_input("Selejt mennyiség:", min_value=0.1, max_value=float(sr_obj[2]), value=1.0, step=1.0, key="sel_db")
            s_ok = sc3.text_input("Selejtezés oka:", placeholder="pl. Sérült csomagolás / Gyári hibás", key="sel_ok")
            if st.button("🗑️ Selejt leírása a készletből", type="primary", use_container_width=True, key="sel_btn"):
                conn.execute("UPDATE raktar SET mennyiseg = MAX(0, mennyiseg - ?) WHERE id=?", (float(s_db), int(sr_obj[0])))
                conn.execute(
                    "INSERT INTO raktar_selejt (ceg_kod, datum, raktar_id, megnevezes, mennyiseg, egyseg, ok, rogzitette) VALUES (?,?,?,?,?,?,?,?)",
                    (ceg_kod, datetime.now().strftime("%Y-%m-%d %H:%M"), int(sr_obj[0]), sr_obj[1], float(s_db), sr_obj[3] or "db", s_ok.strip() or "Selejt", "Központi Admin"),
                )
                conn.commit()
                st.warning(f"Selejt leírva: {s_db:g} {sr_obj[3]} {sr_obj[1]}")
                st.rerun()

        selejtek = conn.execute("SELECT datum, megnevezes, mennyiseg, egyseg, ok FROM raktar_selejt WHERE ceg_kod=? ORDER BY id DESC LIMIT 15", (ceg_kod,)).fetchall()
        for sl in selejtek:
            st.caption(f"🗑️ **{sl[0]}** | {sl[1]} — **{sl[2]:g} {sl[3]}** *(Ok: {sl[4]})*")

    with t4:
        st.subheader("🔌 Rendszer-előkészítés: Vállalati Kód, NAS Szerver, Okosotthon & Partner Kapu")
        uj_ck = st.text_input("🏢 Saját Vállalati Azonosító (CEG_KOD):", value=ceg_kod, key="cfg_ceg_kod")
        mod_val = st.selectbox(
            "💾 Adat- és Fájltárolási mód:",
            ["FELHO_ES_HELYI", "NAS_ES_FELHO"],
            index=0 if cfg.get("tarolo_mod") == "FELHO_ES_HELYI" else 1,
            key="cfg_tmod",
        )
        nas_ut = st.text_input(
            "🖥️ NAS Hálózati Elérési Út (ha már van NAS):",
            value=cfg.get("nas_utvonal", ""),
            placeholder="pl. 192.168.1.50 / CL-AquaPipe_Archivum",
            key="cfg_nas",
        )
        okos_on = st.toggle(
            "🏠 Okosotthon Webhook / API Kapu előkészítése (Home Assistant / Loxone / Fibaro)",
            value=bool(cfg.get("okosotthon_api_aktiv", False)),
            key="cfg_okos",
        )
        if st.button("💾 Rendszerbeállítások mentése", type="primary", use_container_width=True, key="cfg_save"):
            konfig_ment({
                "ceg_kod": uj_ck.strip().upper() or "CLAQUAPIPE-01",
                "tarolo_mod": mod_val,
                "nas_utvonal": nas_ut.strip(),
                "okosotthon_api_aktiv": okos_on,
            })
            st.success("Vállalati kód, NAS és Okosotthon előkészítés elmentve!")
            st.rerun()

        st.info("🛡️ **Regionális Alvállalkozó / Partner Elbíráló Kapu:** Előkészítve (kizárólag valós adószámmal, EVNY/cégjegyzékszámmal és adminisztrátori jóváhagyással aktiválható).")
        szamlazo_txt = "Billingo / Számlázz." + "hu API híd & Élő szerelő-követés: Előkészítve (későbbi aktiválásra kész)."
        st.caption(f"🧾 {szamlazo_txt}")

    conn.close()
