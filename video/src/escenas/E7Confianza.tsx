// Escena 7 (1:55–2:15): «¿Por qué confiar?». Las reglas de la comparación justa y, como ejemplo con datos reales, las cajas
// del NDCG@5 de las 30 semillas de M3 (public/datos/semillas_m3.json, generado con `npm run datos` desde results/). Sin
// anunciar un ganador: se muestra cuánto varía cada modelo.
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Toma } from "../componentes/Toma";
import datos from "../../public/datos/semillas_m3.json";
import { COLOR, FUENTE } from "../tema";

const NOMBRES: Record<string, string> = {
  red: "Red de dos torres",
  mf_als: "Factorización (ALS)",
  popularidad: "Popularidad",
  aleatorio: "Aleatorio",
};

function cuantil(ordenados: number[], q: number): number {
  const pos = (ordenados.length - 1) * q;
  const i = Math.floor(pos);
  const resto = pos - i;
  return i + 1 < ordenados.length ? ordenados[i] + resto * (ordenados[i + 1] - ordenados[i]) : ordenados[i];
}

const CAJAS = Object.entries(datos.modelos).map(([modelo, valores]) => {
  const v = [...valores].sort((a, b) => a - b);
  return { modelo, n: v.length, min: v[0], q1: cuantil(v, 0.25), mediana: cuantil(v, 0.5), q3: cuantil(v, 0.75), max: v[v.length - 1] };
});
const N_SEMILLAS = Math.min(...CAJAS.map((c) => c.n));
// Tope del eje: el máximo redondeado hacia arriba a un múltiplo de 0,003 (marcas en tercios con 3 decimales exactos).
const TOPE = Math.ceil(Math.max(...CAJAS.map((c) => c.max)) / 0.003) * 0.003;
const MARCAS = [0, TOPE / 3, (2 * TOPE) / 3, TOPE];
const decimal = (x: number) => x.toFixed(3).replace(".", ",");

export const E7Confianza: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sube = (desde: number) =>
    interpolate(frame, [desde * fps, (desde + 0.7) * fps], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    });
  const ancho = 1000;
  const x = (v: number) => (v / TOPE) * ancho;
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo, fontFamily: FUENTE, color: COLOR.crema }}>
      <div style={{ position: "absolute", left: 140, top: 110, fontSize: 110, fontWeight: 800, letterSpacing: -3, opacity: sube(0) }}>
        ¿Por qué confiar?
      </div>
      <div style={{ position: "absolute", left: 140, top: 270, display: "flex", gap: 24, opacity: sube(3) }}>
        {["Mismos datos", "Mismo presupuesto de búsqueda", `${N_SEMILLAS} semillas por modelo`].map((t) => (
          <span
            key={t}
            style={{ fontSize: 40, padding: "14px 28px", borderRadius: 40, border: `2px solid ${COLOR.cobaltoClaro}`, color: COLOR.crema }}
          >
            {t}
          </span>
        ))}
      </div>
      <div style={{ position: "absolute", left: 140, top: 390, opacity: sube(8) }}>
        <div style={{ fontSize: 34, color: COLOR.cremaSuave, marginBottom: 18 }}>
          Ejemplo real · Recomendación de destinos · NDCG@5 en prueba, una caja por modelo
        </div>
        {CAJAS.map((c, i) => (
          <div key={c.modelo} style={{ display: "flex", alignItems: "center", height: 74 }}>
            <div style={{ width: 460, fontSize: 40, fontWeight: c.modelo === "red" ? 800 : 500 }}>{NOMBRES[c.modelo] ?? c.modelo}</div>
            <svg width={ancho + 40} height={60} style={{ overflow: "visible" }}>
              <g opacity={sube(8.6 + i * 0.5)}>
                <line x1={x(c.min)} x2={x(c.max)} y1={30} y2={30} stroke={COLOR.cremaSuave} strokeWidth={4} />
                <rect
                  x={x(c.q1)}
                  y={10}
                  width={Math.max(x(c.q3) - x(c.q1), 4)}
                  height={40}
                  rx={8}
                  fill={c.modelo === "red" ? COLOR.cobalto : "#3a3b44"}
                  stroke={COLOR.crema}
                  strokeWidth={2}
                />
                <line x1={x(c.mediana)} x2={x(c.mediana)} y1={8} y2={52} stroke={COLOR.crema} strokeWidth={6} />
              </g>
            </svg>
          </div>
        ))}
        <div style={{ position: "relative", marginLeft: 460, width: ancho, height: 40, fontSize: 30, color: COLOR.cremaSuave, opacity: sube(8.6) }}>
          {MARCAS.map((m) => (
            <span key={m} style={{ position: "absolute", left: x(m), translate: "-50% 0px" }}>
              {decimal(m)}
            </span>
          ))}
        </div>
      </div>
      <Toma
        name="T4 · Camila (voz y cámara)"
        durationInFrames={Math.round(7.8 * fps)}
        premountFor={fps}
        archivo="t4-camila-e7.mp4"
        toma="T4"
        quien="Camila"
        texto="«No te prometemos magia. Cada red compite contra un modelo de referencia, con los mismos datos y el mismo presupuesto.»"
        inicio={0}
        compacto
        silenciar={false}
        style={{ position: "absolute", left: 1420, top: 800, width: 400, height: 225, borderRadius: 24, overflow: "hidden" }}
      />
      <Toma
        name="T3 · Andrés (voz y cámara)"
        from={Math.round(8.2 * fps)}
        durationInFrames={11 * fps}
        premountFor={fps}
        archivo="t3-andres-e7.mp4"
        toma="T3"
        quien="Andrés"
        texto="«Repetimos cada entrenamiento con 30 semillas. Y te contamos qué ganó y qué no: en las fotos de cabina ganó la red; en los destinos, nada superó al azar.»"
        inicio={0}
        compacto
        silenciar={false}
        style={{ position: "absolute", left: 1420, top: 800, width: 400, height: 225, borderRadius: 24, overflow: "hidden" }}
      />
    </AbsoluteFill>
  );
};
