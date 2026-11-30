// Escena 4 (0:35–1:05): módulo de demanda y operación (P2). Andrés presenta el pronóstico; cierra Camila con la operación.
import { AbsoluteFill, useVideoConfig } from "remotion";
import { PantallaModulo } from "../componentes/PantallaModulo";
import { Toma } from "../componentes/Toma";
import { COLOR } from "../tema";

export const E4Demanda: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo }}>
      <PantallaModulo
        titulo="Demanda y operación"
        apoyo="Pronóstico a 30 días por ruta, con su banda, y la flota que hace falta."
        ruta="demanda"
        pantalla={
          <Toma
            name="P2 · pantalla de demanda"
            premountFor={fps}
            archivo=""
            toma="P2"
            quien="Camila (pantalla)"
            texto="Se elige una ruta; aparece el pronóstico a 30 días con su banda; se mueven el cuantil y otro parámetro y cambian despachos, vehículos y conductores."
            inicio={0}
            compacto={false}
            silenciar
            style={{ position: "absolute", inset: 0, borderRadius: 0, border: "none" }}
          />
        }
        presentador={
          <>
            <Toma
              name="T3 · Andrés (pronóstico)"
              durationInFrames={15 * fps}
              premountFor={fps}
              archivo=""
              toma="T3"
              quien="Andrés"
              texto="«Elige una ruta y mira cuántos pasajeros se esperan en los próximos 30 días, con su banda de incertidumbre.»"
              inicio={0}
              compacto
              silenciar={false}
              style={{ position: "absolute", left: 140, top: 800, width: 1640, height: 170 }}
            />
            <Toma
              name="T4 · Camila (operación)"
              from={15 * fps}
              premountFor={fps}
              archivo=""
              toma="T4"
              quien="Camila"
              texto="«¿Prefieres no dejar a nadie en la terminal? Sube el cuantil y mira cuánta flota y cuántos conductores harían falta.»"
              inicio={0}
              compacto
              silenciar={false}
              style={{ position: "absolute", left: 140, top: 800, width: 1640, height: 170 }}
            />
          </>
        }
      />
    </AbsoluteFill>
  );
};
