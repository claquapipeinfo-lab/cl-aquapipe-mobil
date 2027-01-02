# -*- coding: utf-8 -*-
import json, sqlite3
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components

def render_biometria_szenzor_gomb(auto_kod: str):
    ak_js = json.dumps(auto_kod)
    html_kod = """
    <div style="text-align:center;margin:8px 0;">
      <button type="button" onclick="inditBiometria()"
        style="width:100%;padding:16px;border-radius:12px;border:2px solid #D4AF37;background:linear-gradient(135deg,#D4AF37,#F3D066);color:#0B2545;font-size:17px;font-weight:900;cursor:pointer;">
        👆 BELÉPÉS UJJLENYOMATTAL / FACE ID-VAL
      </button>
      <div id="bioMsg" style="color:#E2E8F0;font-size:13px;margin-top:8px;"></div>
    </div>
    <script>
    function jelzesKesz() {
        localStorage.setItem('clap_bio_ok', '1');
        const u = new URL(window.parent.location.href);
        u.searchParams.set('bio_ok', '1');
        window.parent.location.replace(u.toString());
    }
    async function inditBiometria() {
        const msg = document.getElementById('bioMsg');
        const ak = __AK_JS__;
        try {
            if (window.PublicKeyCredential) {
                const ch = new Uint8Array(32);
                window.crypto.getRandomValues(ch);
                let credId = localStorage.getItem('clap_webauthn_id');
                if (!credId) {
                    const uid = new TextEncoder().encode('clap-' + ak);
                    const cred = await navigator.credentials.create({
                        publicKey: {
                            challenge: ch,
                            rp: { name: 'CL-AquaPipe Terepi App' },
                            user: { id: uid, name: ak, displayName: 'Szervizauto ' + ak },
                            pubKeyCredParams: [{ type: 'public-key', alg: -7 }, { type: 'public-key', alg: -257 }],
                            authenticatorSelection: { authenticatorAttachment: 'platform', userVerification: 'required' },
                            timeout: 60000
                        }
                    });
                    if (cred && cred.rawId) {
                        const arr = Array.from(new Uint8Array(cred.rawId));
                        localStorage.setItem('clap_webauthn_id', btoa(String.fromCharCode.apply(null, arr)));
                    }
                    msg.innerText = '✅ Ujjlenyomat rögzítve! Belépés...';
                    jelzesKesz();
                    return;
                } else {
                    const bin = atob(credId);
                    const raw = new Uint8Array(bin.length);
                    for (let i = 0; i < bin.length; i++) raw[i] = bin.charCodeAt(i);
                    await navigator.credentials.get({
                        publicKey: {
                            challenge: ch,
                            allowCredentials: [{ type: 'public-key', id: raw }],
                            userVerification: 'required',
                            timeout: 60000
                        }
                    });
                    msg.innerText = '✅ Biometrikus azonosítás sikeres! Belépés...';
                    jelzesKesz();
                    return;
                }
            }
        } catch(err) {
            msg.innerText = 'ℹ️ Szenzor megszakítva vagy nem elérhető — használd az alábbi gyors PIN-feloldást.';
            return;
        }
        msg.innerText = 'ℹ️ Böngésző nem támogatja az ujjlenyomatot — használd a gyors PIN-feloldást.';
    }
    </script>
    """.replace("__AK_JS__", ak_js)
    components.html(html_kod, height=115)
