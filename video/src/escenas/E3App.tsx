// Escena 3 (0:25–0:35): la página de inicio de la app (P1) dentro del navegador; voz en off de Daniel (T2).
import { Audio } from "@remotion/media";
import { AbsoluteFill, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Dispositivo } from "../componentes/Dispositivo";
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
        {/* P1: captura de la página de inicio (public/clips/p1-inicio.jpg); si se graba la pantalla, va aquí como <Toma>. */}
        <Img
          src={staticFile("clips/p1-inicio.jpg")}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            objectPosition: "top center",
            scale: interpolate(frame, [0, 10 * fps], [1, 1.06], { extrapolateRight: "clamp" }),
          }}
        />
      </Dispositivo>
      {/* T2: voz en off de Daniel. */}
      <Sequence from={Math.round(0.8 * fps)} layout="none">
        <Audio src={staticFile("clips/t2-daniel.m4a")} />
      </Sequence>
    </AbsoluteFill>
  );
};
