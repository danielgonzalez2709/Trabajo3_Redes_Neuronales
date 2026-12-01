// Escena 2 (0:10–0:25): Daniel a cámara (T1) y, encima, una tarjeta por reto. Cada tarjeta entra cuando Daniel nombra su
// reto (tiempos de la transcripción de t1-daniel.mp4, que empieza con 0,8 s de cuadro fijo).
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Toma } from "../componentes/Toma";
import { COLOR, FUENTE } from "../tema";

export const E2Retos: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo }}>
      <Toma
        name="T1 · Daniel a cámara"
        premountFor={fps}
        archivo="t1-daniel.mp4"
        toma="T1"
        quien="Daniel"
        texto="«Una empresa de transporte de pasajeros tiene tres retos. Saber cuántas personas viajarán y con qué flota atenderlas. Detectar conductores distraídos. Y ofrecer a sus clientes destinos que les gusten.»"
        inicio={0}
        compacto={false}
        silenciar={false}
        style={{ position: "absolute", inset: 0, borderRadius: 0 }}
      />
      <div style={{ position: "absolute", left: 140, right: 140, bottom: 56, display: "flex", gap: 36, fontFamily: FUENTE }}>
        <Tarjeta
          titulo="Demanda"
          linea="¿Cuántos viajan y con qué flota?"
          style={{
            opacity: interpolate(frame, [4.6 * fps, 5.2 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
            translate: interpolate(frame, [4.6 * fps, 5.4 * fps], ["0px 60px", "0px 0px"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            }),
          }}
        />
        <Tarjeta
          titulo="Seguridad"
          linea="¿El conductor va distraído?"
          style={{
            opacity: interpolate(frame, [8.2 * fps, 8.8 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
            translate: interpolate(frame, [8.2 * fps, 9 * fps], ["0px 60px", "0px 0px"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            }),
          }}
        />
        <Tarjeta
          titulo="Destinos"
          linea="¿Qué le gustará a cada cliente?"
          style={{
            opacity: interpolate(frame, [10.2 * fps, 10.8 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
            translate: interpolate(frame, [10.2 * fps, 11 * fps], ["0px 60px", "0px 0px"], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            }),
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

const Tarjeta: React.FC<{ titulo: string; linea: string; style: React.CSSProperties }> = ({ titulo, linea, style }) => (
  <div
    style={{
      flex: 1,
      padding: "20px 30px",
      borderRadius: 24,
      background: "rgba(15, 16, 20, 0.9)",
      border: `2px solid ${COLOR.borde}`,
      color: COLOR.crema,
      ...style,
    }}
  >
    <div style={{ fontSize: 50, fontWeight: 800, color: COLOR.cobaltoClaro }}>{titulo}</div>
    <div style={{ fontSize: 30, marginTop: 4, color: COLOR.cremaSuave }}>{linea}</div>
  </div>
);
