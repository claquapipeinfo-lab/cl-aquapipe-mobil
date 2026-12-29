# -*- coding: utf-8 -*-
import os
import streamlit as st
import kozos_motor as km

if "mob_raktar_init" not in st.session_state:
    try:
        _sb_m = km.get_sb()
        if _sb_m is not None:
            _rdb_b = _sb_m.storage.from_(km.BUCKET_NEV).download("rendszer/epuletgepeszet_raktar.db")
            if _rdb_b and len(_rdb_b) > 100:
                os.makedirs("Helyi_Adatbazis", exist_ok=True)
                with open(os.path.join("Helyi_Adatbazis", "epuletgepeszet_raktar.db"), "wb") as _rf:
                    _rf.write(_rdb_b)
    except Exception:
        pass
    st.session_state["mob_raktar_init"] = True

import app
