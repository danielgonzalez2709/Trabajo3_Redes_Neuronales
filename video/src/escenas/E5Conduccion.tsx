// Escena 5 (1:05–1:30): módulo de conducción distractiva (P3), presentado por José (T5).
import { AbsoluteFill, useVideoConfig } from "remotion";
import { PantallaModulo } from "../componentes/PantallaModulo";
import { Toma } from "../componentes/Toma";
import { COLOR } from "../tema";

export const E5Conduccion: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo }}>
      <PantallaModulo
        titulo="Conducción distractiva"
        apoyo="Una foto de la cabina, la clase, la alerta y dónde miró la red."
        ruta="conduccion"
        pantalla={
          <Toma
            name="P3 · pantalla de conducción"
            premountFor={fps}
            archivo="p3-conduccion.mp4"
            toma="P3"
            quien="José (pantalla)"
            texto="Se elige una imagen de ejemplo y se sube otra; aparecen la clase, las probabilidades, la alerta y el mapa; se mueve el umbral."
            inicio={0}
            compacto={false}
            silenciar
            style={{ position: "absolute", inset: 0, borderRadius: 0, border: "none" }}
          />
        }
        presentador={
          <Toma
            name="T5 · José"
            from={fps}
            durationInFrames={Math.round(16.4 * fps)}
            premountFor={fps}
            archivo="t5-jose.mp4"
            toma="T5"
            quien="José"
            texto="«Sube una foto de la cabina. El modelo dice qué está haciendo el conductor y qué tan seguro está. En fotos que nunca vio, acierta cerca de 73 de cada 100. Tú eliges el umbral, y el mapa te muestra dónde miró la red.»"
            inicio={0}
            compacto
            silenciar={false}
            style={{ position: "absolute", left: 140, top: 720, width: 520, height: 292, borderRadius: 24, overflow: "hidden" }}
          />
        }
      />
    </AbsoluteFill>
  );
};
