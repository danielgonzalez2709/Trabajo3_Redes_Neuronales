// Lugar de una toma grabada (clip a cámara o grabación de pantalla). Si `archivo` está vacío muestra un aviso con la toma
// del guion, quién la graba y qué dice, para que el corte se pueda revisar antes de tener los clips. Cuando exista el
// archivo en public/clips/, se escribe su nombre en `archivo` (desde el Studio o en la escena) y se reproduce.
import { Video } from "@remotion/media";
import type React from "react";
import { Interactive, staticFile, useVideoConfig, type InteractivitySchema } from "remotion";
import { COLOR, FUENTE } from "../tema";

type TomaProps = {
  /** Nombre del archivo en public/clips/ (vacío = aún no grabada). */
  readonly archivo: string;
  /** Id de la toma en el guion (T1, P2…). */
  readonly toma: string;
  readonly quien: string;
  /** Lo que se dice o se ve en la toma (del guion). */
  readonly texto: string;
  /** Segundos del inicio del archivo que se saltan. */
  readonly inicio: number;
  readonly silenciar: boolean;
  /** Aviso de una sola línea de rótulo y letra más pequeña, para los recuadros pequeños. */
  readonly compacto: boolean;
  readonly style?: React.CSSProperties;
};

const TomaInner: React.FC<TomaProps> = ({ archivo, toma, quien, texto, inicio, silenciar, compacto, style }) => {
  const { fps } = useVideoConfig();
  if (archivo !== "") {
    return (
      <Video
        src={staticFile(`clips/${archivo}`)}
        trimBefore={Math.round(inicio * fps)}
        muted={silenciar}
        objectFit="cover"
        style={{ width: "100%", height: "100%", ...style }}
      />
    );
  }
  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        gap: compacto ? 8 : 28,
        padding: compacto ? "18px 30px" : "60px 72px",
        overflow: "hidden",
        background: `repeating-linear-gradient(135deg, ${COLOR.fondoTarjeta} 0 28px, #16171c 28px 56px)`,
        border: `3px dashed ${COLOR.aviso}`,
        borderRadius: 28,
        fontFamily: FUENTE,
        color: COLOR.crema,
        ...style,
      }}
    >
      <div style={{ fontSize: compacto ? 24 : 34, fontWeight: 700, color: COLOR.aviso, letterSpacing: 1 }}>
        TOMA {toma} · {quien} · falta grabar
      </div>
      <div style={{ fontSize: compacto ? 32 : 46, lineHeight: 1.3, fontWeight: 500 }}>{texto}</div>
      {!compacto && <div style={{ fontSize: 28, color: COLOR.cremaSuave }}>Archivo esperado en public/clips/ (ver video/guion.md)</div>}
    </div>
  );
};

const schema = {
  archivo: { type: "string", default: "", description: "Archivo en public/clips/ (vacío = sin grabar)" },
  toma: { type: "string", default: "T1", description: "Toma del guion" },
  quien: { type: "string", default: "", description: "Quién aparece o habla" },
  texto: { type: "text-content", default: "", description: "Qué se dice o se ve" },
  inicio: { type: "number", default: 0, min: 0, max: 120, step: 0.1, hiddenFromList: false, description: "Segundos que se saltan del archivo" },
  silenciar: { type: "boolean", default: false, description: "Sin sonido (voz en off encima)" },
  compacto: { type: "boolean", default: false, description: "Aviso compacto (recuadros pequeños)" },
} as const satisfies InteractivitySchema;

export const Toma = Interactive.withSchema({
  Component: TomaInner,
  componentName: "<Toma>",
  schema,
  wrapInSequence: true,
});
