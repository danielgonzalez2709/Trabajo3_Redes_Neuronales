// Escena 1 (0:00–0:10): la pregunta aparece letra por letra y un bus recorre una ruta. Solo música.
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLOR, FUENTE } from "../tema";

const PREGUNTA = "¿Cuántos viajarán mañana?";
// Ruta estilizada (no es un mapa real): de izquierda a derecha con dos curvas suaves.
const RUTA = "M 220 760 C 520 640, 700 900, 980 780 S 1460 620, 1700 720";

export const E1Gancho: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const letras = Math.round(
    interpolate(frame, [0.5 * fps, 3.2 * fps], [0, PREGUNTA.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
  );
  const avance = interpolate(frame, [4 * fps, 9 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.45, 0, 0.2, 1),
  });
  const cursorVisible = letras < PREGUNTA.length && frame % fps < fps / 2;
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo, fontFamily: FUENTE }}>
      <div
        style={{
          position: "absolute",
          top: 300,
          width: "100%",
          textAlign: "center",
          fontSize: 132,
          fontWeight: 800,
          letterSpacing: -3,
          color: COLOR.crema,
        }}
      >
        {PREGUNTA.slice(0, letras)}
        <span style={{ opacity: cursorVisible ? 1 : 0, color: COLOR.cobaltoClaro }}>|</span>
      </div>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <path d={RUTA} fill="none" stroke={COLOR.borde} strokeWidth={10} strokeLinecap="round" strokeDasharray="2 26" />
        <path
          d={RUTA}
          fill="none"
          stroke={COLOR.cobaltoClaro}
          strokeWidth={10}
          strokeLinecap="round"
          pathLength={1}
          strokeDasharray="1 1"
          strokeDashoffset={1 - avance}
        />
        <circle cx={220} cy={760} r={18} fill={COLOR.crema} />
        <circle cx={1700} cy={720} r={18} fill={COLOR.crema} opacity={interpolate(avance, [0.9, 1], [0.3, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </svg>
      <Bus avance={avance} />
    </AbsoluteFill>
  );
};

// El bus sigue la ruta: su posición sale de la propia curva SVG (getPointAtLength).
const Bus: React.FC<{ avance: number }> = ({ avance }) => {
  const punto = puntoEnRuta(avance);
  return (
    <div
      style={{
        position: "absolute",
        left: punto.x - 44,
        top: punto.y - 64,
        width: 88,
        height: 52,
        borderRadius: 14,
        background: COLOR.cobalto,
        border: `4px solid ${COLOR.crema}`,
        opacity: avance > 0 ? 1 : 0,
      }}
    />
  );
};

let medida: SVGPathElement | null = null;
function puntoEnRuta(t: number): { x: number; y: number } {
  if (typeof document === "undefined") return { x: 220, y: 760 };
  if (medida === null) {
    medida = document.createElementNS("http://www.w3.org/2000/svg", "path");
    medida.setAttribute("d", RUTA);
  }
  const p = medida.getPointAtLength(t * medida.getTotalLength());
  return { x: p.x, y: p.y };
}
