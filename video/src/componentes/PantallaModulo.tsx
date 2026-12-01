// Disposición común de las escenas 4 a 6: rótulo del módulo a la izquierda y la grabación de su página a la derecha,
// con quien lo presenta en un recuadro (a cámara o voz en off). Cada escena pasa sus tomas como hijos.
import type React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLOR } from "../tema";
import { Dispositivo } from "./Dispositivo";
import { Rotulo } from "./Rotulo";

type Props = {
  readonly titulo: string;
  readonly apoyo: string;
  readonly ruta: string;
  /** La grabación de pantalla (una <Toma>). */
  readonly pantalla: React.ReactNode;
  /** Quien presenta (una <Toma> pequeña). */
  readonly presentador: React.ReactNode;
};

export const PantallaModulo: React.FC<Props> = ({ titulo, apoyo, ruta, pantalla, presentador }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <Rotulo
        name="Rótulo del módulo"
        premountFor={fps}
        titulo={titulo}
        apoyo={apoyo}
        acento={COLOR.cobaltoClaro}
        style={{
          left: 140,
          top: 150,
          width: 520,
          opacity: interpolate(frame, [0, 0.7 * fps], [0, 1], { extrapolateRight: "clamp" }),
        }}
      />
      <Dispositivo
        name="Navegador"
        premountFor={fps}
        direccion={`trabajo3-redes-neuronales.vercel.app/${ruta}`}
        style={{
          left: 700,
          top: 110,
          width: 1100,
          height: 640,
          translate: interpolate(frame, [0, 0.9 * fps], ["80px 0px", "0px 0px"], { extrapolateRight: "clamp" }),
          opacity: interpolate(frame, [0, 0.6 * fps], [0, 1], { extrapolateRight: "clamp" }),
        }}
      >
        {pantalla}
      </Dispositivo>
      {presentador}
    </>
  );
};
