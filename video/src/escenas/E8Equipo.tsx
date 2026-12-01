// Escena 8 (2:15–2:25): el equipo, animado (sin toma grupal: el equipo decidió no grabarla). Cada integrante con lo que hizo;
// cada uno ya aparece a cámara en sus propias escenas.
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLOR, FUENTE } from "../tema";

const EQUIPO = [
  { nombre: "Daniel", papel: "Datos de demanda, app e integración" },
  { nombre: "Camila", papel: "Operación: flota y conductores" },
  { nombre: "Andrés", papel: "Redes para pronosticar la demanda" },
  { nombre: "José", papel: "Conducción distractiva" },
  { nombre: "Juan José", papel: "Recomendación de destinos" },
];

export const E8Equipo: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const entra = (desde: number) =>
    interpolate(frame, [desde * fps, (desde + 0.6) * fps], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    });
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo, fontFamily: FUENTE, color: COLOR.crema }}>
      <div style={{ position: "absolute", top: 150, width: "100%", textAlign: "center", opacity: entra(0.2) }}>
        <div style={{ fontSize: 84, fontWeight: 800, letterSpacing: -1 }}>El equipo</div>
        <div style={{ fontSize: 36, marginTop: 14, color: COLOR.cremaSuave }}>
          Universidad Nacional de Colombia · Facultad de Minas
        </div>
      </div>
      <div style={{ position: "absolute", left: 140, right: 140, top: 430, display: "flex", gap: 28 }}>
        {EQUIPO.map((p, i) => {
          const o = entra(1 + i * 0.45);
          return (
            <div
              key={p.nombre}
              style={{
                flex: 1,
                padding: "34px 28px",
                borderRadius: 24,
                background: COLOR.fondoTarjeta,
                border: `2px solid ${COLOR.borde}`,
                opacity: o,
                translate: `0px ${interpolate(o, [0, 1], [50, 0])}px`,
              }}
            >
              <div style={{ fontSize: 50, fontWeight: 800, color: COLOR.cobaltoClaro }}>{p.nombre}</div>
              <div style={{ fontSize: 30, marginTop: 14, lineHeight: 1.3, color: COLOR.cremaSuave }}>{p.papel}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
