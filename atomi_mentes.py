import os, json, shutil, datetime

MENTES_MAPPA = r"C:\CL-AquaPipe_MENTESEK"

def atomi_json_mentes(cel_ut: str, adat) -> bool:
    mappa = os.path.dirname(cel_ut)
    if mappa: os.makedirs(mappa, exist_ok=True)
    tmp_ut = f"{cel_ut}.tmp_{os.getpid()}"
    try:
        with open(tmp_ut, "w", encoding="utf-8") as f:
            json.dump(adat, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_ut, cel_ut)
        return True
    except Exception:
        if os.path.exists(tmp_ut):
            try: os.remove(tmp_ut)
            except Exception: pass
        return False

def napi_adatbazis_pillanatkep() -> str:
    os.makedirs(MENTES_MAPPA, exist_ok=True)
    ma = datetime.datetime.now().strftime("%Y%m%d")
    cel_dir = os.path.join(MENTES_MAPPA, f"Napi_Adatbazis_{ma}")
    os.makedirs(cel_dir, exist_ok=True)
    for src in ["cl_aquapipe.db", "ajanlatok_crm.csv", "anyaglista.csv", "sajat_munkadijak.csv", "ugyfelek_helyi.json", "vallalkozoi_profil.json", r"Helyi_Adatbazis\mentett_csomagok_archivum.json", r"Helyi_Adatbazis\pdf_arculat_sablonok.json", r"Helyi_Adatbazis\epuletgepeszet_raktar.db"]:
        if os.path.exists(src):
            try: shutil.copy2(src, os.path.join(cel_dir, os.path.basename(src)))
            except Exception: pass
    return cel_dir
