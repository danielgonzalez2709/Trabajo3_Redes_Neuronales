// Marco de navegador para las grabaciones de pantalla de la app (escenas 3 a 6). El contenido va por `children`.
import type React from "react";
import { Interactive, type InteractivitySchema } from "remotion";
import { COLOR, FUENTE } from "../tema";

type DispositivoProps = {
  /** Texto de la barra de direcciones. */
  readonly direccion: string;
  readonly children?: React.ReactNode;
  readonly style?: React.CSSProperties;
};

const DispositivoInner: React.FC<DispositivoProps> = ({ direccion, children, style }) => (
  <div
    style={{
      position: "absolute",
      display: "flex",
      flexDirection: "column",
      overflow: "hidden",
      borderRadius: 26,
      background: "#25262d",
      border: `2px solid ${COLOR.borde}`,
      boxShadow: "0 40px 120px rgba(0, 0, 0, 0.55)",
      ...style,
    }}
  >
    <div style={{ display: "flex", alignItems: "center", gap: 14, height: 64, padding: "0 26px", flexShrink: 0 }}>
      <span style={{ width: 16, height: 16, borderRadius: 8, background: "#ff5f57" }} />
      <span style={{ width: 16, height: 16, borderRadius: 8, background: "#febc2e" }} />
      <span style={{ width: 16, height: 16, borderRadius: 8, background: "#28c840" }} />
      <span
        style={{
          marginLeft: 24,
          flex: 1,
          padding: "8px 22px",
          borderRadius: 12,
          background: "#16171c",
          color: COLOR.cremaSuave,
          fontFamily: FUENTE,
          fontSize: 24,
        }}
      >
        {direccion}
      </span>
    </div>
    <div style={{ position: "relative", flex: 1 }}>{children}</div>
  </div>
);

const schema = {
  direccion: { type: "string", default: "trabajo3-redes-neuronales.vercel.app", description: "Barra de direcciones" },
} as const satisfies InteractivitySchema;

export const Dispositivo = Interactive.withSchema({
  Component: DispositivoInner,
  componentName: "<Dispositivo>",
  schema,
  wrapInSequence: true,
});
