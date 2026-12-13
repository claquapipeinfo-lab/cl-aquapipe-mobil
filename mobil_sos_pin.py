import json, urllib.parse
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
import kozos_motor as km

def _sos_es_pin(sb):
    _adm = km.admin_sema_betolt(sb)
    qp = st.query_params
    if qp.get("sos_panel") == "1": st.session_state["aktiv_oldal"] = "bejovo_sos_panel"
    tok = (_adm.get("pin_hash") or km.ALAP_PIN_HASH)[:16]
    if qp.get("auth_token") == tok: st.session_state["mobil_pin_ok"] = True
    if st.session_state.get("mobil_pin_ok", False):
        components.html(f"<script>try{{localStorage.setItem('cl_aq_tok','{tok}');}}catch(e){{}}</script>", height=0)
    else:
        components.html(f"<script>try{{var t=localStorage.getItem('cl_aq_tok');if(t==='{tok}'){{var u=new URL(window.parent.location.href);if(u.searchParams.get('auth_token')!==t){{u.searchParams.set('auth_token',t);window.parent.location.replace(u.toString());}}}}}}catch(e){{}}</script>", height=0)
        st.subheader("🔐 CL-AquaPipe Mobil Belépés")
        bp = st.text_input("PIN-kód:", type="password", key="mob_login_pin")
        if st.button("🔓 Belépés", type="primary", use_container_width=True, key="mob_login_btn"):
            if km.pin_ellenoriz(bp, _adm):
                st.session_state["mobil_pin_ok"] = True; st.query_params["auth_token"] = tok; st.rerun()
            else: st.error("❌ Hibás PIN-kód!")
        st.stop()
    try:
        raw = sb.storage.from_(km.BUCKET_NEV).download("rendszer/sos_bejovo_ugyfelek.json")
        sos_lista = json.loads(raw.decode("utf-8")) if raw else []
    except Exception:
        sos_lista = []
    uj_sos = [s for s in sos_lista if s.get("statusz", "uj") == "uj"]
    if uj_sos and st.session_state.get("aktiv_oldal") != "bejovo_sos_panel":
        st.error(f"🚨 ÚJ SOS ÜGYFÉL ÉRKEZETT! ({len(uj_sos)} db)")
        if st.button("🚨 Bejövő SOS Ügyfél Panel megnyitása", type="primary", use_container_width=True, key="sos_open_btn"):
            st.session_state["aktiv_oldal"] = "bejovo_sos_panel"; st.rerun()
    if st.session_state.get("aktiv_oldal") == "bejovo_sos_panel":
        st.subheader("🚨 Bejövő SOS Ügyfél Megrendelések")
        if st.button("❌ Vissza a kezdőlapra", use_container_width=True, key="sos_back_btn"):
            st.session_state["aktiv_oldal"] = "fooldal"; st.rerun()
        for idx, it in enumerate(reversed(sos_lista)):
            sid = str(it.get("id", idx)); tel = str(it.get("telefon", "")).strip(); cim = str(it.get("cim", "")).strip()
            with st.container(border=True):
                st.markdown(f"#### 🚨 {it.get('ugyfel_nev','Ügyfél')} - `{it.get('idopont','')}`")
                st.write(f"**Telefon:** {tel} - **Helyszín:** {cim}")
                st.write(f"**Hiba:** {it.get('hiba_leiras','')}")
                c1, c2, c3 = st.columns(3)
                if tel: c1.link_button("📞 Hívás", f"tel:{tel}", use_container_width=True)
                if cim: c2.link_button("🗺️ Térkép", f"google.navigation:q={urllib.parse.quote(cim)}", use_container_width=True)
                if c3.button("✅ Átvéve", key=f"ack_{sid}", use_container_width=True):
                    for s in sos_lista:
                        if str(s.get("id")) == sid: s["statusz"] = "folyamatban"
                    sb.storage.from_(km.BUCKET_NEV).upload("rendszer/sos_bejovo_ugyfelek.json", json.dumps(sos_lista, ensure_ascii=False).encode("utf-8"), {"upsert": "true"}); st.rerun()
                try:
                    uzik = json.loads(sb.storage.from_(km.BUCKET_NEV).download(f"rendszer/sos_uzenetek_{sid}.json").decode("utf-8"))
                except Exception: uzik = []
                for u in uzik[-6:]:
                    st.markdown(f"- **{'Vállalkozó' if u.get('kuldo')=='vallalkozo' else 'Ügyfél'}** ({u.get('ido','')}): {u.get('szoveg','')}")
                uj_u = st.text_input("Üzenet az ügyfélnek:", key=f"msg_in_{sid}")
                if st.button("📤 Küldés", key=f"msg_s_{sid}") and uj_u.strip():
                    uzik.append({"kuldo": "vallalkozo", "ido": datetime.now().strftime("%H:%M"), "szoveg": uj_u.strip()})
                    sb.storage.from_(km.BUCKET_NEV).upload(f"rendszer/sos_uzenetek_{sid}.json", json.dumps(uzik, ensure_ascii=False).encode("utf-8"), {"upsert": "true"}); st.rerun()
        st.stop()
