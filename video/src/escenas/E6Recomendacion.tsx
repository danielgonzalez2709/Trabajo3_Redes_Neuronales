// Escena 6 (1:30–1:55): módulo de recomendación de destinos (P4), presentado por Juan José (T6).
import { AbsoluteFill, useVideoConfig } from "remotion";
import { PantallaModulo } from "../componentes/PantallaModulo";
import { Toma } from "../componentes/Toma";
import { COLOR } from "../tema";

export const E6Recomendacion: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo }}>
      <PantallaModulo
        titulo="Recomendación de destinos"
        apoyo="Un usuario con historial o un cliente nuevo que marca lo que le gusta."
        ruta="recomendacion"
        pantalla={
          <Toma
            name="P4 · pantalla de recomendación"
            premountFor={fps}
            archivo="p4-recomendacion.mp4"
            toma="P4"
            quien="Juan José (pantalla)"
            texto="Se busca un usuario existente y se ven su historial y su top-K; luego perfil nuevo: se marcan preferencias y aparece la lista."
            inicio={0}
            compacto={false}
            silenciar
            style={{ position: "absolute", inset: 0, borderRadius: 0, border: "none" }}
          />
        }
        presentador={
          <Toma
            name="T6 · Juan José"
            from={Math.round(1.5 * fps)}
            durationInFrames={Math.round(10.5 * fps)}
            premountFor={fps}
            archivo="t6-juanjose.mp4"
            toma="T6"
            quien="Juan José"
            texto="«Elige un usuario y mira su historial y los destinos que le recomendamos. ¿Un cliente nuevo? Marca lo que le gusta y su lista aparece al instante.»"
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
