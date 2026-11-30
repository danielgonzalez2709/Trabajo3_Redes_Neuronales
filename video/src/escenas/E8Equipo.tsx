// Escena 8 (2:15–2:25): los cinco a cámara (T7) con sus nombres; Daniel cierra con «Pruébala».
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Toma } from "../componentes/Toma";
import { COLOR, FUENTE } from "../tema";

export const E8Equipo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo }}>
      <Toma
        name="T7 · el equipo"
        premountFor={fps}
        archivo=""
        toma="T7"
        quien="Los cinco"
        texto="Todos: «Somos Daniel, Camila, Andrés, José y Juan José, de la Universidad Nacional.» Daniel: «Pruébala.»"
        inicio={0}
        compacto={false}
        silenciar={false}
        style={{ position: "absolute", inset: 0, borderRadius: 0, paddingBottom: 300 }}
      />
      <div
        style={{
          position: "absolute",
          left: 140,
          right: 140,
          bottom: 110,
          display: "flex",
          justifyContent: "space-between",
          padding: "26px 40px",
          borderRadius: 24,
          background: "rgba(15, 16, 20, 0.9)",
          fontFamily: FUENTE,
          fontSize: 52,
          fontWeight: 700,
          color: COLOR.crema,
          opacity: interpolate(frame, [1 * fps, 1.8 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
        }}
      >
        <span>Daniel</span>
        <span>Camila</span>
        <span>Andrés</span>
        <span>José</span>
        <span>Juan José</span>
      </div>
    </AbsoluteFill>
  );
};
