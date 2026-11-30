// Escena 3 (0:25–0:35): la página de inicio de la app (P1) dentro del navegador; voz en off de Daniel (T2).
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Dispositivo } from "../componentes/Dispositivo";
import { Toma } from "../componentes/Toma";
import { COLOR, FUENTE } from "../tema";

export const E3App: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo, fontFamily: FUENTE }}>
      <div
        style={{
          position: "absolute",
          top: 100,
          width: "100%",
          textAlign: "center",
          fontSize: 84,
          fontWeight: 800,
          letterSpacing: -1,
          color: COLOR.crema,
          opacity: interpolate(frame, [0, 0.6 * fps], [0, 1], { extrapolateRight: "clamp" }),
        }}
      >
        Tres retos, una sola aplicación
      </div>
      <Dispositivo
        name="Navegador"
        premountFor={fps}
        direccion="trabajo3-redes-neuronales.vercel.app"
        style={{
          left: 300,
          top: 250,
          width: 1320,
          height: 730,
          scale: interpolate(frame, [0, 10 * fps], [0.97, 1.02], { extrapolateRight: "clamp" }),
        }}
      >
        <Toma
          name="P1 · pantalla de inicio"
          premountFor={fps}
          archivo=""
          toma="P1 + T2"
          quien="Daniel (pantalla y voz en off)"
          texto="Inicio con las tres tarjetas; el cursor pasa por cada una. Voz: «Los tres retos caben en una sola aplicación. Corre en tu navegador. Te la mostramos.»"
          inicio={0}
          compacto={false}
          silenciar
          style={{ position: "absolute", inset: 0, borderRadius: 0, border: "none" }}
        />
      </Dispositivo>
    </AbsoluteFill>
  );
};
