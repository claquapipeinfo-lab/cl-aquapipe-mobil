# -*- coding: utf-8 -*-
import base64
import json
import sqlite3
from datetime import datetime
import streamlit as st
import kozos_motor as km
import rendszer_mag_es_flotta as rmf

def studio_db_init():
    rmf.adatbazis_init()
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS ugyfel_app_tetelek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        varazslo_tipus TEXT NOT NULL,
        tetel_nev TEXT NOT NULL,
        leiras TEXT,
        bom_csomag_kod TEXT,
        munkadij_ft INTEGER DEFAULT 0,
        anyag_opciok_json TEXT,
        aktiv INTEGER DEFAULT 1,
        frissitve TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS zart_csatorna_uzenetek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        ugyfel_azonosito TEXT NOT NULL,
        ugyfel_nev TEXT,
        kuldo_szerep TEXT NOT NULL,
        uzenet_tipus TEXT DEFAULT 'CHAT',
        szoveg TEXT,
        media_utvonal TEXT,
        olvasva INTEGER DEFAULT 0,
        idopont TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS ugyfel_fiokok (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        ugyfel_azonosito TEXT UNIQUE NOT NULL,
        nev TEXT NOT NULL,
        telefon TEXT,
        email TEXT,
        cim TEXT,
        regisztralva TEXT
    )""")

    conn.commit()
    conn.close()

def zart_uzenet_kuld(sb, ceg_kod, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, szoveg, uzenet_tipus="CHAT", media_utvonal=""):
    studio_db_init()
    most = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    conn.execute(
        """INSERT INTO zart_csatorna_uzenetek
           (ceg_kod, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, uzenet_tipus, szoveg, media_utvonal, olvasva, idopont)
           VALUES (?,?,?,?,?,?,?,0,?)""",
        (ceg_kod, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, uzenet_tipus, szoveg, media_utvonal, most),
    )
    conn.commit()
    conn.close()

    if sb is not None:
        try:
            sb.table("zart_csatorna_uzenetek").insert({
                "ceg_kod": ceg_kod,
                "ugyfel_azonosito": ugyfel_azonosito,
                "ugyfel_nev": ugyfel_nev,
                "kuldo_szerep": kuldo_szerep,
                "uzenet_tipus": uzenet_tipus,
                "szoveg": szoveg,
                "media_utvonal": media_utvonal,
                "olvasva": False,
                "idopont": most,
            }).execute()
        except Exception:
            pass

def zart_uzenetek_lekerdez(ceg_kod, ugyfel_azonosito=None, limit=40):
    studio_db_init()
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    if ugyfel_azonosito:
        rows = conn.execute(
            "SELECT id, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, uzenet_tipus, szoveg, media_utvonal, olvasva, idopont FROM zart_csatorna_uzenetek WHERE ceg_kod=? AND ugyfel_azonosito=? ORDER BY id DESC LIMIT ?",
            (ceg_kod, ugyfel_azonosito, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, uzenet_tipus, szoveg, media_utvonal, olvasva, idopont FROM zart_csatorna_uzenetek WHERE ceg_kod=? ORDER BY id DESC LIMIT ?",
            (ceg_kod, limit),
        ).fetchall()
    conn.close()
    return rows


def studio_tetel_ment(sb, ceg_kod, kategoria, megnevezes, ar_ft, egyseg="db", leiras="", aktiv=True):
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    conn.execute("""CREATE TABLE IF NOT EXISTS ugyfel_app_tetelek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ceg_kod TEXT NOT NULL,
        kategoria TEXT NOT NULL,
        megnevezes TEXT NOT NULL,
        ar_ft INTEGER DEFAULT 0,
        egyseg TEXT DEFAULT 'db',
        leiras TEXT,
        aktiv INTEGER DEFAULT 1
    )""")
    meglevo = conn.execute(
        "SELECT id FROM ugyfel_app_tetelek WHERE ceg_kod=? AND kategoria=? AND megnevezes=?",
        (ceg_kod, kategoria, megnevezes),
    ).fetchone()
    if meglevo:
        conn.execute(
            "UPDATE ugyfel_app_tetelek SET ar_ft=?, egyseg=?, leiras=?, aktiv=? WHERE id=?",
            (int(ar_ft), egyseg, leiras, 1 if aktiv else 0, meglevo[0]),
        )
    else:
        conn.execute(
            "INSERT INTO ugyfel_app_tetelek (ceg_kod, kategoria, megnevezes, ar_ft, egyseg, leiras, aktiv) VALUES (?,?,?,?,?,?,?)",
            (ceg_kod, kategoria, megnevezes, int(ar_ft), egyseg, leiras, 1 if aktiv else 0),
        )
    conn.commit()
    conn.close()

def tavoli_ugyfel_app_szinkron(sb, ceg_kod):
    studio_db_init()
    cfg = rmf.konfig_betolt()
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    tetelek = conn.execute(
        "SELECT id, varazslo_tipus, tetel_nev, leiras, bom_csomag_kod, munkadij_ft, anyag_opciok_json FROM ugyfel_app_tetelek WHERE ceg_kod=? AND aktiv=1",
        (ceg_kod,),
    ).fetchall()
    bomok = conn.execute(
        "SELECT csomag_kod, csomag_nev, munka_kategoria, leiras, csomag_ar_ft, munkadij_ft FROM segedanyag_csomagok WHERE ceg_kod=? AND aktiv_ugyfel_appban=1",
        (ceg_kod,),
    ).fetchall()
    conn.close()

    csomag_payload = {
        "ceg_kod": ceg_kod,
        "ceg_nev": cfg.get("ceg_nev", "CL-AquaPipe"),
        "kiszallas_alap_ft": cfg.get("kiszallas_alap_ft", 12000),
        "kiszallas_km_ft": cfg.get("kiszallas_km_ft", 350),
        "logo_b64": cfg.get("ceg_logo_b64", ""),
        "tetelek": [
            {
                "id": t[0],
                "tipus": t[1],
                "nev": t[2],
                "leiras": t[3],
                "bom_kod": t[4],
                "munkadij_ft": t[5],
                "anyag_opciok": json.loads(t[6] or "[]"),
            }
            for t in tetelek
        ],
        "bom_csomagok": [
            {
                "kod": b[0],
                "nev": b[1],
                "kategoria": b[2],
                "leiras": b[3],
                "anyag_ft": b[4],
                "munkadij_ft": b[5],
            }
            for b in bomok
        ],
        "frissitve": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    with open("ugyfel_app_live_manifest.json", "w", encoding="utf-8") as f:
        json.dump(csomag_payload, f, ensure_ascii=False, indent=2)

    if sb is not None:
        try:
            sb.table("ugyfel_app_konfig").upsert({
                "ceg_kod": ceg_kod,
                "konfig_json": json.dumps(csomag_payload, ensure_ascii=False),
                "frissitve": csomag_payload["frissitve"],
            }).execute()
        except Exception:
            pass
    return csomag_payload
def render_ugyfel_app_studio(sb):
    studio_db_init()
    cfg = rmf.konfig_betolt()
    ceg_kod = cfg.get("ceg_kod", "CLAQUAPIPE-01")

    st.markdown(
        "<div style='background:linear-gradient(135deg,#0B2545,#13315C);color:#fff;padding:14px 18px;border-radius:12px;border-bottom:4px solid #D4AF37;margin-bottom:14px;'>"
        "<h3 style='color:#D4AF37;margin:0;'>📱 Központi Ügyfél App Stúdió & Zárt Kommunikációs Központ</h3>"
        f"<div style='font-size:13px;color:#E2E8F0;margin-top:4px;'>Aktív Vállalati Csatorna: <b>{ceg_kod}</b> • Minden mentés azonnal frissíti a távoli ügyfél mobilokat!</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    st1, st2, st3, st4 = st.tabs([
        "🛠️ Varázsló Tételek & Árak",
        "🎨 Arculat, Logó & Kiszállás",
        "👁️ Élő Ügyfél App Előnézet",
        "💬 Zárt Kétirányú Chat & SOS Központ",
    ])

    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    bom_lista = conn.execute("SELECT csomag_kod, csomag_nev, csomag_ar_ft, munkadij_ft FROM segedanyag_csomagok WHERE ceg_kod=?", (ceg_kod,)).fetchall()
    bom_opciok = ["NINCS (Csak munkadíj)"] + [f"{b[0]} — {b[1]} ({b[2]} Ft)" for b in bom_lista]

    with st1:
        st.subheader("➕ Új SOS vagy Normál Varázsló Tétel Hozzáadása")
        with st.form("uj_ugyfel_tetel_form"):
            c1, c2 = st.columns([1, 1.5])
            v_tipus = c1.selectbox("Varázsló típusa:", ["SOS_KARELHARITAS", "NORMAL_MEGRENDELES"])
            t_nev = c2.text_input("Választható hiba / munkatípus neve:", placeholder="pl. Lefolyó duguláselhárítás (gépi spirállal)")
            t_leir = st.text_area("Részletes leírás az ügyfélnek:", placeholder="pl. Konyhai, fürdőszobai vagy fővezetéki dugulás azonnali elhárítása.")
            c3, c4 = st.columns(2)
            val_bom = c3.selectbox("Automatikusan csatolt Segédanyag Csomag (BOM):", bom_opciok)
            t_dij = c4.number_input("Valós idejű munkadíj egységár (Ft):", min_value=0, value=25000, step=1000)
            t_anyagok = st.text_input(
                "Lenyíló választható kiegészítő anyagok (vesszővel elválasztva):",
                placeholder="pl. Szifon csere, Flexibilis bekötőcső, Sarokszelep 1/2",
            )
            if st.form_submit_button("💾 Tétel mentése & Azonnali kiküldés az Ügyfél Appokra", type="primary", use_container_width=True):
                if t_nev.strip():
                    bom_kod = val_bom.split(" — ")[0] if val_bom != "NINCS (Csak munkadíj)" else ""
                    anyag_list = [x.strip() for x in t_anyagok.split(",") if x.strip()]
                    conn.execute(
                        """INSERT INTO ugyfel_app_tetelek
                           (ceg_kod, varazslo_tipus, tetel_nev, leiras, bom_csomag_kod, munkadij_ft, anyag_opciok_json, aktiv, frissitve)
                           VALUES (?,?,?,?,?,?,?,1,?)""",
                        (
                            ceg_kod,
                            v_tipus,
                            t_nev.strip(),
                            t_leir.strip(),
                            bom_kod,
                            int(t_dij),
                            json.dumps(anyag_list, ensure_ascii=False),
                            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        ),
                    )
                    conn.commit()
                    tavoli_ugyfel_app_szinkron(sb, ceg_kod)
                    st.success("Tétel elmentve és valós időben szinkronizálva az összes Ügyfél Appra!")
                    st.rerun()

        st.markdown("#### 📋 Jelenleg aktív tételek az Ügyfél Appban (Szerkesztés / Törlés)")
        akt_tetelek = conn.execute(
            "SELECT id, varazslo_tipus, tetel_nev, leiras, bom_csomag_kod, munkadij_ft, anyag_opciok_json FROM ugyfel_app_tetelek WHERE ceg_kod=? ORDER BY varazslo_tipus, id DESC",
            (ceg_kod,),
        ).fetchall()

        for row in akt_tetelek:
            badge = "🚨 SOS" if row[1] == "SOS_KARELHARITAS" else "🛠️ NORMÁL"
            with st.expander(f"{badge} | {row[2]} — {row[5]:,} Ft (BOM: {row[4] or 'Nincs'})".replace(",", " ")):
                ec1, ec2 = st.columns(2)
                uj_dij = ec1.number_input("Munkadíj módosítása (Ft):", min_value=0, value=int(row[5]), step=500, key=f"edij_{row[0]}")
                uj_bom_idx = 0
                for bi, bo in enumerate(bom_opciok):
                    if row[4] and bo.startswith(row[4]):
                        uj_bom_idx = bi
                uj_bom = ec2.selectbox("BOM csomag módosítása:", bom_opciok, index=uj_bom_idx, key=f"ebom_{row[0]}")
                regi_anyagok = ", ".join(json.loads(row[6] or "[]"))
                uj_anyag_str = st.text_input("Lenyíló anyagok szerkesztése:", value=regi_anyagok, key=f"eany_{row[0]}")

                bc1, bc2 = st.columns(2)
                if bc1.button("💾 Módosítás mentése & Szinkron", key=f"esave_{row[0]}", use_container_width=True):
                    nb_kod = uj_bom.split(" — ")[0] if uj_bom != "NINCS (Csak munkadíj)" else ""
                    na_list = [x.strip() for x in uj_anyag_str.split(",") if x.strip()]
                    conn.execute(
                        "UPDATE ugyfel_app_tetelek SET munkadij_ft=?, bom_csomag_kod=?, anyag_opciok_json=?, frissitve=? WHERE id=?",
                        (int(uj_dij), nb_kod, json.dumps(na_list, ensure_ascii=False), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), row[0]),
                    )
                    conn.commit()
                    tavoli_ugyfel_app_szinkron(sb, ceg_kod)
                    st.success("Frissítve és kiküldve!")
                    st.rerun()
                if bc2.button("🗑️ Tétel törlése", key=f"edel_{row[0]}", use_container_width=True):
                    conn.execute("DELETE FROM ugyfel_app_tetelek WHERE id=?", (row[0],))
                    conn.commit()
                    tavoli_ugyfel_app_szinkron(sb, ceg_kod)
                    st.warning("Tétel törölve és szinkronizálva!")
                    st.rerun()

    with st2:
        st.subheader("🎨 Vállalati Logó, Arculat & Kiszállási Díjszabás (Ügyfél App)")
        logo_up = st.file_uploader("🖼️ Saját céglogó feltöltése (PNG / JPG):", type=["png", "jpg", "jpeg"], key="studio_logo_up")
        k_alap = st.number_input("Kiszállási alapdíj (Ft):", min_value=0, value=int(cfg.get("kiszallas_alap_ft", 12000)), step=500, key="st_kalap")
        k_km = st.number_input("Kilométerdíj telephelytől (Ft/km):", min_value=0, value=int(cfg.get("kiszallas_km_ft", 350)), step=50, key="st_kkm")
        if st.button("💾 Arculat & Díjszabás mentése + Távoli szinkron", type="primary", use_container_width=True, key="st_arc_save"):
            uj_cfg = {"kiszallas_alap_ft": int(k_alap), "kiszallas_km_ft": int(k_km)}
            if logo_up is not None:
                uj_cfg["ceg_logo_b64"] = base64.b64encode(logo_up.getvalue()).decode("ascii")
            rmf.konfig_ment(uj_cfg)
            tavoli_ugyfel_app_szinkron(sb, ceg_kod)
            st.success("Arculat és díjszabás elmentve, az ügyfél appok frissítve!")
            st.rerun()

    with st3:
        st.subheader("👁️ Élő Ügyfél App Előnézet (Így látja az ügyfél a telefonján)")
        manifest = tavoli_ugyfel_app_szinkron(None, ceg_kod)
        st.markdown(
            f"<div style='background:#0B2545;color:#fff;padding:16px;border-radius:14px;border:2px solid #D4AF37;'>"
            f"<h4 style='color:#D4AF37;margin:0;'>{manifest['ceg_nev']} — Ügyfél SOS & Megrendelő Portál</h4>"
            f"<p style='margin:4px 0 0 0;font-size:13px;'>Kiszállás: {manifest['kiszallas_alap_ft']:,} Ft alapdíj + {manifest['kiszallas_km_ft']} Ft/km | Utolsó frissítés: {manifest['frissitve']}</p>"
            f"</div>".replace(",", " "),
            unsafe_allow_html=True,
        )
        st.markdown("##### 📊 Valós Idejű Tájékoztató Díjtáblázat")
        for mt in manifest["tetelek"]:
            st.write(f"• **{mt['nev']}** ({'SOS' if mt['tipus']=='SOS_KARELHARITAS' else 'Normál'}) — Munkadíj: **{mt['munkadij_ft']:,} Ft**".replace(",", " "))

    with st4:
        st.subheader("💬 Saját Zárt Kétirányú Csatorna (Ügyfél ⇄ Központ / Szervizautó)")
        uzik = zart_uzenetek_lekerdez(ceg_kod, limit=25)
        for u in uzik:
            st.info(f"**[{u[8]}] {u[2] or u[1]} ({u[3]} — {u[4]}):** {u[5]}")
        c_u1, c_u2 = st.columns([1, 2])
        cel_ugyfel = c_u1.text_input("Ügyfélazonosító:", placeholder="pl. UGY-1001", key="chat_uid")
        valasz_txt = c_u2.text_input("Üzenet küldése az ügyfél appjára:", key="chat_msg")
        if st.button("📤 Üzenet küldése zárt csatornán", type="primary", use_container_width=True, key="chat_send"):
            if cel_ugyfel.strip() and valasz_txt.strip():
                zart_uzenet_kuld(sb, ceg_kod, cel_ugyfel.strip().upper(), "Ügyfél", "KOZPONT", valasz_txt.strip())
                st.success("Üzenet elküldve a zárt csatornán!")
                st.rerun()

    conn.close()


    # === KOZPONTI ARAK, KISZALLASI DIJ, RAKTAR ES BOM CSOMAGOK 1 AZ 1-BEN BEEMELESE ===
    with st.expander("📥 Központi Árak, Kiszállási Díj, Raktári Anyagok & BOM Csomagok 1 az 1-ben Beemelése", expanded=True):
        import kozponti_torzs_es_ar_hid as _hid_st
        k_adat = _hid_st.kozponti_arak_es_bom_lekerdez()
        kc1, kc2, kc3, kc4 = st.columns(4)
        kc1.metric("Központi alap kiszállás", f"{k_adat['alap_kiszallas_ft']:,} Ft")
        kc2.metric("Km díj (határ felett)", f"{k_adat['km_dij_ft']:,} Ft/km")
        kc3.metric("Ingyenes körzet", f"{k_adat['ingyenes_km_hatar']} km")
        kc4.metric("SOS szorzó", f"{k_adat['sos_szorzo']}x")

        b_c1, b_c2 = st.columns(2)
        if b_c1.button("🚚 Központi Kiszállási Díj Átvétele az Ügyfél Appba", use_container_width=True, key="btn_kisz_atvesz"):
            conn_k = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
            conn_k.execute("INSERT OR REPLACE INTO beallitasok (kulcs, ertek) VALUES ('alap_kiszallas_ft', ?)", (str(k_adat["alap_kiszallas_ft"]),))
            conn_k.commit()
            conn_k.close()
            tavoli_ugyfel_app_szinkron(sb, ceg_kod)
            st.success(f"✅ Kiszállási díj ({k_adat['alap_kiszallas_ft']:,} Ft) azonnal szinkronizálva a távoli Ügyfél Appokra!")
            st.rerun()

        if k_adat["bom_csomagok"]:
            bom_val = b_c2.selectbox("Raktári Segédanyag Csomag (BOM):", range(len(k_adat["bom_csomagok"])), format_func=lambda i: f"{k_adat['bom_csomagok'][i]['nev']} ({k_adat['bom_csomagok'][i]['ar_ft']:,} Ft)", key="sel_bom_studio")
            bom_kat_cel = st.radio("Melyik Ügyfél App felületre kerüljön a BOM csomag?", ["SOS_KARELHARITAS", "NORMAL_MEGRENDELO"], horizontal=True, key="rad_bom_kat")
            if st.button("📦 Kiválasztott BOM Csomag Beemelése & Azonnali Közzététele", type="primary", use_container_width=True, key="btn_bom_atvesz"):
                b_obj = k_adat["bom_csomagok"][bom_val]
                studio_tetel_ment(sb, ceg_kod, bom_kat_cel, b_obj["nev"], b_obj["ar_ft"], "csomag", b_obj["leiras"], True)
                tavoli_ugyfel_app_szinkron(sb, ceg_kod)
                st.success(f"✅ '{b_obj['nev']}' csomag beemelve és valós időben frissítve a távoli Ügyfél Appokon!")
                st.rerun()

        if k_adat["raktar"]:
            rk_szuro = st.text_input("🔍 Keresés a valós idejű raktárkészletben (név, méret, gyártó, [CSOMAG]):", key="studio_rk_keres").strip().lower()
            szurt_rk_st = [
                x for x in k_adat["raktar"]
                if not rk_szuro or rk_szuro in f"{x.get('nev','')} {x.get('megnevezes','')} {x.get('gyarto','')} {x.get('meret','')} {x.get('cikkszam','')}".lower()
            ]
            if szurt_rk_st:
                rk_val = st.selectbox(
                    f"Valós idejű raktárkészlet ({len(szurt_rk_st)} találat):",
                    range(len(szurt_rk_st)),
                    format_func=lambda i: f"{szurt_rk_st[i].get('nev') or szurt_rk_st[i].get('megnevezes')} ({szurt_rk_st[i].get('meret','')}) — Készlet: {szurt_rk_st[i].get('keszlet',0)} {szurt_rk_st[i].get('egyseg','db')} | {km.szam_tisztit(szurt_rk_st[i].get('eladasi_ar') or szurt_rk_st[i].get('ar') or 0):,} Ft",
                    key="sel_rk_studio",
                )
                rk_cel_kat = st.radio("Cél felület a távoli Ügyfél Appokon:", ["NORMAL_MEGRENDELO", "SOS_KARELHARITAS"], horizontal=True, key="rad_rk_cel")
                if st.button("🔩 Valós Idejű Raktári Tétel Beemelése & Azonnali Mentése az Ügyfél Appokra", type="primary", use_container_width=True, key="btn_rk_atvesz"):
                    r_obj = szurt_rk_st[rk_val]
                    r_nev = f"{r_obj.get('nev') or r_obj.get('megnevezes')} {r_obj.get('meret','')}".strip()
                    r_ar = int(km.szam_tisztit(r_obj.get("eladasi_ar") or r_obj.get("ar") or 0))
                    r_egys = str(r_obj.get("egyseg") or "db")
                    studio_tetel_ment(sb, ceg_kod, rk_cel_kat, r_nev, r_ar, r_egys, f"Központi raktár ({r_obj.get('gyarto','')})".strip(), True)
                    tavoli_ugyfel_app_szinkron(sb, ceg_kod)
                    st.success(f"✅ '{r_nev}' valós időben elmentve és közzétéve a távoli Ügyfél Appokon!")
                    st.rerun()
