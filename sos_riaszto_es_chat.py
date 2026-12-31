# -*- coding: utf-8 -*-
import sqlite3
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components

def render_mobil_sos_fogado_es_chat(sb, ceg_kod="CLAQUAPIPE-01"):
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    conn.execute("""CREATE TABLE IF NOT EXISTS zart_csatorna_uzenetek (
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
    conn.commit()

    uj_sos = conn.execute(
        "SELECT id, ugyfel_azonosito, ugyfel_nev, uzenet_tipus, szoveg, idopont FROM zart_csatorna_uzenetek WHERE ceg_kod=? AND kuldo_szerep='UGYFEL' AND olvasva=0 ORDER BY id DESC",
        (ceg_kod,),
    ).fetchall()

    if uj_sos:
        components.html("""
        <script>
        try {
          const ctx = new (window.AudioContext || window.webkitAudioContext)();
          const osc = ctx.createOscillator();
          osc.type = 'sawtooth';
          osc.frequency.setValueAtTime(880, ctx.currentTime);
          osc.frequency.exponentialRampToValueAtTime(440, ctx.currentTime + 0.6);
          osc.connect(ctx.destination);
          osc.start();
          osc.stop(ctx.currentTime + 0.7);
        } catch(e) {}
        </script>
        """, height=0)

        for s in uj_sos:
            st.error(f"🚨 **ÚJ ÜGYFÉL {s[3]} RIASZTÁS ({s[5]}) — {s[2]} ({s[1]}):**\n\n{s[4]}")
            c1, c2 = st.columns(2)
            if c1.button("✅ Riasztás nyugtázása", key=f"sos_ack_{s[0]}", use_container_width=True):
                conn.execute("UPDATE zart_csatorna_uzenetek SET olvasva=1 WHERE id=?", (s[0],))
                conn.commit()
                st.rerun()
            valasz = c2.text_input("Gyors válasz az ügyfélnek:", key=f"sos_rep_in_{s[0]}")
            if st.button("📤 Válasz küldése", key=f"sos_rep_btn_{s[0]}", use_container_width=True):
                if valasz.strip():
                    conn.execute(
                        "INSERT INTO zart_csatorna_uzenetek (ceg_kod, ugyfel_azonosito, ugyfel_nev, kuldo_szerep, uzenet_tipus, szoveg, media_utvonal, olvasva, idopont) VALUES (?,?,?,?,?,?,?,0,?)",
                        (ceg_kod, s[1], s[2], "SZERVIZAUTO", "CHAT", valasz.strip(), "", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                    )
                    conn.commit()
                    st.success("Válasz elküldve!")
                    st.rerun()
    conn.close()
