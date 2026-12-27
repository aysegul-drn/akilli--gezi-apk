package com.ayseguldrn.akilligezi;

import android.os.Bundle;
import android.webkit.CookieManager;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);

        // The API is on a different HTTPS host from Capacitor's local WebView.
        // Accept its secure session and CSRF cookies so authenticated requests work.
        if (getBridge() != null && getBridge().getWebView() != null) {
            CookieManager.getInstance().setAcceptCookie(true);
            CookieManager.getInstance().setAcceptThirdPartyCookies(
                getBridge().getWebView(), true
            );
        }
    }
}
