# -*- coding: utf-8 -*-
import streamlit as st


def render_tomeg_kijeloles_es_torles(hely: str, cimke: str, sorok: list, conn, szinkron_fn) -> tuple:
    """
    Modularis tomeges kijeloles ('Mindet kijelol') es azonnali torles ('Kijeloltek torlese')
    a Kozponti Raktarkeszlet es a Szervizautok tablazataihoz.
    """
    mind_key = f"rk_mind_kijelol_{hely}"
    ver_key = f"rk_editor_ver_{hely}"
    if mind_key not in st.session_state:
        st.session_state[mind_key] = False
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    c_info, c_mind, c_del = st.columns([3.2, 1.3, 1.5])
    c_info.caption(f"Megjelenítve: **{len(sorok)} sor** — Kattints bármelyik cellába a módosításhoz, vagy használd a tömeges kijelölést:")

    elozo_mind = bool(st.session_state[mind_key])
    uj_mind = c_mind.checkbox("☑️ Mindet kijelöl", value=elozo_mind, key=f"chk_mind_ui_{hely}")
    if uj_mind != elozo_mind:
        st.session_state[mind_key] = uj_mind
        st.session_state[ver_key] += 1
        st.rerun()

    torol_most = c_del.button(
        "🗑️ Kijelöltek törlése",
        key=f"btn_tomeg_del_{hely}",
        use_container_width=True,
        help="Azonnal törli az összes kijelölt ('Törlés' pipával megjelölt) tételt a táblázatból."
    )

    editor_key = f"excel_editor_{hely}_v{st.session_state[ver_key]}"
    return bool(st.session_state[mind_key]), editor_key, torol_most


def vegrehajt_kijeloltek_torlese(cimke: str, sorok: list, szerk_tabla: list, conn, szinkron_fn, hely: str):
    """Torli a szerkesztett tablazatban 'Torles' pipaval megjelolt osszes rekordot."""
    torolt_db = 0
    for idx_s, s_sor in enumerate(szerk_tabla):
        if idx_s < len(sorok) and s_sor.get("Törlés"):
            rec_id = sorok[idx_s][0]
            conn.execute("DELETE FROM raktar_tetelek WHERE id = ?", (rec_id,))
            torolt_db += 1
    if torolt_db > 0:
        conn.commit()
        conn.close()
        st.session_state[f"rk_mind_kijelol_{hely}"] = False
        st.session_state[f"rk_editor_ver_{hely}"] = st.session_state.get(f"rk_editor_ver_{hely}", 0) + 1
        szinkron_fn()
        st.success(f"🗑️ {torolt_db} db kijelölt tétel törölve ({cimke})!")
        st.rerun()
    else:
        st.warning("Nincs kijelölt tétel! Pipáld ki a törölni kívánt sorokat vagy használd a '☑️ Mindet kijelöl' jelölőnégyzetet.")
