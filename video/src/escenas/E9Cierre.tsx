// Escena 9 (2:25–2:30): URL de la app con su QR, enlaces al reporte y al repositorio. El QR se calcula aquí (paquete
// `qrcode`) a partir de la URL, así siempre coincide con ella.
import QRCode from "qrcode";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLOR, ENLACES, FUENTE } from "../tema";

const QR = QRCode.create(ENLACES.app, { errorCorrectionLevel: "M" }).modules;
const sinProtocolo = (u: string) => u.replace(/^https:\/\//, "").replace(/\/$/, "");

export const E9Cierre: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const lado = 420;
  const celda = lado / (QR.size + 8);
  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLOR.fondo,
        fontFamily: FUENTE,
        color: COLOR.crema,
        opacity: interpolate(frame, [0, 0.5 * fps], [0, 1], { extrapolateRight: "clamp" }),
      }}
    >
      <div style={{ position: "absolute", left: 140, top: 200, width: 1140 }}>
        <div style={{ fontSize: 50, color: COLOR.cremaSuave }}>Pruébala en</div>
        <div style={{ fontSize: 60, fontWeight: 800, color: COLOR.cobaltoClaro, letterSpacing: -1, marginTop: 10, whiteSpace: "nowrap" }}>
          {sinProtocolo(ENLACES.app)}
        </div>
        <div style={{ fontSize: 36, lineHeight: 1.6, marginTop: 60, whiteSpace: "nowrap" }}>
          <div>Reporte: {sinProtocolo(ENLACES.reporte)}</div>
          <div>Código: {sinProtocolo(ENLACES.repositorio)}</div>
        </div>
        <div style={{ fontSize: 40, marginTop: 70, color: COLOR.cremaSuave }}>UNAL · Redes neuronales · 2026-02</div>
      </div>
      <svg
        width={lado}
        height={lado}
        viewBox={`0 0 ${lado} ${lado}`}
        style={{ position: "absolute", right: 160, top: 300, borderRadius: 24, background: COLOR.crema }}
      >
        {Array.from({ length: QR.size * QR.size }, (_, k) =>
          QR.data[k] ? (
            <rect
              key={k}
              x={(4 + (k % QR.size)) * celda}
              y={(4 + Math.floor(k / QR.size)) * celda}
              width={celda + 0.5}
              height={celda + 0.5}
              fill={COLOR.fondo}
            />
          ) : null,
        )}
      </svg>
    </AbsoluteFill>
  );
};
