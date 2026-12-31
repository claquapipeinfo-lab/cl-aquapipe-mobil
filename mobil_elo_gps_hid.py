# -*- coding: utf-8 -*-
import streamlit as st
import streamlit.components.v1 as components

def telefon_gps_engedely_es_kovetes():
    if "mobil_gps_lat" not in st.session_state:
        st.session_state["mobil_gps_lat"] = 47.6480
        st.session_state["mobil_gps_lon"] = 18.3660
    components.html("""
    <script>
    (function() {
        if (!navigator.geolocation) return;
        navigator.geolocation.getCurrentPosition(
            function(pos) {
                try {
                    window.localStorage.setItem('cl_aquapipe_gps', JSON.stringify({
                        lat: pos.coords.latitude.toFixed(6),
                        lon: pos.coords.longitude.toFixed(6),
                        ts: Date.now()
                    }));
                } catch(e) {}
            },
            function(err) {},
            { enableHighAccuracy: true, timeout: 10000, maximumAge: 5000 }
        );
    })();
    </script>
    """, height=0)

def render_teljes_terepi_gps_kozpont(sb, prof):
    telefon_gps_engedely_es_kovetes()
    st.markdown(
        "<div style='background:#0E294B;border:2px solid #D4AF37;border-radius:12px;padding:12px 16px;margin-bottom:10px;'>"
        "<b style='color:#D4AF37;font-size:16px;'>🧭 Élő Terepi GPS Navigátor & Valós Idejű Helymeghatározás</b><br>"
        "<span style='color:#FFFFFF;font-size:13px;'>A készülék valós idejű GPS-jelével működő navigáció, közeli szerelvénybolt-kereső és körút-optimalizáló. "
        "Az oldal alján a klasszikus Kiszállási Km- és Útidő-kalkulátor is változatlanul elérhető.</span></div>",
        unsafe_allow_html=True,
    )
    import mobil_gps_navigator as mgn
    mgn.render_mobil_gps_navigator(sb, prof)
    st.markdown("---")
