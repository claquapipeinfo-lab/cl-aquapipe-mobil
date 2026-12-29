import os, glob, json, zipfile, datetime, streamlit as st 
KONFIG = "mentes_celmappa.json" 
def celmappa_betolt(): 
    if os.path.exists(KONFIG): 
        try: 
            p = json.load(open(KONFIG, encoding="utf-8")).get("mappa", "C:\\") 
            if p and os.path.isdir(p): return p 
        except Exception: pass 
    return "C:\\" 
def celmappa_ment(p): 
    if p and os.path.isdir(p): 
        json.dump({"mappa": p}, open(KONFIG, "w", encoding="utf-8"), ensure_ascii=False) 
def teljes_zip_mentes(cel_mappa="C:\\"): 
    if not cel_mappa or not os.path.isdir(cel_mappa): cel_mappa = "C:\\" 
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S") 
    zp = os.path.join(cel_mappa, f"CL-AquaPipe_Rendszer_BACKUP_{ts}.zip") 
    zf = zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) 
    for r, d, fs in os.walk("C:\\CL-AquaPipe_Rendszer"): 
        if "edge_app_profil" in r.lower() or "__pycache__" in r.lower(): continue 
        for f in fs: 
            p = os.path.join(r, f) 
            zf.write(p, os.path.relpath(p, "C:\\CL-AquaPipe_Rendszer")) 
    zf.close() 
    return zp 
def render_mentes_panel(): 
    with st.expander("\U0001f4be 1-Kattintásos Teljes Rendszer Biztonsági Mentés (ZIP)", expanded=False): 
        if "mentes_cel_dir" not in st.session_state: st.session_state["mentes_cel_dir"] = celmappa_betolt() 
        mc1, mc2 = st.columns([3.5, 1.5]) 
        uj_dir = mc1.text_input("Mentés célmappája:", value=st.session_state["mentes_cel_dir"], key="adm_mentes_dir_in") 
        if uj_dir != st.session_state["mentes_cel_dir"] and os.path.isdir(uj_dir): 
            st.session_state["mentes_cel_dir"] = uj_dir; celmappa_ment(uj_dir) 
        if mc2.button("\U0001f4c1 Tallózás...", use_container_width=True, key="adm_mentes_talloz"): 
            import tkinter as tk; from tkinter import filedialog 
            rt = tk.Tk(); rt.withdraw(); rt.wm_attributes("-topmost", 1) 
            val_m = filedialog.askdirectory(title="Válaszd ki a biztonsági mentés célmappáját", initialdir=st.session_state["mentes_cel_dir"]) 
            rt.destroy() 
            if val_m: 
                st.session_state["mentes_cel_dir"] = os.path.normpath(val_m); st.session_state["adm_mentes_dir_in"] = st.session_state["mentes_cel_dir"]; celmappa_ment(st.session_state["mentes_cel_dir"]); st.rerun() 
        cel_akt = st.session_state["mentes_cel_dir"] 
        if st.button("\U0001f4be TELJES BIZTONSÁGI MENTÉS KÉSZÍTÉSE MOST", type="primary", use_container_width=True, key="adm_zip_mentes_btn"): 
            with st.spinner("Biztonsági mentés csomagolása folyamatban..."): 
                zp = teljes_zip_mentes(cel_akt) 
                st.session_state["utolso_zip_mentes"] = zp 
                st.success(f"\u2705 Sikeres mentés: **{zp}**") 
        uzp = st.session_state.get("utolso_zip_mentes", "") 
        if uzp and os.path.exists(uzp): 
            with open(uzp, "rb") as fz: 
                st.download_button("\U0001f4e5 Kész mentés letöltése", data=fz.read(), file_name=os.path.basename(uzp), mime="application/zip", use_container_width=True, key="adm_zip_dl_btn") 
        mentesek = sorted(glob.glob(os.path.join(cel_akt, "CL-AquaPipe_Rendszer_BACKUP_*.zip")), reverse=True) 
        if mentesek: 
            st.markdown(f"**\U0001f5c2\ufe0f Mentések ebben a mappában ({cel_akt}):**") 
            for mp in mentesek[:5]: 
                mb = round(os.path.getsize(mp) / (1024 * 1024), 1) 
                st.caption(f" {os.path.basename(mp)} ({mb} MB)") 
