// Rótulo de escena: un título grande y una línea de apoyo, alineados a la izquierda dentro del margen seguro.
import type React from "react";
import { Interactive, type InteractivitySchema } from "remotion";
import { COLOR, FUENTE } from "../tema";

type RotuloProps = {
  readonly titulo: string;
  readonly apoyo: string;
  readonly acento: string;
  readonly style?: React.CSSProperties;
};

const RotuloInner: React.FC<RotuloProps> = ({ titulo, apoyo, acento, style }) => (
  <div style={{ position: "absolute", fontFamily: FUENTE, color: COLOR.crema, ...style }}>
    <div style={{ width: 90, height: 10, borderRadius: 5, background: acento, marginBottom: 26 }} />
    <div style={{ fontSize: Math.max(...titulo.split(/\s+/).map((p) => p.length)) > 11 ? 68 : 96, fontWeight: 800, lineHeight: 1.02, letterSpacing: -2 }}>{titulo}</div>
    <div style={{ fontSize: 44, lineHeight: 1.3, marginTop: 22, color: COLOR.cremaSuave, maxWidth: 560 }}>{apoyo}</div>
  </div>
);

const schema = {
  titulo: { type: "text-content", default: "Título", description: "Título" },
  apoyo: { type: "text-content", default: "", description: "Línea de apoyo" },
  acento: { type: "color", default: "#8f9cff", description: "Color de la barra" },
} as const satisfies InteractivitySchema;

export const Rotulo = Interactive.withSchema({
  Component: RotuloInner,
  componentName: "<Rotulo>",
  schema,
  wrapInSequence: true,
});
