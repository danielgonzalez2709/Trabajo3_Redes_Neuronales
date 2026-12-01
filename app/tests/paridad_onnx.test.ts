// Paridad de M2 con Python: el ONNX corrido con onnxruntime-web (en Node, con el mismo .wasm que sirve la app) reproduce las
// probabilidades, los mapas y el CAM de PyTorch, y el preprocesado desde un ARCHIVO de imagen (redimensionado en TypeScript)
// reproduce el de Python dentro de una tolerancia documentada. Se corre sobre lo SERVIDO (juguete o real) y sobre el fixture
// de juguete.
//
// Tolerancias:
// - desde una entrada ya al tamaño del modelo: 1e-4 en probabilidades y mapas (solo difiere la aritmética en float32 entre
//   PyTorch y onnxruntime-web);
// - desde un archivo de imagen: el redimensionado de Python (PIL BILINEAR, aritmética de punto fijo) y el de
//   `redimensionarBilineal` (coma flotante y redondeo a uint8 entre pasadas) pueden diferir en ±1 nivel de color por píxel; y
//   el decodificador del navegador, además, puede diferir del de PIL en JPEG. Se exige que ningún píxel difiera más de
//   NIVEL_MAX_PIXEL niveles y que las probabilidades difieran menos de TOL_PROB_ARCHIVO (un cambio de ±1 nivel mueve
//   las probabilidades del modelo del orden de 1e-3 por la escala de la normalización).
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { describe, expect, it } from "vitest";
import { calcularCam, indiceMaximo, preprocesar, softmax } from "../lib/clasificar";
import { validarEntradaCaso, validarMetaM2, type CasoParidadM2 } from "../lib/contratos";
import { redimensionarBilineal } from "../lib/imagen";
import { decodificarPng, leerJuguete, leerModelo, rutaJuguete, rutaModelo, rutaPublica } from "./ayuda";

const NIVEL_MAX_PIXEL = 1; // en la imagen de ejemplo coinciden exactamente (0 niveles); 1 deja margen para otras imágenes
const TOL_PROB_ARCHIVO = 0.01;
const TOL_ONNX = 1e-4;

const fuentes = [
  { etiqueta: "servido", leer: leerModelo, ruta: rutaModelo },
  { etiqueta: "fixture de juguete", leer: leerJuguete, ruta: rutaJuguete },
];

for (const { etiqueta, leer, ruta } of fuentes) {
  const meta = validarMetaM2(leer("m2/meta.json"));
  const { alto, ancho } = meta.tamano_entrada;

  const entradaDe = (c: CasoParidadM2): number[] =>
    c.entrada_rgb ?? validarEntradaCaso(leer(`m2/${c.entrada_archivo}`), meta.tamano_entrada, `m2/${c.entrada_archivo}`);

  async function sesion() {
    const ort = await import("onnxruntime-web/wasm");
    ort.env.wasm.wasmPaths = pathToFileURL(rutaPublica("ort/")).href; // en Node el cargador exige una URL file://
    ort.env.wasm.numThreads = 1;
    const modelo = await ort.InferenceSession.create(new Uint8Array(readFileSync(ruta(`m2/${meta.archivo_modelo}`))), { executionProviders: ["wasm"] });
    return async (rgb: ArrayLike<number>) => {
      const entrada = new ort.Tensor("float32", preprocesar(rgb, meta), [1, 3, alto, ancho]);
      const s = await modelo.run({ [meta.entrada_onnx]: entrada });
      return { logits: Array.from(s[meta.salidas_onnx.logits].data as Float32Array), mapas: s[meta.salidas_onnx.mapas].data as Float32Array };
    };
  }

  const delArchivo = meta.casos_paridad.filter((c) => c.imagen !== undefined);

  describe(`M2 (${etiqueta}): el ONNX en onnxruntime-web reproduce a PyTorch`, () => {
    it("probabilidades, clase, mapas y CAM de cada caso", async () => {
      expect(meta.casos_paridad.length).toBeGreaterThan(0);
      const correr = await sesion();
      for (const c of meta.casos_paridad) {
        const { logits, mapas } = await correr(entradaDe(c));
        softmax(logits).forEach((p, i) => expect(p, `${c.id} prob ${i}`).toBeCloseTo(c.probabilidades[i], 4));
        expect(indiceMaximo(logits), c.id).toBe(c.clase_predicha);
        expect(mapas.length).toBe(c.mapas.length);
        mapas.forEach((v, i) => expect(Math.abs(v - c.mapas[i]), `${c.id} mapa ${i}`).toBeLessThan(TOL_ONNX));
        calcularCam(mapas, c.forma_mapas, meta.pesos_cabeza[c.clase_predicha]).forEach((v, i) =>
          expect(Math.abs(v - c.cam_clase_predicha[i]), `${c.id} cam ${i}`).toBeLessThan(TOL_ONNX * 10),
        );
      }
    }, 60_000);

    // Los casos desde un archivo de imagen son opcionales en el contrato: si el modelo servido no trae ninguno, no aplica.
    it.skipIf(delArchivo.length === 0)("desde un archivo de imagen (sin redimensionar): el redimensionado de la app reproduce al de Python con tolerancia", async () => {
      const correr = await sesion();
      for (const c of delArchivo) {
        const png = decodificarPng(new Uint8Array(readFileSync(ruta(`m2/ejemplos/${c.imagen}`))));
        expect(Math.max(png.alto, png.ancho), "la imagen de partida debe ser mayor que la entrada").toBeGreaterThan(Math.max(alto, ancho));
        const propio = redimensionarBilineal(png, alto, ancho);
        const esperado = entradaDe(c);
        const dif = Array.from(propio, (v, i) => Math.abs(v - esperado[i]));
        // reduce y no Math.max(...dif): con 224×224×3 valores el spread desborda la pila.
        expect(dif.reduce((a, b) => Math.max(a, b), 0), `${c.id}: píxel más lejano`).toBeLessThanOrEqual(NIVEL_MAX_PIXEL);
        const { logits } = await correr(propio);
        softmax(logits).forEach((p, i) => expect(Math.abs(p - c.probabilidades[i]), `${c.id} prob ${i}`).toBeLessThan(TOL_PROB_ARCHIVO));
        expect(indiceMaximo(logits), c.id).toBe(c.clase_predicha);
      }
    }, 60_000);
  });
}

it("el fixture de juguete siempre trae al menos un caso desde un archivo de imagen", () => {
  expect(validarMetaM2(leerJuguete("m2/meta.json")).casos_paridad.some((c) => c.imagen !== undefined)).toBe(true);
});
