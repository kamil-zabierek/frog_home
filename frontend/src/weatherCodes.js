// Kody pogody WMO używane przez Open-Meteo → ikona i opis po polsku.
const CODES = {
  0: ["☀️", "🌙", "Bezchmurnie"],
  1: ["🌤️", "🌙", "Przeważnie bezchmurnie"],
  2: ["⛅", "☁️", "Częściowe zachmurzenie"],
  3: ["☁️", "☁️", "Pochmurno"],
  45: ["🌫️", "🌫️", "Mgła"],
  48: ["🌫️", "🌫️", "Mgła osadzająca szadź"],
  51: ["🌦️", "🌧️", "Słaba mżawka"],
  53: ["🌦️", "🌧️", "Mżawka"],
  55: ["🌧️", "🌧️", "Gęsta mżawka"],
  56: ["🌧️", "🌧️", "Marznąca mżawka"],
  57: ["🌧️", "🌧️", "Silna marznąca mżawka"],
  61: ["🌦️", "🌧️", "Słaby deszcz"],
  63: ["🌧️", "🌧️", "Deszcz"],
  65: ["🌧️", "🌧️", "Ulewa"],
  66: ["🌧️", "🌧️", "Marznący deszcz"],
  67: ["🌧️", "🌧️", "Silny marznący deszcz"],
  71: ["🌨️", "🌨️", "Słaby śnieg"],
  73: ["🌨️", "🌨️", "Śnieg"],
  75: ["❄️", "❄️", "Intensywny śnieg"],
  77: ["🌨️", "🌨️", "Ziarnisty śnieg"],
  80: ["🌦️", "🌧️", "Przelotny deszcz"],
  81: ["🌧️", "🌧️", "Przelotne opady deszczu"],
  82: ["⛈️", "⛈️", "Gwałtowne opady deszczu"],
  85: ["🌨️", "🌨️", "Przelotny śnieg"],
  86: ["❄️", "❄️", "Silne opady śniegu"],
  95: ["⛈️", "⛈️", "Burza"],
  96: ["⛈️", "⛈️", "Burza z gradem"],
  99: ["⛈️", "⛈️", "Silna burza z gradem"],
};

export function describeWeather(code, isDay = true) {
  const [day, night, label] = CODES[code] ?? ["🌡️", "🌡️", "Brak opisu"];
  return { icon: isDay ? day : night, label };
}
