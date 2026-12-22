package pl.froghome.app;

import android.graphics.Color;
import android.os.Bundle;
import android.view.View;
import androidx.activity.EdgeToEdge;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    // --green-dark z frontend/src/styles.css: kolor pasów pod paskiem statusu i nawigacji.
    private static final int BARS_COLOR = Color.parseColor("#1f6b38");

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);

        // Strona nie musi nic wiedzieć o paskach systemowych: WebView dostaje natywny
        // odstęp od paska statusu, nawigacji i klawiatury, a env(safe-area-inset-*) = 0.
        // Działa więc niezależnie od tego, jaki CSS jest wdrożony na serwerze.
        // Wbudowane SystemBars Capacitora: insetsHandling = "disable" (bez drugiego odstępu),
        // style = "DARK" (jasne ikony na zielonym) — patrz capacitor.config.json.
        View content = findViewById(android.R.id.content);
        content.setBackgroundColor(BARS_COLOR);
        ViewCompat.setOnApplyWindowInsetsListener(content, (v, insets) -> {
            Insets sys = insets.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
            Insets ime = insets.getInsets(WindowInsetsCompat.Type.ime());
            v.setPadding(sys.left, sys.top, sys.right, Math.max(sys.bottom, ime.bottom));
            // Nie CONSUMED (psuje przeliczanie w WebView), tylko wyzerowane wcięcia.
            return new WindowInsetsCompat.Builder(insets)
                .setInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout(), Insets.NONE)
                .setInsets(WindowInsetsCompat.Type.ime(), Insets.NONE)
                .build();
        });
    }
}
