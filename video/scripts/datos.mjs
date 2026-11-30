// Copia al video las cifras que muestra (nunca se escriben a mano): NDCG@5 de prueba por semilla de los cuatro modelos de
// M3, leídos de results/data/m3/semillas/<modelo>_seed<n>.json. Uso: npm run datos (desde video/).
import { readdirSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const aqui = dirname(fileURLToPath(import.meta.url));
const carpeta = join(aqui, "..", "..", "results", "data", "m3", "semillas");
const modelos = ["red", "mf_als", "popularidad", "aleatorio"];
const salida = { fuente: "results/data/m3/semillas/*.json · metricas.global.ndcg@5 (prueba)", metrica: "NDCG@5", modelos: {} };
for (const m of modelos) {
  const archivos = readdirSync(carpeta).filter((a) => a.startsWith(`${m}_seed`) && a.endsWith(".json"));
  const filas = archivos.map((a) => JSON.parse(readFileSync(join(carpeta, a), "utf8")));
  filas.sort((a, b) => a.semilla - b.semilla);
  salida.modelos[m] = filas.map((f) => f.metricas.global["ndcg@5"]);
}
const destino = join(aqui, "..", "public", "datos", "semillas_m3.json");
mkdirSync(dirname(destino), { recursive: true });
writeFileSync(destino, JSON.stringify(salida, null, 2) + "\n");
console.log(`${destino}: ${Object.entries(salida.modelos).map(([m, v]) => `${m} ${v.length}`).join(", ")}`);
