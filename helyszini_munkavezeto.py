# -*- coding: utf-8 -*-
import json
import os
import sqlite3
from datetime import datetime
import streamlit as st
import kozos_motor as km


def _db_kapcsolat():
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS helyszini_naplo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datum TEXT,
            megallo_id TEXT,
            ugyfel TEXT,
            cim TEXT,
            statusz TEXT,
            kezdes_ido TEXT,
            befejezes_ido TEXT,
            munkaido_perc INTEGER,
            felhasznalt_anyag TEXT,
            megjegyzes TEXT,
            sos INTEGER DEFAULT 0
        )"""
    )
    conn.commit()
    return conn


def statusz_frissit_mindenhol(sb, megallo, uj_statusz, extra_megjegyzes=""):
    """Frissiti a megallo statuszat a naptarban, a helyi naploban es a Supabase felhoben."""
    mid = str(megallo.get("id", ""))
    ma = datetime.now().strftime("%Y-%m-%d")
    most = datetime.now().strftime("%H:%M")

    try:
        naptar = km.naptar_betolt(sb)
        modositva = False
        for elem in naptar:
            if str(elem.get("id", "")) == mid or (
                str(elem.get("datum", "")) == ma
                and megallo.get("cim", "")[:15]
                and megallo.get("cim", "")[:15] in str(elem.get("cim", ""))
            ):
                elem["statusz"] = uj_statusz
                if extra_megjegyzes:
                    regi = str(elem.get("leiras", "")).strip()
                    elem["leiras"] = f"{regi} | [{most}] {extra_megjegyzes}".strip(" |")
                modositva = True
        if modositva and hasattr(km, "naptar_ment"):
            km.naptar_ment(sb, naptar)
    except Exception:
        pass

    try:
        conn = _db_kapcsolat()
        conn.execute(
            """INSERT INTO helyszini_naplo
               (datum, megallo_id, ugyfel, cim, statusz, kezdes_ido, befejezes_ido, munkaido_perc, felhasznalt_anyag, megjegyzes, sos)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                ma,
                mid,
                str(megallo.get("nev", "")),
                str(megallo.get("cim", "")),
                uj_statusz,
                str(megallo.get("kezdes_ido", "")),
                most if uj_statusz == "Teljesítve" else "",
                int(megallo.get("munkaido_perc", 0)),
                str(megallo.get("anyag_txt", "")),
                extra_megjegyzes or str(megallo.get("megjegyzes", "")),
                1 if megallo.get("sos") else 0,
            ),
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def _raktar_keszlet_listaz():
    tetelek = []
    try:
        conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
        rows = conn.execute("SELECT id, megnevezes, mennyiseg, egyseg FROM raktar WHERE mennyiseg > 0 ORDER BY megnevezes").fetchall()
        conn.close()
        for r in rows:
            tetelek.append({"id": r[0], "nev": r[1], "db": float(r[2]), "me": r[3] or "db"})
    except Exception:
        pass
    return tetelek


def _raktarbol_levon(tetel_id, levonando_db):
    try:
        conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
        conn.execute(
            "UPDATE raktar SET mennyiseg = MAX(0, mennyiseg - ?) WHERE id = ?",
            (float(levonando_db), int(tetel_id)),
        )
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def _foto_mentes(megallo, foto_bytes):
    if not foto_bytes:
        return ""
    os.makedirs("helyszini_fotok", exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_nev = "".join([c if c.isalnum() else "_" for c in str(megallo.get("nev", "munka"))])[:25]
    utv = os.path.join("helyszini_fotok", f"{ts}_{safe_nev}.jpg")
    with open(utv, "wb") as f:
        f.write(foto_bytes)
    return utv
def render_helyszini_megallo_vezerlo(sb, prof, utvonal_ujraszamol_fn=None):
    megallok = st.session_state.get("gps_megallok", [])
    if not megallok:
        return

    st.markdown("---")
    st.subheader("🛠️ Aktív Helyszíni Munkavezető & Megálló Kezelés")

    if "aktiv_stopper" not in st.session_state:
        st.session_state["aktiv_stopper"] = {}

    for idx, m in enumerate(list(megallok)):
        mid = str(m.get("id", idx))
        st_badge = m.get("statusz", "Tervezett")
        fejlec = f"{'🚨' if m.get('sos') else f'{idx+1}.'} {m.get('nev', 'Megálló')} — [{st_badge}]"

        with st.expander(fejlec, expanded=(idx == 0)):
            st.markdown(f"**📍 Pontos cím:** {m.get('cim', '')}")
            if m.get("megjegyzes"):
                st.info(f"🔑 **Kapukód / Helyszíni infó:** {m.get('megjegyzes')}")

            c_info1, c_info2 = st.columns(2)
            with c_info1:
                tel = str(m.get("telefon", "")).strip()
                if tel:
                    clean_tel = "".join([c for c in tel if c.isdigit() or c == "+"])
                    st.markdown(
                        f"<a href='tel:{clean_tel}' style='display:block;text-align:center;background:#0B2545;color:#fff;padding:10px;border-radius:8px;text-decoration:none;font-weight:700;'>📞 Hívás: {tel}</a>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.caption("📞 Nincs rögzített telefonszám")

            with c_info2:
                eta_perc = st.session_state.get("gps_utvonal", {}).get("perc", 15) if st.session_state.get("gps_utvonal") else 15
                if st.button(f"🚗 Úton vagyok (~{eta_perc} perc)", key=f"uton_{mid}_{idx}", use_container_width=True):
                    m["statusz"] = "Úton"
                    statusz_frissit_mindenhol(sb, m, "Úton", f"Elindult a helyszínre (ETA ~{eta_perc} perc)")
                    st.success(f"Státusz: Úton (~{eta_perc} perc múlva érkezés)")

            t_m1, t_m2, t_m3 = st.tabs(["⏱️ Munkaidő & Megjegyzés", "📦 Anyag / Raktárlevonás", "📸 Helyszíni fotó"])

            with t_m1:
                fut_start = st.session_state["aktiv_stopper"].get(mid)
                if not fut_start:
                    if st.button("▶️ Munkakezdés rögzítése (Stopper indítása)", key=f"st_start_{mid}_{idx}", use_container_width=True):
                        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        st.session_state["aktiv_stopper"][mid] = now_str
                        m["kezdes_ido"] = now_str[-8:-3]
                        m["statusz"] = "Helyszínen / Folyamatban"
                        statusz_frissit_mindenhol(sb, m, "Helyszínen / Folyamatban", "Helyszíni munka megkezdve")
                        st.rerun()
                else:
                    dt_s = datetime.strptime(fut_start, "%Y-%m-%d %H:%M:%S")
                    eltelt_p = max(1, int((datetime.now() - dt_s).total_seconds() // 60))
                    st.warning(f"⏱️ Munka folyamatban! Kezdés: **{fut_start[-8:-3]}** | Eltelt idő: **~{eltelt_p} perc**")
                    if st.button("⏹️ Munkaidő leállítása", key=f"st_stop_{mid}_{idx}", use_container_width=True):
                        m["munkaido_perc"] = eltelt_p
                        del st.session_state["aktiv_stopper"][mid]
                        st.success(f"Rögzített munkaidő: {eltelt_p} perc")

                uj_megj = st.text_input("🔑 Új kapukód / parkolás / műszaki megjegyzés:", key=f"note_{mid}_{idx}")
                if st.button("💾 Megjegyzés mentése", key=f"save_note_{mid}_{idx}"):
                    if uj_megj.strip():
                        m["megjegyzes"] = f"{m.get('megjegyzes', '')} | {uj_megj.strip()}".strip(" |")
                        statusz_frissit_mindenhol(sb, m, m.get("statusz", "Helyszínen / Folyamatban"), uj_megj.strip())
                        st.success("Helyszíni megjegyzés elmentve!")

            with t_m2:
                raktar_l = _raktar_keszlet_listaz()
                if raktar_l:
                    opciok = [f"{r['nev']} (Készlet: {r['db']:g} {r['me']})" for r in raktar_l]
                    val_r = st.selectbox("Felhasznált anyag kiválasztása:", opciok, key=f"rk_sel_{mid}_{idx}")
                    r_obj = raktar_l[opciok.index(val_r)]
                    felh_db = st.number_input("Felhasznált mennyiség:", min_value=0.1, max_value=max(0.1, r_obj["db"]), value=1.0, step=0.5, key=f"rk_db_{mid}_{idx}")
                    if st.button("➖ Levonás a raktárból & Munkalapra írás", key=f"rk_ded_{mid}_{idx}", use_container_width=True):
                        if _raktarbol_levon(r_obj["id"], felh_db):
                            t_str = f"{felh_db:g} {r_obj['me']} {r_obj['nev']}"
                            m["anyag_txt"] = f"{m.get('anyag_txt', '')}, {t_str}".strip(", ")
                            st.success(f"Levonva a raktárból: {t_str}")
                else:
                    st.caption("A helyi raktárkészlet üres vagy még nincs szinkronizálva.")

            with t_m3:
                cam_file = st.camera_input("📷 Előtte / Utána helyszíni fotó készítése:", key=f"cam_{mid}_{idx}")
                if cam_file is not None:
                    mentett_ut = _foto_mentes(m, cam_file.getvalue())
                    if mentett_ut:
                        st.success(f"Fotó elmentve: {mentett_ut}")

            if st.button(
                "✅ MUNKA ELKÉSZÜLT — LEZÁRÁS & KÖVETKEZŐ MEGÁLLÓ",
                type="primary",
                use_container_width=True,
                key=f"done_btn_{mid}_{idx}",
            ):
                if mid in st.session_state["aktiv_stopper"]:
                    dt_s = datetime.strptime(st.session_state["aktiv_stopper"][mid], "%Y-%m-%d %H:%M:%S")
                    m["munkaido_perc"] = max(1, int((datetime.now() - dt_s).total_seconds() // 60))
                    del st.session_state["aktiv_stopper"][mid]

                m["statusz"] = "Teljesítve"
                statusz_frissit_mindenhol(sb, m, "Teljesítve", f"Lezárva ({m.get('munkaido_perc', 0)} perc)")

                if "lezart_utvonalak_ma" not in st.session_state:
                    st.session_state["lezart_utvonalak_ma"] = []
                st.session_state["lezart_utvonalak_ma"].append(dict(m))

                st.session_state["gps_megallok"].pop(idx)
                if utvonal_ujraszamol_fn:
                    utvonal_ujraszamol_fn()
                st.rerun()
