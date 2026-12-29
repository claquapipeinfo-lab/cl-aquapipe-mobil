import os, glob, zipfile, datetime, subprocess
import streamlit as st

MENTES_MAPPA = r"C:\CL-AquaPipe_MENTESEK"
KIHAGYANDO_MAPPÁK = {"python_portable", "Edge_App_Profil", "__pycache__", ".git", "Biztonsagi_Mentesek"}

def keszit_teljes_zip_mentest() -> tuple:
    os.makedirs(MENTES_MAPPA, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_nev = f"CL-AquaPipe_Teljes_Mentes_{ts}.zip"
    zip_ut = os.path.join(MENTES_MAPPA, zip_nev)
    fajl_db = 0
    with zipfile.ZipFile(zip_ut, "w", zipfile.ZIP_DEFLATED) as zf:
        for gyoker, mappak, fajlok in os.walk("."):
            mappak[:] = [m for m in mappak if m not in KIHAGYANDO_MAPPÁK]
            for f in fajlok:
                if f.endswith((".tmp", ".log")): continue
                teljes_ut = os.path.join(gyoker, f)
                rel_ut = os.path.relpath(teljes_ut, ".")
                try:
                    zf.write(teljes_ut, rel_ut)
                    fajl_db += 1
                except Exception:
                    pass
    mentesek = sorted(glob.glob(os.path.join(MENTES_MAPPA, "CL-AquaPipe_Teljes_Mentes_*.zip")))
    while len(mentesek) > 15:
        try: os.remove(mentesek.pop(0))
        except Exception: break
    meret_mb = round(os.path.getsize(zip_ut) / (1024 * 1024), 2)
    return zip_ut, fajl_db, meret_mb

def render_zip_mentes_panel():
    st.divider()
    st.markdown("### 💾 Egykattintásos Teljes Rendszer- és Adatbázis-Mentés (ZIP)")
    st.caption(f"Minden biztonsági mentés közvetlenül ide kerül: {MENTES_MAPPA}")
    c1, c2 = st.columns([2, 1])
    if c1.button("📦 Teljes Rendszer + Adatbázis Mentése Most (.ZIP)", type="primary", use_container_width=True, key="zm_mentes_btn"):
        ut, db, mb = keszit_teljes_zip_mentest()
        st.success(f"✅ Teljes biztonsági mentés elkészült ({db} fájl, {mb} MB): {ut}")
    if c2.button("📂 Mentések Mappa Megnyitása", use_container_width=True, key="zm_open_btn"):
        os.makedirs(MENTES_MAPPA, exist_ok=True)
        subprocess.Popen(["explorer", MENTES_MAPPA])
    os.makedirs(MENTES_MAPPA, exist_ok=True)
    zip_lista = sorted(glob.glob(os.path.join(MENTES_MAPPA, "CL-AquaPipe_Teljes_Mentes_*.zip")), reverse=True)
    if zip_lista:
        legujabb = zip_lista[0]
        st.info(f"Legutóbbi teljes mentés: {os.path.basename(legujabb)} ({round(os.path.getsize(legujabb)/(1024*1024), 2)} MB) — Összes mentés a mappában: {len(zip_lista)} db")
        with open(legujabb, "rb") as fp:
            st.download_button("⬇️ Legutóbbi Teljes Mentés Letöltése (.ZIP)", data=fp.read(), file_name=os.path.basename(legujabb), mime="application/zip", key="zm_dl_btn")
