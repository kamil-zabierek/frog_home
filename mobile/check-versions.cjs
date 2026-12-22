// Wtyczki Capacitora są w dwóch miejscach: część JS w frontendzie (ładowana z serwera)
// i część natywna w APK. Wersje muszą być identyczne, inaczej wywołania mogą się rozjechać.
const fs = require("node:fs");
const path = require("node:path");

const frontendPath = process.argv[2];
const read = (file) => JSON.parse(fs.readFileSync(file, "utf8")).dependencies ?? {};
const mobile = read(path.join(__dirname, "package.json"));
const frontend = read(frontendPath);

const mismatches = Object.keys(frontend)
  .filter((name) => name.startsWith("@capacitor/"))
  .filter((name) => mobile[name] !== frontend[name])
  .map((name) => `  ${name}: frontend ${frontend[name]}, mobile ${mobile[name] ?? "brak"}`);

if (mismatches.length) {
  console.error(`Różne wersje Capacitora we frontend/ i mobile/ (package.json):\n${mismatches.join("\n")}`);
  process.exit(1);
}
console.log("Wersje Capacitora zgodne z frontendem.");
