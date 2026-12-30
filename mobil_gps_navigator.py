# -*- coding: utf-8 -*-
import json
import math
import urllib.parse as _up
import urllib.request as _ur
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as stc
import kozos_motor as km


def _http_json(url, timeout=8):
    req = _ur.Request(url, headers={"User-Agent": "CL-AquaPipe-GPS/2.0 (info@cl-aquapipe.hu)"})
    with _ur.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


@st.cache_data(ttl=3600, show_spinner=False)
def magyar_cim_kereso(keresoszo):
    q = (keresoszo or "").strip()
    if len(q) < 3:
        return []
    eredmeny = []
    try:
        url = (
            "https://photon.komoot." + "io/api/?q="
            + _up.quote(q)
            + "&limit=8&lat=47.1625&lon=19.5033"
        )
        data = _http_json(url, timeout=6)
        for feat in data.get("features", []):
            props = feat.get("properties", {})
            if props.get("countrycode", "").upper() != "HU":
                continue
            coords = feat.get("geometry", {}).get("coordinates", [])
            if len(coords) < 2:
                continue
            irsz = props.get("postcode", "")
            varos = props.get("city") or props.get("town") or props.get("village") or props.get("municipality") or ""
            utca = props.get("street") or props.get("name") or ""
            hsz = props.get("housenumber", "")
            cim_reszek = [x for x in [f"{irsz} {varos}".strip(), f"{utca} {hsz}".strip()] if x]
            teljes_cim = ", ".join(cim_reszek) if cim_reszek else q
            if teljes_cim and not any(x["cim"] == teljes_cim for x in eredmeny):
                eredmeny.append({"cim": teljes_cim, "lon": float(coords[0]), "lat": float(coords[1])})
    except Exception:
        pass

    if not eredmeny:
        try:
            url2 = (
                "https://nominatim.openstreetmap." + "org/search?format=json&countrycodes=hu&addressdetails=1&limit=6&q="
                + _up.quote(q)
            )
            data2 = _http_json(url2, timeout=6)
            for item in data2:
                disp = item.get("display_name", "").split(", Magyarország")[0]
                eredmeny.append({
                    "cim": disp,
                    "lon": float(item["lon"]),
                    "lat": float(item["lat"]),
                })
        except Exception:
            pass
    return eredmeny


@st.cache_data(ttl=1800, show_spinner=False)
def kozeli_szerelvenyboltok(lat, lon, sugar_m=8000):
    boltok = []
    try:
        query = (
            f'[out:json][timeout:10];('
            f'node["shop"~"hardware|doityourself|plumbing|trade|bathroom_furnishing"](around:{sugar_m},{lat},{lon});'
            f'way["shop"~"hardware|doityourself|plumbing|trade|bathroom_furnishing"](around:{sugar_m},{lat},{lon});'
            f');out center 10;'
        )
        url = "https://overpass-api." + "de/api/interpreter?data=" + _up.quote(query)
        data = _http_json(url, timeout=10)
        for el in data.get("elements", []):
            tags = el.get("tags", {})
            nev = tags.get("name") or tags.get("brand") or "Épületgépészeti / Barkács szaküzlet"
            blat = el.get("lat") or el.get("center", {}).get("lat")
            blon = el.get("lon") or el.get("center", {}).get("lon")
            if blat is None or blon is None:
                continue
            utca = tags.get("addr:street", "")
            hsz = tags.get("addr:housenumber", "")
            varos = tags.get("addr:city", "")
            nyitva = tags.get("opening_hours", "Nincs megadva")
            cim = ", ".join([x for x in [varos, f"{utca} {hsz}".strip()] if x]) or f"{blat:.5f}, {blon:.5f}"
            boltok.append({
                "nev": nev,
                "cim": cim,
                "lat": float(blat),
                "lon": float(blon),
                "nyitva": nyitva,
            })
    except Exception:
        pass
    return boltok


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
def osrm_utvonal_lekerdez(pontok_latlon):
    if len(pontok_latlon) < 2:
        return None
    coord_str = ";".join([f"{lon},{lat}" for lat, lon in pontok_latlon])
    url = (
        "https://router.project-osrm." + "org/route/v1/driving/"
        + coord_str
        + "?overview=full&geometries=geojson&steps=true"
    )
    try:
        res = _http_json(url, timeout=10)
        if res.get("code") == "Ok" and res.get("routes"):
            rt = res["routes"][0]
            coords = [[c[1], c[0]] for c in rt.get("geometry", {}).get("coordinates", [])]
            lepesek = []
            for leg in rt.get("legs", []):
                for stp in leg.get("steps", []):
                    mn = stp.get("maneuver", {})
                    loc = mn.get("location", [0, 0])
                    lepesek.append({
                        "lat": loc[1],
                        "lon": loc[0],
                        "tipus": mn.get("type", ""),
                        "modosito": mn.get("modifier", ""),
                        "utca": stp.get("name") or "Haladj tovább az úton",
                        "tav_m": round(stp.get("distance", 0)),
                        "ido_mp": round(stp.get("duration", 0)),
                    })
            return {
                "km": round(rt.get("distance", 0) / 1000.0, 1),
                "perc": max(1, int(round(rt.get("duration", 0) / 60.0))),
                "coords": coords,
                "lepesek": lepesek,
            }
    except Exception:
        pass
    return None


def _korut_optimalizal(megallok, start_lat=47.648, start_lon=18.366):
    if len(megallok) <= 1:
        return megallok
    sos_lista = [m for m in megallok if m.get("sos")]
    normal_lista = [m for m in megallok if not m.get("sos")]
    rendezett = list(sos_lista)
    cur_lat = rendezett[-1]["lat"] if rendezett else start_lat
    cur_lon = rendezett[-1]["lon"] if rendezett else start_lon
    maradek = list(normal_lista)
    while maradek:
        legkozelebbi = min(
            maradek,
            key=lambda x: _haversine_km(cur_lat, cur_lon, x["lat"], x["lon"])
        )
        rendezett.append(legkozelebbi)
        cur_lat, cur_lon = legkozelebbi["lat"], legkozelebbi["lon"]
        maradek.remove(legkozelebbi)
    return rendezett


def _navigacios_terkep_html(utv_adat, megallok, ejszakai=False, magassag=460):
    coords = utv_adat.get("coords", []) if utv_adat else []
    lepesek = utv_adat.get("lepesek", []) if utv_adat else []
    tile_url = (
        "https://{s}.basemaps.cartocdn." + "com/dark_all/{z}/{x}/{y}{r}.png"
        if ejszakai
        else "https://{s}.tile.openstreetmap." + "org/{z}/{x}/{y}.png"
    )
    js_lines = [
        '<link rel="stylesheet" href="https://unpkg.' + 'com/leaflet@1.9.4/dist/leaflet.css"/>',
        '<script src="https://unpkg.' + 'com/leaflet@1.9.4/dist/leaflet.js"></script>',
        '<style>',
        'body{margin:0;padding:0;font-family:system-ui,-apple-system,sans-serif;}',
        '#hud{background:#0B2545;color:#fff;padding:10px 12px;border-radius:12px 12px 0 0;border-bottom:3px solid #D4AF37;display:flex;justify-content:space-between;align-items:center;gap:8px;}',
        '#hud-main{font-size:15px;font-weight:800;line-height:1.25;}',
        '#hud-sub{font-size:12px;color:#FDE68A;margin-top:2px;}',
        '#hud-stat{text-align:right;min-width:92px;background:rgba(255,255,255,0.12);padding:6px 8px;border-radius:8px;}',
        '#spd{font-size:18px;font-weight:900;color:#4ADE80;}',
        '#navmap{width:100%;height:' + str(magassag) + 'px;border-radius:0 0 12px 12px;}',
        '.gps-dot{width:18px;height:18px;background:#2563EB;border:3px solid #fff;border-radius:50%;box-shadow:0 0 12px #2563EB;}',
        '.stop-pin{background:#D4AF37;color:#0B2545;font-weight:900;border:2px solid #0B2545;border-radius:50%;width:26px;height:26px;line-height:22px;text-align:center;font-size:13px;}',
        '.sos-pin{background:#DC2626;color:#fff;font-weight:900;border:2px solid #fff;border-radius:50%;width:28px;height:28px;line-height:24px;text-align:center;font-size:12px;}',
        '</style>',
        '<div id="hud">',
        '  <div><div id="hud-main">🧭 GPS indítása...</div><div id="hud-sub">Engedélyezd a helymeghatározást a telefonon</div></div>',
        '  <div id="hud-stat"><div id="spd">0 km/h</div><div id="eta" style="font-size:11px;">ETA: --:--</div></div>',
        '</div>',
        '<div id="navmap"></div>',
        '<script>',
        'var coords=' + json.dumps(coords) + ';',
        'var steps=' + json.dumps(lepesek) + ';',
        'var stops=' + json.dumps(megallok) + ';',
        'var totalKm=' + str(utv_adat.get("km", 0) if utv_adat else 0) + ';',
        'var totalMin=' + str(utv_adat.get("perc", 0) if utv_adat else 0) + ';',
        'var map=L.map("navmap",{zoomControl:true});',
        'L.tileLayer(' + json.dumps(tile_url) + ',{maxZoom:19,attribution:"© OSM"}).addTo(map);',
        'if(coords.length>1){',
        '  var routeLine=L.polyline(coords,{color:"#2563EB",weight:6,opacity:0.9}).addTo(map);',
        '  map.fitBounds(routeLine.getBounds(),{padding:[30,30]});',
        '}else if(stops.length>0){',
        '  map.setView([stops[0].lat,stops[0].lon],14);',
        '}else{',
        '  map.setView([47.648,18.366],12);',
        '}',
        'stops.forEach(function(s,idx){',
        '  var cls=s.sos?"sos-pin":"stop-pin";',
        '  var lbl=s.sos?"SOS":String(idx+1);',
        '  var ic=L.divIcon({className:"",html:"<div class=\'"+cls+"\'>"+lbl+"</div>",iconSize:[28,28],iconAnchor:[14,14]});',
        '  L.marker([s.lat,s.lon],{icon:ic}).addTo(map).bindPopup("<b>"+(idx+1)+". "+s.nev+"</b><br>"+s.cim);',
        '});',
        'var gpsMarker=null;',
        'var autoCenter=true;',
        'map.on("dragstart",function(){autoCenter=false;});',
        'function rad(v){return Math.imul(1,1)*(v*Math.PI)/180;}',
        'function hav(a,b,c,d){var R=6371000,p1=rad(a),p2=rad(c),dp=rad(c-a),dl=rad(d-b),x=Math.pow(Math.sin(dp/2),2)+Math.cos(p1)*Math.cos(p2)*Math.pow(Math.sin(dl/2),2);return 2*R*Math.atan2(Math.sqrt(x),Math.sqrt(1-x));}',
        'function dirHu(m){var mapM={"left":"⬅️ Fordulj balra","right":"➡️ Fordulj jobbra","sharp left":"↙️ Élesen balra","sharp right":"↘️ Élesen jobbra","slight left":"↖️ Enyhén balra","slight right":"↗️ Enyhén jobbra","uturn":"🔄 Fordulj vissza","straight":"⬆️ Haladj egyenesen"};return mapM[m]||"⬆️ Kövesd az utat";}',
        'if("geolocation" in navigator){',
        '  navigator.geolocation.watchPosition(function(pos){',
        '    var lat=pos.coords.latitude, lon=pos.coords.longitude;',
        '    var spd=pos.coords.speed?Math.round(pos.coords.speed*3.6):0;',
        '    document.getElementById("spd").innerText=spd+" km/h";',
        '    if(!gpsMarker){',
        '      var gic=L.divIcon({className:"",html:"<div class=\'gps-dot\'></div>",iconSize:[18,18],iconAnchor:[9,9]});',
        '      gpsMarker=L.marker([lat,lon],{icon:gic}).addTo(map);',
        '    }else{gpsMarker.setLatLng([lat,lon]);}',
        '    if(autoCenter){map.setView([lat,lon],16);}',
        '    if(steps.length>0){',
        '      var best=steps[0], bestD=1e9;',
        '      for(var i=0;i<steps.length;i++){var d=hav(lat,lon,steps[i].lat,steps[i].lon);if(d<bestD){bestD=d;best=steps[i];}}',
        '      document.getElementById("hud-main").innerText=dirHu(best.modosito)+" ("+Math.round(bestD)+" m)";',
        '      document.getElementById("hud-sub").innerText=best.utca+" • Hátralévő: "+totalKm+" km";',
        '    }else{',
        '      document.getElementById("hud-main").innerText="📡 Élő GPS aktív ("+lat.toFixed(4)+", "+lon.toFixed(4)+")";',
        '      document.getElementById("hud-sub").innerText="Válassz célállomást vagy napi körutat";',
        '    }',
        '    var now=new Date(Date.now()+totalMin*60000);',
        '    document.getElementById("eta").innerText="ETA: "+String(now.getHours()).padStart(2,"0")+":"+String(now.getMinutes()).padStart(2,"0");',
        '  },function(err){',
        '    document.getElementById("hud-main").innerText="⚠️ GPS jel várakozás ("+err.message+")";',
        '  },{enableHighAccuracy:true,maximumAge:2000,timeout:10000});',
        '}',
        '</script>',
    ]
    stc.html("\n".join(js_lines), height=magassag + 78)
def render_mobil_gps_navigator(sb, prof):
    st.subheader("🧭 CL-AquaPipe Élő GPS Navigátor & Napi Munkavezető")

    if "gps_megallok" not in st.session_state:
        st.session_state["gps_megallok"] = []
    if "gps_utvonal" not in st.session_state:
        st.session_state["gps_utvonal"] = None

    telephely = prof.get("szekhely") or "2836 Baj, Kossuth Lajos utca 1."
    if "gps_start_coord" not in st.session_state:
        talalat = magyar_cim_kereso(telephely)
        st.session_state["gps_start_coord"] = (talalat[0]["lat"], talalat[0]["lon"]) if talalat else (47.648, 18.366)

    c_top1, c_top2, c_top3 = st.columns([1.2, 1, 1])
    with c_top1:
        nap_val = st.date_input("📅 Munkanap:", key="gps_nap_d")
    with c_top2:
        ejszakai = st.toggle("🌙 Éjszakai mód", value=False, key="gps_night")
    with c_top3:
        if st.button("📥 Napi körút betöltése", type="primary", use_container_width=True, key="gps_load_day"):
            naptar = km.naptar_betolt(sb)
            napi = [
                x for x in naptar
                if str(x.get("datum")) == str(nap_val)
                and str(x.get("cim", "")).strip()
                and not x.get("zarolt")
                and x.get("statusz") != "Teljesítve"
            ]
            uj_lista = []
            for idx, m in enumerate(napi):
                tal = magyar_cim_kereso(m.get("cim", ""))
                if tal:
                    uj_lista.append({
                        "id": m.get("id", f"m_{idx}"),
                        "nev": m.get("ugyfel") or m.get("cim_nev") or f"Megálló #{idx+1}",
                        "cim": tal[0]["cim"],
                        "lat": tal[0]["lat"],
                        "lon": tal[0]["lon"],
                        "telefon": m.get("telefon", ""),
                        "megjegyzes": m.get("leiras", ""),
                        "statusz": m.get("statusz", "Tervezett"),
                        "sos": bool(m.get("sos", False)),
                    })
            st.session_state["gps_megallok"] = uj_lista
            if uj_lista:
                pts = [st.session_state["gps_start_coord"]] + [(x["lat"], x["lon"]) for x in uj_lista]
                st.session_state["gps_utvonal"] = osrm_utvonal_lekerdez(pts)
            else:
                st.warning("Ezen a napon nincs nyitott, címmel ellátott munka a naptárban.")

    with st.expander("🔍 Magyarországi címkereső / 🚨 SOS sürgős munka / 🏪 Közeli szaküzlet", expanded=True):
        tab_c1, tab_c2, tab_c3 = st.tabs(["📍 Cím hozzáadása", "🚨 SOS Beszúrás (1. hely)", "🏪 Közeli szaküzlet"])
        with tab_c1:
            q_cim = st.text_input("Irányítószám, település, utca, házszám:", placeholder="pl. 2545 Dunaalmás, Almási út 10.", key="gps_q_cim")
            if q_cim and len(q_cim.strip()) >= 3:
                talalatok = magyar_cim_kereso(q_cim)
                if talalatok:
                    val_t = st.selectbox("Találatok (Magyarország):", [t["cim"] for t in talalatok], key="gps_sel_cim")
                    t_obj = next(t for t in talalatok if t["cim"] == val_t)
                    if st.button("➕ Hozzáadás az útvonalhoz", use_container_width=True, key="gps_add_btn"):
                        st.session_state["gps_megallok"].append({
                            "id": f"egyedi_{int(datetime.now().timestamp())}",
                            "nev": "Kézi célállomás",
                            "cim": t_obj["cim"],
                            "lat": t_obj["lat"],
                            "lon": t_obj["lon"],
                            "telefon": "",
                            "megjegyzes": "",
                            "statusz": "Tervezett",
                            "sos": False,
                        })
                        pts = [st.session_state["gps_start_coord"]] + [(x["lat"], x["lon"]) for x in st.session_state["gps_megallok"]]
                        st.session_state["gps_utvonal"] = osrm_utvonal_lekerdez(pts)
                        st.rerun()

        with tab_c2:
            sos_nev = st.text_input("SOS Ügyfél neve / hiba:", placeholder="pl. Kovács János — Csőtörés", key="gps_sos_nev")
            sos_cim = st.text_input("SOS Cím:", placeholder="pl. 2890 Tata, Fő utca 5.", key="gps_sos_cim")
            if sos_cim and len(sos_cim.strip()) >= 3:
                sos_tal = magyar_cim_kereso(sos_cim)
                if sos_tal:
                    val_sos = st.selectbox("SOS pontos cím:", [t["cim"] for t in sos_tal], key="gps_sos_sel")
                    so = next(t for t in sos_tal if t["cim"] == val_sos)
                    if st.button("🚨 SOS BESZÚRÁSA AZ 1. HELYRE + ÚJRATERVEZÉS", type="primary", use_container_width=True, key="gps_sos_btn"):
                        st.session_state["gps_megallok"].insert(0, {
                            "id": f"sos_{int(datetime.now().timestamp())}",
                            "nev": f"🚨 SOS: {sos_nev or 'Sürgős kiszállás'}",
                            "cim": so["cim"],
                            "lat": so["lat"],
                            "lon": so["lon"],
                            "telefon": "",
                            "megjegyzes": "Sürgős SOS beavatkozás",
                            "statusz": "Úton",
                            "sos": True,
                        })
                        pts = [st.session_state["gps_start_coord"]] + [(x["lat"], x["lon"]) for x in st.session_state["gps_megallok"]]
                        st.session_state["gps_utvonal"] = osrm_utvonal_lekerdez(pts)
                        st.rerun()

        with tab_c3:
            ref_lat, ref_lon = st.session_state["gps_start_coord"]
            if st.session_state["gps_megallok"]:
                ref_lat = st.session_state["gps_megallok"][0]["lat"]
                ref_lon = st.session_state["gps_megallok"][0]["lon"]
            if st.button("🔎 Közeli épületgépészeti / barkács szaküzletek keresése (8 km)", use_container_width=True, key="gps_shop_btn"):
                st.session_state["gps_boltok"] = kozeli_szerelvenyboltok(ref_lat, ref_lon)
            for b_idx, b in enumerate(st.session_state.get("gps_boltok", [])):
                st.info(f"🏪 **{b['nev']}** — {b['cim']} *(Nyitva: {b['nyitva']})*")
                if st.button(f"➕ Köztes megállóként beszúrás: {b['nev']}", key=f"gps_add_shop_{b_idx}"):
                    st.session_state["gps_megallok"].insert(0, {
                        "id": f"bolt_{b_idx}_{int(datetime.now().timestamp())}",
                        "nev": f"🏪 {b['nev']}",
                        "cim": b["cim"],
                        "lat": b["lat"],
                        "lon": b["lon"],
                        "telefon": "",
                        "megjegyzes": f"Nyitva: {b['nyitva']}",
                        "statusz": "Tervezett",
                        "sos": False,
                    })
                    pts = [st.session_state["gps_start_coord"]] + [(x["lat"], x["lon"]) for x in st.session_state["gps_megallok"]]
                    st.session_state["gps_utvonal"] = osrm_utvonal_lekerdez(pts)
                    st.rerun()

    if st.session_state["gps_megallok"]:
        b_opt1, b_opt2 = st.columns(2)
        with b_opt1:
            if st.button("⚡ Körút optimalizálása (Legközelebbi előre)", use_container_width=True, key="gps_opt_btn"):
                s_lat, s_lon = st.session_state["gps_start_coord"]
                st.session_state["gps_megallok"] = _korut_optimalizal(st.session_state["gps_megallok"], s_lat, s_lon)
                pts = [(s_lat, s_lon)] + [(x["lat"], x["lon"]) for x in st.session_state["gps_megallok"]]
                st.session_state["gps_utvonal"] = osrm_utvonal_lekerdez(pts)
                st.rerun()
        with b_opt2:
            if st.button("🗑️ Útvonal törlése", use_container_width=True, key="gps_clear_btn"):
                st.session_state["gps_megallok"] = []
                st.session_state["gps_utvonal"] = None
                st.rerun()

    _navigacios_terkep_html(st.session_state.get("gps_utvonal"), st.session_state.get("gps_megallok", []), ejszakai=ejszakai)


    def _utv_ujraszamol():
        s_lat, s_lon = st.session_state["gps_start_coord"]
        if st.session_state.get("gps_megallok"):
            pts = [(s_lat, s_lon)] + [(x["lat"], x["lon"]) for x in st.session_state["gps_megallok"]]
            st.session_state["gps_utvonal"] = osrm_utvonal_lekerdez(pts)
        else:
            st.session_state["gps_utvonal"] = None

    import helyszini_munkavezeto as _hm
    import utnyilvantartas_modul as _utn

    _hm.render_helyszini_megallo_vezerlo(sb, prof, utvonal_ujraszamol_fn=_utv_ujraszamol)

    if st.session_state.get("lezart_utvonalak_ma"):
        for _lz in list(st.session_state["lezart_utvonalak_ma"]):
            _s_lat, _s_lon = st.session_state["gps_start_coord"]
            _km_becs = round(_haversine_km(_s_lat, _s_lon, _lz.get("lat", _s_lat), _lz.get("lon", _s_lon)) * 1.25, 1)
            _utn.utvonal_naploz(
                indulas=telephely,
                cel_cim=_lz.get("cim", ""),
                ugyfel=_lz.get("nev", ""),
                km=_km_becs,
                oda_vissza=1,
                kiszallas_ft=0,
                munkaido_perc=_lz.get("munkaido_perc", 0),
                megjegyzes=_lz.get("anyag_txt", "") or _lz.get("megjegyzes", ""),
            )
        st.session_state["lezart_utvonalak_ma"] = []

    _utn.render_utnyilvantartas_panel(prof)
