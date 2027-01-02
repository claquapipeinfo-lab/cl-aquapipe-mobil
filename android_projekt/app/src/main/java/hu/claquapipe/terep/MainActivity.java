package hu.claquapipe.terep;

import android.Manifest;
import android.app.Activity;
import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.hardware.biometrics.BiometricManager;
import android.hardware.biometrics.BiometricPrompt;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.Environment;
import android.os.StrictMode;
import android.provider.MediaStore;
import android.webkit.CookieManager;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.app.DownloadManager;
import android.util.Base64;
import android.webkit.DownloadListener;
import android.webkit.URLUtil;
import android.webkit.WebView;
import java.io.FileOutputStream;
import android.webkit.WebViewClient;
import java.io.File;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;

public class MainActivity extends Activity {
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;
    private Uri cameraPhotoUri;
    private static final int PERM_REQ_CODE = 101;
    private static final int FILE_CHOOSER_REQ = 202;
    private static final int KEYGUARD_REQ = 303;
    private boolean biometriaFolyamatban = false;
    private boolean feloldvaEbbenAMunkamenetben = false;

    public class AndroidAuthBridge {
        @JavascriptInterface
        public void saveLogin(String ck, String ak, String pk) {
            getSharedPreferences("cl_aquapipe_prefs", MODE_PRIVATE).edit()
                .putString("ck", ck).putString("ak", ak).putString("pk", pk).putBoolean("logged", true).apply();
        }
        @JavascriptInterface
        public String getSavedLoginJson() {
            SharedPreferences sp = getSharedPreferences("cl_aquapipe_prefs", MODE_PRIVATE);
            if (!sp.getBoolean("logged", false)) return "{}";
            return "{\"ck\":\"" + sp.getString("ck", "") + "\",\"ak\":\"" + sp.getString("ak", "") + "\",\"pk\":\"" + sp.getString("pk", "") + "\"}";
        }
        @JavascriptInterface
        public void clearLogin() {
            getSharedPreferences("cl_aquapipe_prefs", MODE_PRIVATE).edit().clear().apply();
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        StrictMode.setVmPolicy(new StrictMode.VmPolicy.Builder().build());
        inditsWebView();
        kerjMindenEngedelytEsInditsBiometriat();
    }

    private void kerjMindenEngedelytEsInditsBiometriat() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            List<String> sz = new ArrayList<>();
            sz.add(Manifest.permission.ACCESS_FINE_LOCATION);
            sz.add(Manifest.permission.ACCESS_COARSE_LOCATION);
            sz.add(Manifest.permission.CAMERA);
            sz.add(Manifest.permission.CALL_PHONE);
            if (Build.VERSION.SDK_INT >= 33) sz.add("android.permission.READ_MEDIA_IMAGES");
            else sz.add(Manifest.permission.READ_EXTERNAL_STORAGE);
            List<String> hi = new ArrayList<>();
            for (String p : sz) if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) hi.add(p);
            if (!hi.isEmpty()) { requestPermissions(hi.toArray(new String[0]), PERM_REQ_CODE); return; }
        }
        inditsBiometrikusZarat();
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == PERM_REQ_CODE) inditsBiometrikusZarat();
    }

    private void inditsBiometrikusZarat() {
        if (feloldvaEbbenAMunkamenetben || biometriaFolyamatban) return;
        KeyguardManager km = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
        if (km != null && !km.isDeviceSecure()) { feloldvaEbbenAMunkamenetben = true; return; }
        biometriaFolyamatban = true;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            try {
                BiometricPrompt.Builder b = new BiometricPrompt.Builder(this)
                    .setTitle("CL-AquaPipe Terep — Biztonsági zár")
                    .setSubtitle("Azonosítsd magad ujjlenyomattal vagy arcfelismeréssel");
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    b.setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG | BiometricManager.Authenticators.BIOMETRIC_WEAK | BiometricManager.Authenticators.DEVICE_CREDENTIAL);
                } else {
                    b.setNegativeButton("Készülék PIN / Minta", getMainExecutor(), (d, w) -> { biometriaFolyamatban = false; inditsKeyguardZarat(km); });
                }
                b.build().authenticate(new CancellationSignal(), getMainExecutor(), new BiometricPrompt.AuthenticationCallback() {
                    @Override public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult r) { biometriaFolyamatban = false; feloldvaEbbenAMunkamenetben = true; }
                    @Override public void onAuthenticationError(int c, CharSequence e) { biometriaFolyamatban = false; if (!feloldvaEbbenAMunkamenetben) inditsKeyguardZarat(km); }
                });
                return;
            } catch (Exception e) { biometriaFolyamatban = false; }
        }
        inditsKeyguardZarat(km);
    }

    private void inditsKeyguardZarat(KeyguardManager km) {
        if (km != null && Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            Intent i = km.createConfirmDeviceCredentialIntent("CL-AquaPipe Terep", "Add meg a készülék zárolási kódját");
            if (i != null) { startActivityForResult(i, KEYGUARD_REQ); return; }
        }
        feloldvaEbbenAMunkamenetben = true;
    }

    private void inditsWebView() {
        webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setGeolocationEnabled(true);
        ws.setAllowFileAccess(true);
        ws.setAllowContentAccess(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        CookieManager.getInstance().setAcceptCookie(true);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) CookieManager.getInstance().setAcceptThirdPartyCookies(webView, true);
        webView.addJavascriptInterface(new AndroidAuthBridge(), "AndroidAuthBridge");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String url = request.getUrl().toString();
                if (url.startsWith("tel:") || url.startsWith("mailto:") || url.startsWith("sms:")
                    || url.startsWith("geo:") || url.startsWith("google.navigation:")
                    || url.contains("https://google.com") || url.contains("waze.com")) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); return true; } catch (Exception ignored) {}
                }
                if (!url.contains("streamlit.app") && !url.contains("supabase.co")) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); return true; } catch (Exception ignored) {}
                }
                return false;
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                callback.invoke(origin, true, false);
            }
            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> request.grant(request.getResources()));
            }
            @Override
            public boolean onShowFileChooser(WebView webView, ValueCallback<Uri[]> filePathCallback, FileChooserParams fileChooserParams) {
                if (MainActivity.this.filePathCallback != null) MainActivity.this.filePathCallback.onReceiveValue(null);
                MainActivity.this.filePathCallback = filePathCallback;
                Intent cam = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
                if (cam.resolveActivity(getPackageManager()) != null) {
                    try {
                        String ts = new SimpleDateFormat("yyyyMMdd_HHmmss", Locale.getDefault()).format(new Date());
                        File f = File.createTempFile("TEREP_" + ts + "_", ".jpg", getExternalFilesDir(Environment.DIRECTORY_PICTURES));
                        cameraPhotoUri = Uri.fromFile(f);
                        cam.putExtra(MediaStore.EXTRA_OUTPUT, cameraPhotoUri);
                    } catch (IOException ex) { cameraPhotoUri = null; }
                }
                Intent gal = new Intent(Intent.ACTION_GET_CONTENT);
                gal.addCategory(Intent.CATEGORY_OPENABLE);
                gal.setType("image/*");
                gal.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                Intent ch = new Intent(Intent.ACTION_CHOOSER);
                ch.putExtra(Intent.EXTRA_INTENT, gal);
                ch.putExtra(Intent.EXTRA_TITLE, "Fotó választása a galériából vagy kamera");
                if (cameraPhotoUri != null) ch.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{cam});
                startActivityForResult(ch, FILE_CHOOSER_REQ);
                return true;
            }
        });
        setContentView(webView);
        
        webView.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public void saveBase64File(String base64Data, String fileName, String mimeType) {
                try {
                    String pureBase64 = base64Data.contains(",") ? base64Data.substring(base64Data.indexOf(",") + 1) : base64Data;
                    byte[] bytes = android.util.Base64.decode(pureBase64, android.util.Base64.DEFAULT);
                    File dlDir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
                    if (!dlDir.exists()) dlDir.mkdirs();
                    String safeName = (fileName == null || fileName.isEmpty()) ? "CL_AquaPipe_Dokumentum.pdf" : fileName;
                    File outFile = new File(dlDir, safeName);
                    java.io.FileOutputStream fos = new java.io.FileOutputStream(outFile);
                    fos.write(bytes);
                    fos.close();
                    runOnUiThread(() -> android.widget.Toast.makeText(MainActivity.this, "Letöltve a Letöltések mappába: " + safeName, android.widget.Toast.LENGTH_LONG).show());
                } catch (Exception e) {
                    runOnUiThread(() -> android.widget.Toast.makeText(MainActivity.this, "Letöltési hiba: " + e.getMessage(), android.widget.Toast.LENGTH_LONG).show());
                }
            }
        }, "AndroidDownloadBridge");
        webView.setDownloadListener(new android.webkit.DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition, String mimeType, long contentLength) {
                String fName = android.webkit.URLUtil.guessFileName(url, contentDisposition, mimeType);
                if (url.startsWith("blob:")) {
                    String js = "javascript:(function(){var xhr=new XMLHttpRequest();xhr.open('GET','" + url + "',true);xhr.responseType='blob';xhr.onload=function(){if(this.status===200){var r=new FileReader();r.readAsDataURL(this.response);r.onloadend=function(){AndroidDownloadBridge.saveBase64File(r.result,'" + fName + "','" + mimeType + "');};}};xhr.send();})();";
                    webView.evaluateJavascript(js, null);
                } else if (url.startsWith("data:")) {
                    webView.evaluateJavascript("javascript:AndroidDownloadBridge.saveBase64File('" + url + "','" + fName + "','" + mimeType + "');", null);
                }
            }
        });
        webView.loadUrl("https://mobilapppy-rnmb3smbb65ay7hu5t5jhr.streamlit.app/");
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == KEYGUARD_REQ) {
            if (resultCode == Activity.RESULT_OK) feloldvaEbbenAMunkamenetben = true;
            else finish();
            return;
        }
        if (requestCode == FILE_CHOOSER_REQ && filePathCallback != null) {
            Uri[] results = null;
            if (resultCode == Activity.RESULT_OK) {
                if (data != null && data.getClipData() != null) {
                    int n = data.getClipData().getItemCount();
                    results = new Uri[n];
                    for (int i = 0; i < n; i++) results[i] = data.getClipData().getItemAt(i).getUri();
                } else if (data != null && data.getData() != null) {
                    results = new Uri[]{data.getData()};
                } else if (cameraPhotoUri != null) {
                    results = new Uri[]{cameraPhotoUri};
                }
            }
            filePathCallback.onReceiveValue(results);
            filePathCallback = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }
}
