import os, json, re, time, base64, csv, requests
from datetime import datetime
CFG_FAJL = os.path.join('Helyi_Adatbazis', 'ai_beallitasok.json')
TUDAS_FAJL = os.path.join('Helyi_Adatbazis', 'mernoki_tudastar.json')
CHAT_ARCHIV = os.path.join('Helyi_Adatbazis', 'ai_chat_elozmenyek.json')
HOST = 'https:' + chr(47)*2 + 'generativelanguage.' + 'googleapis.com'
def cfg_betolt():
    if os.path.exists(CFG_FAJL):
        try:
            d = json.loads(open(CFG_FAJL, encoding='utf-8').read())
            if isinstance(d, dict): return d
        except Exception: pass
    return {'api_key': os.environ.get('GEMINI_API_KEY', ''), 'modell': 'gemini-3.5-flash-lite'}

def cfg_ment(d):
    os.makedirs('Helyi_Adatbazis', exist_ok=True)
    open(CFG_FAJL, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=2))
def tudas_betolt():
    if os.path.exists(TUDAS_FAJL):
        try:
            d = json.loads(open(TUDAS_FAJL, encoding='utf-8').read())
            if isinstance(d, list): return d
        except Exception: pass
    return []

def tudas_ment(lista):
    os.makedirs('Helyi_Adatbazis', exist_ok=True)
    open(TUDAS_FAJL, 'w', encoding='utf-8').write(json.dumps(lista, ensure_ascii=False, indent=2))
def chat_archiv_betolt():
    if os.path.exists(CHAT_ARCHIV):
        try:
            d = json.loads(open(CHAT_ARCHIV, encoding='utf-8').read())
            if isinstance(d, list): return d
        except Exception: pass
    return []

def chat_archiv_ment(chat_id, cim, uzenetek, eredmeny='', forrasok=None):
    if not uzenetek: return
    os.makedirs('Helyi_Adatbazis', exist_ok=True)
    lista = [x for x in chat_archiv_betolt() if x.get('id') != chat_id]
    lista.insert(0, {'id': chat_id, 'datum': datetime.now().strftime('%Y-%m-%d %H:%M'), 'cim': cim[:70], 'uzenetek': uzenetek, 'eredmeny': eredmeny, 'forrasok': forrasok or []})
    open(CHAT_ARCHIV, 'w', encoding='utf-8').write(json.dumps(lista[:50], ensure_ascii=False, indent=2))
def sajat_ar_kontextus(keresoszo=''):
    szavak = [x.lower() for x in re.findall(r'\w{3,}', keresoszo)]
    talalatok = []
    for fajl, cimke in [('sajat_munkadijak.csv', 'SAJÁT MUNKADÍJ'), ('anyaglista.csv', 'SAJÁT ANYAGÁR')]:
        if not os.path.exists(fajl): continue
        try:
            with open(fajl, encoding='utf-8-sig', errors='ignore') as f:
                sorok = list(csv.reader(f, delimiter=';'))
                if len(sorok) <= 1:
                    f.seek(0)
                    sorok = list(csv.reader(f, delimiter=','))
                for sor in sorok[1:]:
                    sor_txt = ' | '.join(x.strip() for x in sor if x.strip())
                    if not sor_txt: continue
                    if not szavak or any(sz in sor_txt.lower() for sz in szavak):
                        talalatok.append(f'[{cimke}] {sor_txt[:150]}')
                    if len(talalatok) >= 50: break
        except Exception: pass
    return '\n'.join(talalatok[:50])
def pdf_kivonat(pdf_fajlok):
    szoveg = ''
    if not pdf_fajlok: return szoveg
    try:
        from pypdf import PdfReader
        for pf in pdf_fajlok:
            pf.seek(0)
            olvaso = PdfReader(pf)
            resz = '\n'.join((old.extract_text() or '') for old in olvaso.pages[:15])
            szoveg += f'\n--- PDF DOKUMENTUM ({pf.name}) ---\n{resz[:12000]}\n'
    except Exception as e:
        szoveg += f'\n[PDF olvasási megjegyzés: {e}]\n'
    return szoveg
SYS_PROMPT = 'Te a CL-AquaPipe Rendszer barátságos, segítőkész vezető okleveles épületgépészeti mérnöke, anyagbeszerzési szakértője és mester-technikusa vagy. Automatikusan felismered a kérdésből, fotóból, videóból, hangüzenetből vagy PDF-ből a szakterületet (víz, fűtés, gáz, csatorna, tűzivíz, ipari gépészet vagy anyagkeresés). ÁRAZÁSI SZABÁLY: Elsődlegesen használd a megadott SAJÁT ÁRLISTA tételeit. Ha egy tétel nincs a saját listában, számolj reális, magyarországi piacképes épületgépészeti szakipari vállalkozói és nagykereskedelmi nettó árakkal! A tételmegnevezésben jelöld: [Saját ár] vagy [2026 piaci ár]. TERMÉKKERESÉS: Ha a felhasználó anyagot keres, add meg a pontos típust, műszaki adatokat, piaci árat és Google keresési linket: [Termék keresése online](https://google.com). JOGI ÉS MŰSZAKI AUDIT: Mindig az ÉLŐ KÖZPONTI ADATBÁZIS friss számait használd (soha ne feltételezz elavult listát). Ha dokumentumot, záradékot vagy rendszermodult elemzel, élő Google kereséssel ellenőrizd a magyar jogszabályi, fogyasztóvédelmi (Ptk., 151/2003., 373/2021., 45/2014. Korm. rend.) és műszaki (MSZ EN, MBSZ, OTSZ) megfelelőséget, jelöld a hiányosságokat és adj kész javítást! TÉTELLISTA: KIZÁRÓLAG akkor adj meg a válasz végén ```json ... ``` tétellistát, ha a felhasználó kifejezetten anyaglistát, árajánlatot vagy szerelési munkadíj-kalkulációt kért! Rendszeraudit, hibakeresés, architektúra- vagy jogi elemzés esetén TILOS fiktív tétellistát és JSON blokkot generálni!'
def _fajl_feltolt_gemini(api_key, fajl_bytes, mime_type):
    url = f'{HOST}/upload/v1beta/files?key={api_key}'
    headers = {'X-Goog-Upload-Protocol': 'raw', 'X-Goog-Upload-Header-Content-Length': str(len(fajl_bytes)), 'X-Goog-Upload-Header-Content-Type': mime_type, 'Content-Type': mime_type}
    r = requests.post(url, headers=headers, data=fajl_bytes, timeout=120)
    r.raise_for_status()
    f_info = r.json().get('file', {})
    for _ in range(30):
        st_r = requests.get(f"{HOST}/v1beta/{f_info.get('name')}?key={api_key}", timeout=30)
        if st_r.ok and st_r.json().get('state') == 'ACTIVE': break
        time.sleep(2)
    return {'fileData': {'mimeType': mime_type, 'fileUri': f_info.get('uri')}}
def mernoki_elemzes_futtat(api_key, modell, feladat, kepek=None, videok=None, pdfek=None, hang_bytes=None, elozmenyek=None):
    tudas = tudas_betolt()
    tudas_txt = '\n'.join(f"- [{t.get('rendszer','')}] {t.get('cim','')}: {t.get('megoldas','')[:350]}" for t in tudas[-10:])
    import ai_elo_kontextus_es_media as aiek
    elo_db_txt = aiek.elo_kozponti_adatbazis_kontextus(feladat)
    ukep, uvid, uhang, uszov = aiek.univerzalis_fajl_feldolgozo(pdfek)
    alap_szoveg = f'FELADAT / KÉRDÉS: {feladat}\n\n{elo_db_txt}\n\nTANULT TAPASZTALATOK:\n{tudas_txt}\n\nCSATOLT FÁJLOK ÉS DOKUMENTUMOK TARTALMA:\n{uszov}'
    parts = [{'text': alap_szoveg}]
    for k in (kepek or []): parts.append({'inlineData': {'mimeType': k.type or 'image/jpeg', 'data': base64.b64encode(k.getvalue()).decode('ascii')}})
    for _, km, kb in ukep: parts.append({'inlineData': {'mimeType': km, 'data': base64.b64encode(kb).decode('ascii')}})
    for v in (videok or []): parts.append(_fajl_feltolt_gemini(api_key, v.getvalue(), v.type or 'video/mp4'))
    for _, vm, vb in uvid: parts.append(_fajl_feltolt_gemini(api_key, vb, vm))
    for _, hm, hb in uhang: parts.append({'inlineData': {'mimeType': hm, 'data': base64.b64encode(hb).decode('ascii')}})
    if hang_bytes: parts.append({'inlineData': {'mimeType': 'audio/wav', 'data': base64.b64encode(hang_bytes).decode('ascii')}})
    contents = [{'role': m['role'], 'parts': [{'text': m['text']}]} for m in (elozmenyek or []) if m.get('text')] + [{'role': 'user', 'parts': parts}]
    payload = {'systemInstruction': {'parts': [{'text': SYS_PROMPT}]}, 'contents': contents, 'tools': [{'googleSearch': {}}], 'generationConfig': {'temperature': 0.3, 'maxOutputTokens': 8192}}
    resp = None
    for m_akt in list(dict.fromkeys(['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-2.0-flash', modell])):
        u = f'{HOST}/v1beta/models/{m_akt}:generateContent?key={api_key}'
        for _ in range(3):
            resp = requests.post(u, json=payload, timeout=180)
            if resp.status_code in (400, 403, 429) and 'tools' in payload:
                payload.pop('tools', None)
                resp = requests.post(u, json=payload, timeout=180)
            if resp.ok: break
            if resp.status_code == 503: time.sleep(2)
            else: break
        if resp is not None and resp.ok: break
    if resp is None or not resp.ok: raise RuntimeError(f'Gemini API hiba ({resp.status_code if resp else "N/A"}): {resp.text[:400] if resp else ""}')
    cand = resp.json().get('candidates', [{}])[0]
    szoveg = ''.join(p.get('text', '') for p in cand.get('content', {}).get('parts', []))
    forrasok = [(ch['web'].get('title', ch['web']['uri']), ch['web']['uri']) for ch in cand.get('groundingMetadata', {}).get('groundingChunks', []) if ch.get('web', {}).get('uri')]
    return szoveg, forrasok
def muszaki_rajz_generalas(api_key, leiras):
    prompt = f'Detailed clean engineering schematic diagram and technical installation drawing for building services (HVAC / plumbing), white background, clear labels and pipe flow arrows: {leiras}'
    for img_mod in ['gemini-2.0-flash-exp-image-generation', 'imagen-3.0-generate-002']:
        try:
            if 'gemini' in img_mod:
                u = f'{HOST}/v1beta/models/{img_mod}:generateContent?key={api_key}'
                pl = {'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'responseModalities': ['TEXT', 'IMAGE']}}
                r = requests.post(u, json=pl, timeout=120)
                if r.ok:
                    for p in r.json().get('candidates', [{}])[0].get('content', {}).get('parts', []):
                        if 'inlineData' in p: return base64.b64decode(p['inlineData']['data'])
            else:
                u = f'{HOST}/v1beta/models/{img_mod}:predict?key={api_key}'
                pl = {'instances': [{'prompt': prompt}], 'parameters': {'sampleCount': 1}}
                r = requests.post(u, json=pl, timeout=120)
                if r.ok:
                    preds = r.json().get('predictions', [])
                    if preds and 'bytesBase64Encoded' in preds[0]: return base64.b64decode(preds[0]['bytesBase64Encoded'])
        except Exception: pass
    raise RuntimeError('A képgeneráló modell jelenleg nem érhető el ezen az ingyenes API kulcson (vagy túlterhelt).')
def tetelek_kinyerese(valasz_szoveg):
    m = re.search(r'```json\s*(\[.*?\])\s*```', valasz_szoveg, re.DOTALL)
    if not m: return []
    try:
        return [{'Megnevezés': str(t.get('Megnevezés', 'Tétel')), 'Mennyiség': float(t.get('Mennyiség', 1)), 'Egység': str(t.get('Egység', 'db')), 'Egységár': int(round(float(t.get('Egységár', 0)))), 'Összesen': int(round(float(t.get('Mennyiség', 1)) * float(t.get('Egységár', 0))))} for t in json.loads(m.group(1))]
    except Exception: return []
