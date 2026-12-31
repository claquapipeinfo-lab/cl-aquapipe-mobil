# -*- coding: utf-8 -*-
import os, sqlite3
from datetime import datetime
import streamlit as st

DB_UT = os.path.join('Helyi_Adatbazis', 'epuletgepeszet_raktar.db')

def _levon_sor(conn, nev, menny, dok_sorszam):
    if not nev or menny == 0:
        return []
    most = datetime.now().strftime('%Y.%m.%d %H:%M')
    _akt_h = st.session_state.get('aktiv_szervizauto_hely', 'szervizauto')
    sorok = conn.execute('SELECT id, hely, cikkszam, megnevezes, keszlet, egyseg FROM raktar_tetelek WHERE LOWER(TRIM(megnevezes)) = ? ORDER BY CASE WHEN hely = ? THEN 0 WHEN LOWER(hely) LIKE ? THEN 1 ELSE 2 END, keszlet DESC', (nev.strip().lower(), _akt_h, '%auto%')).fetchall()
    if not sorok:
        return []
    maradek = float(menny)
    naplo = []
    for rid, hely, cikk, megn, keszl, egys in sorok:
        if maradek == 0:
            break
        k_akt = float(keszl or 0)
        if k_akt == 0:
            continue
        lev = min(k_akt, maradek)
        conn.execute('UPDATE raktar_tetelek SET keszlet = ?, frissitve = ? WHERE id = ?', (round(k_akt - lev, 3), most, rid))
        conn.execute('INSERT INTO raktar_mozgas_naplo (datum, hely, cikkszam, megnevezes, valtozas, egyseg, dokumentum_sorszam) VALUES (?, ?, ?, ?, ?, ?, ?)', (most, hely, cikk or '', megn, -round(lev, 3), egys or 'db', dok_sorszam))
        naplo.append(f'{megn}: -{lev:g} {egys or "db"} ({hely})')
        maradek = round(maradek - lev, 3)
    return naplo

def render_modul_keszlet_levonas(tetelek: list, dok_sorszam: str, key_prefix: str = 'mod_levon'):
    if not tetelek or not os.path.exists(DB_UT):
        return
    anyag_tetelek = [t for t in tetelek if str(t.get('tipus', t.get('Típus', 'Anyag'))).lower() == 'anyag']
    if not anyag_tetelek:
        return
    with st.expander('🚐🏭 Anyagok készletlevonása (Szervizautó elsőbbséggel + Raktár)', expanded=False):
        st.caption('A rendszer először a Szervizautó készletéből vonja le a felhasznált anyagokat, majd ha ott elfogyott, a Központi Raktárból, és rögzíti a raktármozgás-naplóban.')
        if st.button('📉 Pótmunka anyagainak levonása most', key=f'{key_prefix}_btn', use_container_width=True):
            conn = sqlite3.connect(DB_UT)
            osszes_naplo = []
            try:
                for t in anyag_tetelek:
                    nev = str(t.get('nev', t.get('Megnevezés', ''))).strip()
                    menny = float(t.get('menny', t.get('Mennyiség', 0)) or 0)
                    osszes_naplo.extend(_levon_sor(conn, nev, menny, dok_sorszam))
                conn.commit()
            finally:
                conn.close()
            if osszes_naplo:
                st.success('✅ Készletlevonás rögzítve: ' + ' | '.join(osszes_naplo))
            else:
                st.info('ℹ️ A listában szereplő anyagokból jelenleg nincs levonható (0 feletti) raktárkészlet.')
