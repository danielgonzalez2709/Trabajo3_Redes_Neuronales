// DA-6: `dimensionar()` real de M1 (Camila, núcleo §5.4; src/m1_demanda/operacion.py) portada a TypeScript, con paridad
// contra los 18 casos de Python. El fixture lo escribe el exportador de Camila:
//   python -m src.m1_demanda.exportar --forzar --app app/tests/fixtures/real/m1
// y tests/test_fixture_operacion_m1.py comprueba que sigue igual a lo que exportaría hoy.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { validarOperacion } from "../lib/contratos";
import { dimensionarReal, dimensionarSegun, parametrosBase, rutaRegreso, tablaOperacion } from "../lib/dimensionar";

const leer = (ruta: string) => JSON.parse(readFileSync(join(__dirname, "fixtures", "real", ruta), "utf-8"));
const operacion = validarOperacion(leer("m1/operacion.json"));

describe("dimensionarReal: paridad con la dimensionar() de Python", () => {
  it("el fixture es el real y trae casos", () => {
    expect(operacion.juguete).toBe(false);
    expect(operacion.funcion).toBe("dimensionar");
    expect(operacion.casos_paridad.length).toBeGreaterThanOrEqual(18);
  });

  it.each(operacion.casos_paridad.map((c, i) => [i, c] as const))("caso %i reproduce despachos, vehículos, conductores y pasos", (_, c) => {
    const r = dimensionarReal(c.entrada.demanda, c.entrada.parametros);
    expect({ despachos: r.despachos, vehiculos: r.vehiculos, conductores: r.conductores }).toEqual({
      despachos: c.salida.despachos,
      vehiculos: c.salida.vehiculos,
      conductores: c.salida.conductores,
    });
    for (const [k, v] of Object.entries(c.salida.pasos ?? {})) expect(r.pasos[k], k).toBeCloseTo(v, 9);
  });
});

describe("parametrosBase con regreso", () => {
  it("la ruta de regreso es la misma con origen y destino invertidos", () => {
    expect(rutaRegreso("11001-76001")).toBe("76001-11001");
    expect(() => rutaRegreso("sin-guion-doble-x")).toThrow(/ruta/);
    expect(() => parametrosBase(operacion.parametros, "99999-11001", true)).toThrow(/ruta/);
  });

  it("agrega los parámetros del regreso con el prefijo `regreso.` (como el exportador de Python)", () => {
    for (const c of operacion.casos_paridad.slice(0, 6)) {
      const base = parametrosBase(operacion.parametros, c.entrada.ruta_id, true);
      const esperadas = Object.keys(c.entrada.parametros).filter((k) => k !== "regreso.demanda").sort();
      expect(Object.keys(base).sort()).toEqual(esperadas);
      for (const k of esperadas) expect(base[k], k).toBeCloseTo(c.entrada.parametros[k], 12);
    }
  });
});

describe("dimensionarReal: propiedades", () => {
  const c = operacion.casos_paridad[0];
  const p = c.entrada.parametros;

  it("sin demanda en los dos sentidos no hay despachos, vehículos ni conductores", () => {
    expect(dimensionarReal(0, { ...p, "regreso.demanda": 0 })).toMatchObject({ despachos: 0, vehiculos: 0, conductores: 0 });
  });

  it("más ocupación objetivo nunca pide más despachos", () => {
    const a = dimensionarReal(c.entrada.demanda, { ...p, "globales.ocupacion_objetivo": 0.5 }).despachos;
    const b = dimensionarReal(c.entrada.demanda, { ...p, "globales.ocupacion_objetivo": 0.8 }).despachos;
    expect(b).toBeLessThanOrEqual(a);
  });

  it("vehículos y conductores son del corredor: dependen del sentido con más despachos", () => {
    const ida = dimensionarReal(c.entrada.demanda, { ...p, "regreso.demanda": 0 });
    const ambos = dimensionarReal(c.entrada.demanda, { ...p, "regreso.demanda": c.entrada.demanda * 3 });
    expect(ambos.vehiculos).toBeGreaterThan(ida.vehiculos);
    expect(ambos.despachos).toBe(ida.despachos);
  });

  it("falta el regreso: error claro", () => {
    const sin = { ...p };
    delete sin["regreso.demanda"];
    expect(() => dimensionarReal(10, sin)).toThrow(/regreso\.demanda/);
  });

  it("dimensionarSegun elige la función que declara operacion.json", () => {
    expect(dimensionarSegun("dimensionar", c.entrada.demanda, p).despachos).toBe(c.salida.despachos);
    expect(() => dimensionarSegun("otra", 1, p)).toThrow(/función/);
  });
});

describe("tablaOperacion con la función real", () => {
  it("usa la demanda del regreso del mismo día y del mismo cuantil", () => {
    const c = operacion.casos_paridad[0];
    const base = parametrosBase(operacion.parametros, c.entrada.ruta_id, true);
    const cuantiles = [0.5, 0.75, 0.9, 0.95];
    const dia = (fecha: string, v: number) => ({ h: 1, fecha, punto: v, q: [v, v, v, v] });
    const ida = [dia("2023-12-02", c.entrada.demanda)];
    const regreso = [dia("2023-12-02", c.entrada.parametros["regreso.demanda"])];
    const filas = tablaOperacion(ida, cuantiles, base, "dimensionar", regreso);
    expect(filas[0]).toMatchObject({ despachos: c.salida.despachos, vehiculos: c.salida.vehiculos, conductores: c.salida.conductores });
    expect(() => tablaOperacion(ida, cuantiles, base, "dimensionar", [])).toThrow(/regreso/);
  });
});
