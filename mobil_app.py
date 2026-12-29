# -*- coding: utf-8 -*-
import os
import streamlit as st
import kozos_motor as km

st.session_state["intro_lejatszva"] = True

if "mob_felho_szinkron_kesz" not in st.session_state:
    try:
        _sb_m = km.get_sb()
        if _sb_m is not None:
            for _fn in [
                "vallalkozoi_profil.json", "admin_elrendezes.json", "dokumentum_csomagok.json",
                "ugyfelek_helyi.json", "naptar_adatok.json", "raktar_keszlet.json",
                "google_oauth.json", "cl_aquapipe.db",
            ]:
                try:
                    _b = _sb_m.storage.from_(km.BUCKET_NEV).download(f"rendszer/{_fn}")
                    if _b and len(_b) > 2:
                        with open(_fn, "wb") as _f:
                            _f.write(_b)
                except Exception:
                    pass
            try:
                _rdb_b = _sb_m.storage.from_(km.BUCKET_NEV).download("rendszer/epuletgepeszet_raktar.db")
                if _rdb_b and len(_rdb_b) > 100:
                    os.makedirs("Helyi_Adatbazis", exist_ok=True)
                    with open(os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db"), "wb") as _rf:
                        _rf.write(_rdb_b)
            except Exception:
                pass
    except Exception:
        pass
    st.session_state["mob_felho_szinkron_kesz"] = True

with open("app.py", "r", encoding="utf-8") as _app_f:
    exec(compile(_app_f.read(), "app.py", "exec"), globals())
