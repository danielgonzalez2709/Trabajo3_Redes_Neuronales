// Dimensionamiento de la operación de M1 (núcleo §5.4). Dos funciones, según `funcion` de operacion.json:
//   * `dimensionar` (DA-6): la real de Camila (src/m1_demanda/operacion.py, ecuaciones (1)–(5b)), con paridad contra Python
//     en tests/dimensionar_real.test.ts. Necesita los dos sentidos del corredor: el regreso va con el prefijo `regreso.`.
//   * `dimensionar_juguete`: réplica de scripts/generar_juguetes_app.py, para los archivos de juguete.
// Además: aplanar los parámetros de una ruta a `{ref: valor}`, elegir la demanda del cuantil y armar la tabla por día.
// Dominio puro.
import type { DiaPronostico, ParametrosOperacion, SalidaDimensionamiento } from "./contratos";

/** Se resta antes de `ceil` (y se suma antes de `floor`) para que el ruido de coma flotante no cambie el resultado, igual que en Python. */
const EPS = 1e-9;

/** ceil(x - EPS) sin el -0 que JavaScript devuelve para valores en (-1, 0]. */
const techo = (x: number): number => Math.ceil(x - EPS) + 0;

/** floor(x + EPS), como `_piso` de Python. */
const piso = (x: number): number => Math.floor(x + EPS) + 0;

/** Prefijo de los parámetros del sentido de regreso del corredor (convención del exportador de M1, CA-8). */
export const PREFIJO_REGRESO = "regreso.";

/** Días de la semana (ec. (5b)). */
const DIAS_SEMANA = 7;

/** Ruta del sentido contrario: «origen-destino» → «destino-origen» (los `ruta_id` de M1 son códigos DIVIPOLA). */
export function rutaRegreso(rutaId: string): string {
  const partes = rutaId.split("-");
  if (partes.length !== 2 || partes.some((x) => !/^\d+$/.test(x))) throw new Error(`ruta «${rutaId}»: se espera «origen-destino»`);
  return `${partes[1]}-${partes[0]}`;
}

/** Parámetros efectivos de UNA ruta: `{referencia: valor}` (ver `ParametrosOperacion` en contratos.ts). */
export type ParametrosEfectivos = Record<string, number>;

/** Resultado del juguete: el contrato más los pasos intermedios, siempre presentes. */
export interface ResultadoDimensionamiento extends SalidaDimensionamiento {
  pasos: Record<string, number>;
}

/** Aplana los parámetros de una ruta a `{referencia: valor}` (igual que `parametros_efectivos` de Python). Con `conRegreso`
 * (función real) agrega los del sentido contrario con el prefijo `regreso.`, como el exportador de M1. */
export function parametrosBase(p: ParametrosOperacion, rutaId: string, conRegreso = false): ParametrosEfectivos {
  if (!Object.hasOwn(p.por_ruta, rutaId) || !Object.hasOwn(p.composicion_clases, rutaId)) {
    throw new Error(`la ruta ${rutaId} no tiene parámetros por ruta ni composición por clase`);
  }
  const plano: ParametrosEfectivos = {};
  for (const [k, par] of Object.entries(p.globales)) plano[`globales.${k}`] = par.valor;
  for (const [k, par] of Object.entries(p.por_ruta[rutaId])) plano[`por_ruta.${k}`] = par.valor;
  for (const [clase, pars] of Object.entries(p.por_clase)) {
    for (const [k, par] of Object.entries(pars)) plano[`por_clase.${clase}.${k}`] = par.valor;
  }
  for (const [clase, par] of Object.entries(p.composicion_clases[rutaId])) plano[`composicion_clases.${clase}`] = par.valor;
  // El regreso (para la función real): lo que cambia entre sentidos. El ciclo y el recorrido son iguales en los dos.
  if (!conRegreso) return plano;
  const regreso = rutaRegreso(rutaId);
  if (!Object.hasOwn(p.por_ruta, regreso) || !Object.hasOwn(p.composicion_clases, regreso)) {
    throw new Error(`la ruta ${rutaId} no tiene su regreso ${regreso} en los parámetros`);
  }
  for (const k of ["fraccion_demanda_en_origen", "multiplicador_ocupacion"]) {
    if (Object.hasOwn(p.por_ruta[regreso], k)) plano[`${PREFIJO_REGRESO}por_ruta.${k}`] = p.por_ruta[regreso][k].valor;
  }
  for (const [clase, par] of Object.entries(p.composicion_clases[regreso])) {
    plano[`${PREFIJO_REGRESO}composicion_clases.${clase}`] = par.valor;
  }
  return plano;
}

const exigir = (p: ParametrosEfectivos, ref: string): number => {
  const v = Object.hasOwn(p, ref) ? p[ref] : undefined;
  if (typeof v !== "number" || !Number.isFinite(v)) throw new Error(`falta el parámetro «${ref}»`);
  return v;
};

/**
 * capacidad_media = Σ_clase composición · capacidad (clases en orden alfabético); asientos_utiles = capacidad_media ·
 * ocupación objetivo; despachos = ceil(demanda / asientos_utiles); viajes_efectivos = max(1, min(viajes por vehículo y día,
 * floor(horas de operación / tiempo de ciclo))); vehículos = ceil(despachos / viajes_efectivos); conductores =
 * ceil(vehículos · conductores por vehículo). Lanza error si un parámetro falta o está fuera de rango.
 */
export function dimensionarJuguete(demanda: number, p: ParametrosEfectivos): ResultadoDimensionamiento {
  const clases = Object.keys(p)
    .filter((k) => k.startsWith("composicion_clases."))
    .map((k) => k.slice("composicion_clases.".length))
    .sort();
  if (clases.length === 0) throw new Error("faltan las composiciones por clase");
  const ocupacion = exigir(p, "globales.ocupacion_objetivo");
  const viajes = exigir(p, "globales.viajes_por_vehiculo_dia");
  const porVehiculo = exigir(p, "globales.conductores_por_vehiculo");
  const horas = exigir(p, "globales.horas_operacion_dia");
  const ciclo = exigir(p, "por_ruta.tiempo_ciclo_h");
  if (!(ocupacion > 0 && viajes > 0 && porVehiculo > 0 && horas > 0 && ciclo > 0)) throw new Error("parámetros fuera de rango");
  if (!Number.isFinite(demanda) || demanda < 0) throw new Error("la demanda debe ser un número >= 0");
  let capacidadMedia = 0;
  for (const c of clases) capacidadMedia += exigir(p, `composicion_clases.${c}`) * exigir(p, `por_clase.${c}.capacidad_pasajeros`);
  if (!(capacidadMedia > 0)) throw new Error("la capacidad media debe ser positiva");
  const asientosUtiles = capacidadMedia * ocupacion;
  const despachos = Math.max(0, techo(demanda / asientosUtiles));
  const viajesEfectivos = Math.max(1, Math.min(Math.floor(viajes + EPS), Math.floor(horas / ciclo + EPS)));
  const vehiculos = techo(despachos / viajesEfectivos);
  const conductores = techo(vehiculos * porVehiculo);
  return {
    despachos,
    vehiculos,
    conductores,
    pasos: { capacidad_media: capacidadMedia, asientos_utiles: asientosUtiles, viajes_efectivos: viajesEfectivos },
  };
}

/** Demanda de un día para el cuantil elegido (`cuantil` debe ser uno de `cuantiles`; si no, error). */
export function demandaDelCuantil(dia: DiaPronostico, cuantiles: number[], cuantil: number): number {
  const i = cuantiles.indexOf(cuantil);
  if (i < 0) throw new Error(`el cuantil ${cuantil} no está entre los cuantiles del pronóstico`);
  return dia.q[i];
}

export interface FilaOperacion extends ResultadoDimensionamiento {
  fecha: string;
  demanda: number;
}

/** (1) cap_ef = Σ_c π(c) · cap(c), clases en orden alfabético; `prefijo` = "" (ida) o `regreso.`. */
function capacidadEfectiva(p: ParametrosEfectivos, prefijo: string): number {
  const marca = `${prefijo}composicion_clases.`;
  const clases = Object.keys(p)
    .filter((k) => k.startsWith(marca))
    .map((k) => k.slice(marca.length))
    .sort();
  if (clases.length === 0) throw new Error(`faltan las composiciones por clase${prefijo ? " del regreso" : ""}`);
  let cap = 0;
  for (const c of clases) cap += exigir(p, `${marca}${c}`) * exigir(p, `por_clase.${c}.capacidad_pasajeros`);
  if (!(cap > 0)) throw new Error("la capacidad efectiva debe ser positiva");
  return cap;
}

/** (2) desp = ⌈ f · D / (cap_ef · ρ_r) ⌉ con ρ_r = min(1, ρ · m_r). */
function despachosSentido(demanda: number, p: ParametrosEfectivos, prefijo: string): number {
  const f = exigir(p, `${prefijo}por_ruta.fraccion_demanda_en_origen`);
  const m = exigir(p, `${prefijo}por_ruta.multiplicador_ocupacion`);
  const rho = Math.min(1, exigir(p, "globales.ocupacion_objetivo") * m);
  if (!(rho > 0)) throw new Error("la ocupación objetivo debe ser positiva");
  return Math.max(0, techo((f * demanda) / (capacidadEfectiva(p, prefijo) * rho)));
}

/**
 * `dimensionar` real de M1 (Camila; src/m1_demanda/operacion.py), para la ruta elegida y su regreso el mismo día:
 *   (1) cap_ef = Σ π(c)·cap(c); (2) desp = ⌈ f·D / (cap_ef·min(1, ρ·m_r)) ⌉ en cada sentido; (3) v = H / T_ciclo;
 *   (4) veh = ⌈ max(desp, desp_regreso) / v ⌉; (5a) k = max(k_norma, ⌈ t / J_ef ⌉), P = 2·max(desp, desp_regreso),
 *   L = ⌊ J_ef / (t/k) ⌋, C_serv = ⌈ k·P / L ⌉; (5b) conductores = ⌈ C_serv / (1 − a) · 7 / (7 − s) ⌉ (nómina diaria).
 * Vehículos y conductores son del corredor (iguales para los dos sentidos). La demanda del regreso va en `regreso.demanda`.
 */
export function dimensionarReal(demanda: number, p: ParametrosEfectivos): ResultadoDimensionamiento {
  if (!Number.isFinite(demanda) || demanda < 0) throw new Error("la demanda debe ser un número >= 0");
  const demandaRegreso = exigir(p, `${PREFIJO_REGRESO}demanda`);
  if (demandaRegreso < 0) throw new Error("la demanda del regreso debe ser >= 0");
  const horas = exigir(p, "globales.horas_operacion_h");
  const ciclo = exigir(p, "por_ruta.tiempo_ciclo_h");
  const recorrido = exigir(p, "por_ruta.tiempo_recorrido_h");
  const jornada = exigir(p, "globales.jornada_efectiva_h");
  const umbral = exigir(p, "globales.umbral_segundo_conductor_h");
  const ausentismo = exigir(p, "globales.ausentismo");
  const descanso = Math.trunc(exigir(p, "globales.dias_descanso_semana"));
  if (!(horas > 0 && ciclo > 0 && recorrido > 0 && jornada > 0)) throw new Error("parámetros de tiempo fuera de rango");
  if (!(ausentismo >= 0 && ausentismo < 1) || !(descanso >= 0 && descanso < DIAS_SEMANA)) {
    throw new Error("ausentismo o días de descanso fuera de rango");
  }
  const capacidad = capacidadEfectiva(p, "");
  const despachos = despachosSentido(demanda, p, "");
  const despachosRegreso = despachosSentido(demandaRegreso, p, PREFIJO_REGRESO);
  const mayor = Math.max(despachos, despachosRegreso);
  const vueltas = horas / ciclo;
  const vehiculos = Math.max(0, techo(mayor / vueltas));
  const k = Math.max(recorrido > umbral ? 2 : 1, techo(recorrido / jornada));
  const piernasPorConductor = piso(jornada / (recorrido / k));
  const conductoresServicio = Math.max(0, techo((k * 2 * mayor) / piernasPorConductor));
  const conductores = Math.max(0, techo((conductoresServicio / (1 - ausentismo)) * (DIAS_SEMANA / (DIAS_SEMANA - descanso))));
  return {
    despachos,
    vehiculos,
    conductores,
    pasos: {
      despachos_regreso: despachosRegreso,
      vueltas,
      capacidad_efectiva: capacidad,
      fraccion_origen: exigir(p, "por_ruta.fraccion_demanda_en_origen"),
      conductores_servicio: conductoresServicio,
    },
  };
}

/** La función que declara `operacion.json` (`funcion`). */
export function dimensionarSegun(funcion: string, demanda: number, p: ParametrosEfectivos): ResultadoDimensionamiento {
  if (funcion === "dimensionar") return dimensionarReal(demanda, p);
  if (funcion === "dimensionar_juguete") return dimensionarJuguete(demanda, p);
  throw new Error(`función de dimensionamiento desconocida: «${funcion}»`);
}

/**
 * Tabla por día: demanda del cuantil elegido (`globales.cuantil`) y lo que requiere la operación según `funcion`. Con la
 * función real, `diasRegreso` (el pronóstico del sentido contrario) da la demanda del regreso de cada día, al mismo cuantil.
 */
export function tablaOperacion(
  dias: DiaPronostico[],
  cuantiles: number[],
  params: ParametrosEfectivos,
  funcion = "dimensionar_juguete",
  diasRegreso: DiaPronostico[] = [],
): FilaOperacion[] {
  const cuantil = exigir(params, "globales.cuantil");
  const regresoPorFecha = new Map(diasRegreso.map((d) => [d.fecha, d]));
  return dias.map((d) => {
    const demanda = demandaDelCuantil(d, cuantiles, cuantil);
    let p = params;
    if (funcion === "dimensionar") {
      const r = regresoPorFecha.get(d.fecha);
      if (r === undefined) throw new Error(`falta el pronóstico del regreso para el ${d.fecha}`);
      p = { ...params, [`${PREFIJO_REGRESO}demanda`]: demandaDelCuantil(r, cuantiles, cuantil) };
    }
    return { fecha: d.fecha, demanda, ...dimensionarSegun(funcion, demanda, p) };
  });
}
