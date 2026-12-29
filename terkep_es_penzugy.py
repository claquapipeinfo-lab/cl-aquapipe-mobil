import os, re, json, math, urllib.request, urllib.parse
import kiszallas_kozponti as kk, kozos_motor as km
from arazas_motor import kiszallasi_dij_szamol
CACHE_F = os.path.join("Helyi_Adatbazis", "utvonal_cache.json")
HELYI_KOORD={"dunaalmas":(18.3167,47.7289),"tata":(18.3183,47.6528),"tatabanya":(18.3949,47.5862),"komarom":(18.1264,47.7432),"oroszlany":(18.3122,47.4864),"baj":(18.3658,47.6486),"neszmely":(18.3569,47.7344),"almasfuzito":(18.2583,47.7281),"szomod":(18.3425,47.6853),"kocs":(18.2114,47.6083),"sutto":(18.4453,47.7561),"labatlan":(18.5019,47.7564),"naszaly":(18.2586,47.6947),"mocsa":(18.1833,47.6750),"vertesszolos":(18.3742,47.6194),"agostyan":(18.3958,47.6611),"esztergom":(18.7403,47.7928),"dorog":(18.7364,47.7219),"budapest":(19.0402,47.4979),"gyor":(17.6351,47.6875),"szekesfehervar":(18.4103,47.1860),"bicske":(18.6367,47.4908),"kisber":(18.0294,47.5008),"babolna":(17.9694,47.6406),"acs":(18.0125,47.7114),"nyergesujfalu":(18.5536,47.7611),"tat":(18.6475,47.7422)}
def _ek(s):
    t = str(s or '').lower()
    for a, b in [('á','a'),('é','e'),('í','i'),('ó','o'),('ö','o'),('ő','o'),('ú','u'),('ü','u'),('ű','u')]: t = t.replace(a, b)
    return t

def _legvonal_km(p1, p2):
    l1, t1, l2, t2 = map(math.radians, [p1[0], p1[1], p2[0], p2[1]])
    a = math.sin((t2-t1)/2)**2 + math.cos(t1)*math.cos(t2)*math.sin((l2-l1)/2)**2
    return 6371.0 * 2 * math.asin(math.sqrt(a))

def _c_get():
    try:
        if os.path.exists(CACHE_F): return json.loads(open(CACHE_F, encoding='utf-8').read())
    except Exception: pass
    return {}

def _c_put(d):
    try:
        os.makedirs('Helyi_Adatbazis', exist_ok=True)
        open(CACHE_F, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False))
    except Exception: pass
def google_maps_utvonal_url(cel_cim, indulo_cim=''):
    cel = urllib.parse.quote_plus(re.sub(r'[\s,\-/]+$', '', re.sub(r'(,\s*-)+', '', str(cel_cim or ''))).strip())
    orig = urllib.parse.quote_plus(str(indulo_cim or '').strip() or kk.vallalkozoi_kiindulo_cim())
    return 'https://www.' + 'https://google.com&origin=' + orig + '&destination=' + cel + '&travelmode=driving'

def _koord(cim):
    s = re.sub(r'[\s,\-/]+$', '', re.sub(r'(,\s*-)+', '', str(cim or ''))).strip()
    if not s: return None
    ca = _c_get(); kk_key = 'k:' + s.lower()
    if kk_key in ca: return tuple(ca[kk_key])
    se = _ek(s); horgony = None
    for k, xy in HELYI_KOORD.items():
        if k in se: horgony = xy; break
    s_norm = re.sub(r'(\d+)/[a-zA-Z0-9]+', r'\1', s)
    s_norm = re.sub(r'\bu\.', 'utca', s_norm, flags=re.I)
    v = re.sub(r'\d+', '', re.sub(r'^\d{4}[\.,\s]+', '', s_norm).split(',')[0]).strip()
    for p in list(dict.fromkeys([re.sub(r'^\d{4}[\.,\s]+', '', s_norm).strip(), s_norm, v])):
        if not p: continue
        for u in ['https://nominatim.' + 'openstreetmap.org/search?format=json&countrycodes=hu&limit=1&q=' + urllib.parse.quote_plus(p + ', Hungary'), 'https://photon.' + 'komoot.io/api/?limit=1&q=' + urllib.parse.quote_plus(p + ', Hungary')]:
            try:
                d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'CL-AquaPipe/2.0'}), timeout=2.5).read().decode('utf-8'))
                res = None
                if isinstance(d, list) and d: res = (float(d[0]['lon']), float(d[0]['lat']))
                elif isinstance(d, dict) and d.get('features'): c = d['features'][0]['geometry']['coordinates']; res = (float(c[0]), float(c[1]))
                if res:
                    if horgony and _legvonal_km(horgony, res) > 22.0: continue
                    ca[kk_key] = list(res); _c_put(ca); return res
            except Exception: pass
    if horgony: ca[kk_key] = list(horgony); _c_put(ca); return horgony
    return None
def szekhely_kiszallas_kalkulacio(cel_cim, sos_mod=False, manualis_km=None):
    ac = kk.aktiv_erkezesi_cim()
    if ac and (not str(cel_cim or '').strip() or len(str(cel_cim).strip()) < 4): cel_cim = ac
    elif ac and str(cel_cim or '').strip() != ac: cel_cim = ac
    if manualis_km and float(manualis_km) > 0: return {'sikeres': True, 'egyszeri_km': round(float(manualis_km), 1), 'szekhely': 'Kezi', **kiszallasi_dij_szamol(float(manualis_km), sos_mod)}
    sz = (km.profil_betolt(None).get('szekhely') or kk.vallalkozoi_kiindulo_cim()).strip()
    p1, p2 = _koord(sz), _koord(cel_cim)
    if not p1 or not p2: return {'sikeres': False, 'osszeg_netto': 0, 'hiba': f'Cim nem talalhato: {cel_cim}', 'szekhely': sz}
    tav = None
    try:
        u = 'https://router.' + f'project-osrm.org/route/v1/driving/{p1[0]},{p1[1]};{p2[0]},{p2[1]}?overview=false'
        res = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'CL-AquaPipe/2.0'}), timeout=2.5).read().decode('utf-8'))
        if res.get('code') == 'Ok' and res.get('routes'): tav = round(res['routes'][0]['distance'] / 1000.0, 1)
    except Exception: pass
    if not tav or tav <= 0: tav = round(max(1.0, _legvonal_km(p1, p2) * 1.28), 1)
    return {'sikeres': True, 'egyszeri_km': tav, 'szekhely': sz, **kiszallasi_dij_szamol(tav, sos_mod)}

def tetelsorok_osszesit(tetelek, afa_kulcs='AAM'):
    an = sum(float(t.get('mennyiseg',1))*float(t.get('egysegar',0)) for t in tetelek if str(t.get('tipus','anyag')).lower()=='anyag')
    ki = sum(float(t.get('mennyiseg',1))*float(t.get('egysegar',0)) for t in tetelek if str(t.get('tipus','anyag')).lower()=='kiszallas')
    mu = sum(float(t.get('mennyiseg',1))*float(t.get('egysegar',0)) for t in tetelek if str(t.get('tipus','anyag')).lower() not in ('anyag','kiszallas'))
    ne = round(an + mu + ki)
    asz = 0 if str(afa_kulcs).upper()=='AAM' else int(str(afa_kulcs).replace('%','').strip() or 0)
    af = round(ne * (asz / 100.0))
    return {'anyag_netto': round(an), 'munkadij_netto': round(mu), 'kiszallas_netto': round(ki), 'netto_osszesen': ne, 'afa_kulcs': 'AAM' if asz==0 and str(afa_kulcs).upper()=='AAM' else f'{asz}%', 'afa_osszeg': af, 'brutto_osszesen': ne+af}
