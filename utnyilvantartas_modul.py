# -*- coding: utf-8 -*-
import csv
import io
import sqlite3
from datetime import datetime
import streamlit as st


def _ut_db_init():
    conn = sqlite3.connect("cl_aquapipe.db", timeout=30.0)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS utnyilvantartas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datum TEXT,
            indulas TEXT,
            cel_cim TEXT,
            ugyfel TEXT,
            km REAL,
            oda_vissza INTEGER,
            kiszallas_ft INTEGER,
            munkaido_perc INTEGER,
            megjegyzes TEXT
        )"""
    )
    conn.commit()
    return conn


def utvonal_naploz(indulas, cel_cim, ugyfel="", km=0.0, oda_vissza=1, kiszallas_ft=0, munkaido_perc=0, megjegyzes=""):
    try:
        conn = _ut_db_init()
        conn.execute(
            """INSERT INTO utnyilvantartas
               (datum, indulas, cel_cim, ugyfel, km, oda_vissza, kiszallas_ft, munkaido_perc, megjegyzes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                str(indulas),
                str(cel_cim),
                str(ugyfel),
                float(km or 0.0),
                1 if oda_vissza else 0,
                int(kiszallas_ft or 0),
                int(munkaido_perc or 0),
                str(megjegyzes),
            ),
        )
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def render_utnyilvantartas_panel(prof):
    st.markdown("---")
    st.subheader("📒 Kiküldetési & Útnyilvántartás Napló (Automatikus)")

    conn = _ut_db_init()
    honap_alap = datetime.now().strftime("%Y-%m")
    honap_szuro = st.text_input("🗓️ Hónap szűrése (ÉÉÉÉ-HH):", value=honap_alap, key="utn_honap")

    rows = conn.execute(
        "SELECT id, datum, indulas, cel_cim, ugyfel, km, oda_vissza, kiszallas_ft, munkaido_perc, megjegyzes FROM utnyilvantartas WHERE datum LIKE ? ORDER BY id DESC",
        (f"{honap_szuro.strip()}%",),
    ).fetchall()
    conn.close()

    if not rows:
        st.caption("Ebben a hónapban még nincs lezárt vagy rögzített kiküldetés.")
        return

    ossz_km = sum(float(r[5] or 0) * (2 if r[6] else 1) for r in rows)
    ossz_ft = sum(int(r[7] or 0) for r in rows)
    ossz_perc = sum(int(r[8] or 0) for r in rows)

    m1, m2, m3 = st.columns(3)
    m1.metric("🛣️ Összes megtett km", f"{ossz_km:.1f} km")
    m2.metric("💰 Kiszállási díj", f"{ossz_ft:,} Ft".replace(",", " "))
    m3.metric("⏱️ Helyszíni munkaidő", f"{ossz_perc} perc")

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["Dátum", "Indulás", "Célállomás", "Ügyfél", "Egyirányú km", "Oda-vissza", "Elszámolt km", "Kiszállási díj (Ft)", "Munkaidő (perc)", "Megjegyzés"])
    for r in rows:
        elsz_km = round(float(r[5] or 0) * (2 if r[6] else 1), 1)
        writer.writerow([r[1], r[2], r[3], r[4], r[5], "Igen" if r[6] else "Nem", elsz_km, r[7], r[8], r[9]])

    st.download_button(
        "📥 Havi Útnyilvántartás letöltése (CSV / Excel könyveléshez)",
        data=buf.getvalue().encode("utf-8-sig"),
        file_name=f"CL_AquaPipe_Utnyilvantartas_{honap_szuro.strip()}.csv",
        mime="text/csv",
        use_container_width=True,
        key="utn_csv_dl",
    )

    for r in rows[:10]:
        elsz_km = round(float(r[5] or 0) * (2 if r[6] else 1), 1)
        st.caption(f"• **{r[1]}** | {r[4] or 'Célállomás'}: {r[2]} ➔ {r[3]} (**{elsz_km} km**, {r[7]} Ft)")
