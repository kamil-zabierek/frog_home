// Konfiguracja Capacitora. Aplikacja to okno na serwer Frog Home (+ powiadomienia systemowe),
// więc adres serwera jest wymagany: FROG_SERVER_URL w mobile/.env (patrz .env.example).
const serverUrl = process.env.FROG_SERVER_URL;
if (!serverUrl || !/^https?:\/\/[^/]+/.test(serverUrl)) {
  throw new Error("Ustaw FROG_SERVER_URL (np. https://frog.example.pl) w mobile/.env");
}

/** @type {import('@capacitor/cli').CapacitorConfig} */
module.exports = {
  appId: "pl.froghome.app",
  appName: "Frog Home",
  webDir: "www",
  server: {
    url: serverUrl.replace(/\/+$/, ""),
    androidScheme: "https",
    // Serwer w sieci domowej bez HTTPS wymaga zezwolenia na ruch nieszyfrowany.
    cleartext: serverUrl.startsWith("http://"),
    // Strona z www/ pokazywana, gdy serwer jest nieosiągalny (sama ponawia połączenie).
    errorPath: "offline.html",
  },
  plugins: {
    SystemBars: {
      insetsHandling: "disable",
      style: "DARK",
    },
    LocalNotifications: {
      smallIcon: "ic_stat_frog",
      iconColor: "#2f8f4e",
    },
  },
};
