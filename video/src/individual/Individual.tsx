// Video de contribución individual de Daniel (video/individual/daniel.md). La toma a cámara, ya sin silencios largos
// (public/individual/daniel-cara.mp4, no versionada), va de principio a fin; encima se muestra la evidencia de cada
// bloque: el commit, el código REAL (public/individual/codigo.json, generado con scripts/codigo_individual.py), la app,
// las pruebas y el registro de la cacería. Los tiempos (en segundos de la toma editada) salen de su transcripción.
import { Video } from "@remotion/media";
import type React from "react";
import { AbsoluteFill, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig, Easing } from "remotion";
import codigo from "../../public/individual/codigo.json";
import { COLOR, FUENTE } from "../tema";

export const DURACION_INDIVIDUAL_S = 179.7;

type Fragmento = { archivo: string; desde: number; lineas: string[]; resaltar: number[] };
const CODIGO = codigo as Record<string, Fragmento>;
const MONO = '"Cascadia Code", Consolas, "SF Mono", Menlo, monospace';

// [inicio, fin) en segundos de la toma editada.
const B = {
  intro: [0, 16.3],
  commit: [16.3, 43.0],
  residuo: [43.0, 52.0],
  yaml: [52.0, 77.0],
  app: [77.0, 91.4],
  cam: [91.4, 104.3],
  gradcam: [104.3, 120.0],
  h01: [120.0, 137.5],
  pruebas: [137.5, 153.4],
  prs: [153.4, 169.3],
  cierre: [169.3, DURACION_INDIVIDUAL_S],
} as const;

export const Individual: React.FC = () => {
  const { fps } = useVideoConfig();
  const f = (s: number) => Math.round(s * fps);
  const tramo = (b: readonly [number, number], hijo: React.ReactNode, nombre: string) => (
    <Sequence name={nombre} from={f(b[0])} durationInFrames={f(b[1]) - f(b[0])} premountFor={fps}>
      {hijo}
    </Sequence>
  );
  return (
    <AbsoluteFill style={{ backgroundColor: COLOR.fondo, fontFamily: FUENTE }}>
      {tramo(B.intro, <Intro />, "Presentación")}
      {tramo(
        B.commit,
        <Bloque numero="1" titulo="Series de M1 a partir de datos abiertos" etiqueta="GitHub · commit aafdb4c (DA-3/DA-4)">
          <Captura archivo="individual/commit-aafdb4c.png" ajuste="contain" />
          <Dato desde={3} texto="Superintendencia de Transporte: 49 202 812 registros" />
          <Dato desde={9} texto="Agregación en el servidor con SoQL, mes a mes, solo 6 rutas" fila={1} />
          <Dato desde={19} texto="6 570 días-ruta (6 rutas × 1 095 días, 2021–2023)" fila={2} />
        </Bloque>,
        "Commit",
      )}
      {tramo(
        B.residuo,
        <Bloque numero="1" titulo="Días anómalos: residuo robusto" etiqueta="src/m1_demanda/datos.py">
          <Codigo id="residuo" />
          <Dato desde={1.5} texto="Mediana móvil centrada de 29 días, por ruta, en log(1 + pasajeros)" />
        </Bloque>,
        "residuo_robusto",
      )}
      {tramo(
        B.yaml,
        <Bloque numero="1" titulo="El umbral está en la configuración" etiqueta="configs/m1/datos.yaml">
          <Codigo id="anomalos_yaml" />
          <Tarjeta desde={12.5} titulo="29 días anómalos" lineas={["Todos son caídas robustas", "7 con muy pocos pasajeros por despacho", "Nunca son variable de entrada"]} fuente="results/data/m1/eda/serie_marcada.parquet" />
        </Bloque>,
        "Umbral",
      )}
      {tramo(
        B.app,
        <Bloque numero="2" titulo="Aplicación web estática: los modelos corren en el navegador" etiqueta="trabajo3-redes-neuronales.vercel.app/recomendacion">
          <Captura archivo="individual/app-recomendacion.jpg" ajuste="cover" />
          <Dato desde={6} texto="Modelo real de M3 (Juan José): 14 casos de paridad con Python, hasta 9 decimales" />
        </Bloque>,
        "App",
      )}
      {tramo(
        B.cam,
        <Bloque numero="2" titulo="Mapa de interpretabilidad (CAM) para conducción" etiqueta="app/lib/clasificar.ts · calcularCam">
          <Codigo id="cam" />
          <Formula desde={5}>
            CAM<sub>c</sub>(i, j) = Σ<sub>k</sub> w<sub>c,k</sub> · A<sub>k</sub>(i, j)
          </Formula>
        </Bloque>,
        "CAM",
      )}
      {tramo(
        B.gradcam,
        <Bloque numero="2" titulo="CAM = Grad-CAM salvo escala, comprobado con autograd" etiqueta="tests/test_juguetes_app.py · test_m2_cam_coincide_con_grad_cam">
          <Codigo id="grad_cam" />
          <Formula desde={4}>
            ∂y<sub>c</sub> / ∂A<sub>k</sub>(i, j) = w<sub>c,k</sub> / (H·W)
          </Formula>
        </Bloque>,
        "Grad-CAM",
      )}
      {tramo(
        B.h01,
        <Bloque numero="3" titulo="Hallazgo H-01 de la cacería (código)" etiqueta="alucinaciones/registro.md">
          <Codigo id="h01" />
          <Sequence from={f(9)} layout="none">
            <CodigoFlotante id="h01_salida" />
          </Sequence>
        </Bloque>,
        "H-01",
      )}
      {tramo(
        B.pruebas,
        <Bloque numero="3" titulo="Dos pruebas que fallan con la versión del agente" etiqueta="tests/test_blog.py">
          <Codigo id="h01_pruebas" />
          <Dato desde={7} texto="Que compile no prueba que funcione si el caso que lo ejercita aún no existe" />
        </Bloque>,
        "Pruebas H-01",
      )}
      {tramo(
        B.prs,
        <Bloque numero="4" titulo="Infraestructura común e integración del equipo" etiqueta="GitHub · pull requests fusionados">
          <Captura archivo="individual/github-prs.jpg" ajuste="contain" />
          <Tarjeta desde={1} titulo="Base común" lineas={["run.py y semillas (base_seed + run_id)", "Integración continua", "Prueba: ningún comando usa internet ni pisa results/"]} fuente="src/comun/ · tests/test_no_network.py" />
        </Bloque>,
        "Integración",
      )}
      {tramo(B.cierre, <Cierre />, "Cierre")}

      {/* La cámara: pantalla completa en la presentación y el cierre; en una esquina durante la evidencia. */}
      <Camara inicioEvidencia={f(B.intro[1])} finEvidencia={f(B.cierre[0])} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------------------------------------ cámara
const Camara: React.FC<{ inicioEvidencia: number; finEvidencia: number }> = ({ inicioEvidencia, finEvidencia }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ida = interpolate(frame, [inicioEvidencia - 0.4 * fps, inicioEvidencia + 0.3 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.65, 0, 0.35, 1),
  });
  const vuelta = interpolate(frame, [finEvidencia - 0.3 * fps, finEvidencia + 0.4 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.65, 0, 0.35, 1),
  });
  const t = ida * (1 - vuelta); // 0 = pantalla completa, 1 = esquina
  const anchoEsq = 440;
  const altoEsq = Math.round((anchoEsq * 464) / 832);
  const x = interpolate(t, [0, 1], [0, 1920 - anchoEsq - 56]);
  const y = interpolate(t, [0, 1], [0, 1080 - altoEsq - 56]);
  const w = interpolate(t, [0, 1], [1920, anchoEsq]);
  const h = interpolate(t, [0, 1], [1080, altoEsq]);
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        width: w,
        height: h,
        overflow: "hidden",
        borderRadius: interpolate(t, [0, 1], [0, 22]),
        border: t > 0.02 ? `3px solid ${COLOR.borde}` : "none",
        boxShadow: t > 0.02 ? "0 24px 70px rgba(0,0,0,0.6)" : "none",
      }}
    >
      <Video src={staticFile("individual/daniel-cara.mp4")} objectFit="cover" style={{ width: "100%", height: "100%" }} />
    </div>
  );
};

// ------------------------------------------------------------------------------------------------ bloques
const aparecer = (frame: number, fps: number, desde = 0) =>
  interpolate(frame, [desde * fps, (desde + 0.45) * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

const Bloque: React.FC<{ numero: string; titulo: string; etiqueta: string; children: React.ReactNode }> = ({
  numero,
  titulo,
  etiqueta,
  children,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const o = aparecer(frame, fps);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 70, top: 46, right: 70, display: "flex", alignItems: "baseline", gap: 22, opacity: o }}>
        <span style={{ fontSize: 30, fontWeight: 800, color: COLOR.fondo, background: COLOR.cobaltoClaro, borderRadius: 12, padding: "2px 16px" }}>
          {numero}
        </span>
        <span style={{ fontSize: 44, fontWeight: 800, color: COLOR.crema, letterSpacing: -0.5 }}>{titulo}</span>
      </div>
      <div
        style={{
          position: "absolute",
          left: 70,
          top: 130,
          width: 1310,
          height: 880,
          borderRadius: 24,
          overflow: "hidden",
          background: COLOR.fondoTarjeta,
          border: `2px solid ${COLOR.borde}`,
          opacity: o,
          translate: `0px ${interpolate(o, [0, 1], [30, 0])}px`,
        }}
      >
        <div style={{ height: 56, display: "flex", alignItems: "center", padding: "0 24px", fontFamily: MONO, fontSize: 22, color: COLOR.cremaSuave, borderBottom: `1px solid ${COLOR.borde}`, background: "#16171c" }}>
          {etiqueta}
        </div>
        <div style={{ position: "absolute", top: 56, left: 0, right: 0, bottom: 0 }}>{children}</div>
      </div>
    </AbsoluteFill>
  );
};

const Captura: React.FC<{ archivo: string; ajuste: "cover" | "contain" }> = ({ archivo, ajuste }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return (
    <Img
      src={staticFile(archivo)}
      style={{
        width: "100%",
        height: "100%",
        objectFit: ajuste,
        objectPosition: "top center",
        scale: interpolate(frame, [0, durationInFrames], [1, 1.04]),
        background: "#0d1117",
      }}
    />
  );
};

const Codigo: React.FC<{ id: string }> = ({ id }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const frag = CODIGO[id];
  const brillo = interpolate(frame, [0.8 * fps, 1.4 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ padding: "26px 0", fontFamily: MONO, fontSize: 23, lineHeight: 1.55, color: COLOR.crema }}>
      {frag.lineas.map((l, i) => {
        const n = frag.desde + i;
        const marcada = frag.resaltar.includes(n);
        return (
          <div
            key={n}
            style={{
              display: "flex",
              whiteSpace: "pre",
              background: marcada ? `rgba(143, 156, 255, ${0.2 * brillo})` : "transparent",
              borderLeft: `5px solid ${marcada ? `rgba(143, 156, 255, ${brillo})` : "transparent"}`,
              opacity: marcada || brillo === 0 ? 1 : interpolate(brillo, [0, 1], [1, 0.55]),
            }}
          >
            <span style={{ width: 78, textAlign: "right", paddingRight: 22, color: "#6b6f7d", flexShrink: 0 }}>{n}</span>
            <span style={{ overflow: "hidden", textOverflow: "ellipsis", paddingRight: 24 }}>{l}</span>
          </div>
        );
      })}
    </div>
  );
};

const CodigoFlotante: React.FC<{ id: string }> = ({ id }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const frag = CODIGO[id];
  const o = aparecer(frame, fps);
  return (
    <div
      style={{
        position: "absolute",
        left: 40,
        right: 40,
        bottom: 40,
        padding: "22px 28px",
        borderRadius: 18,
        background: "#0b0c10",
        border: `2px solid ${COLOR.aviso}`,
        fontFamily: MONO,
        fontSize: 22,
        lineHeight: 1.6,
        color: COLOR.crema,
        opacity: o,
        translate: `0px ${interpolate(o, [0, 1], [24, 0])}px`,
      }}
    >
      <div style={{ color: COLOR.aviso, fontSize: 20, marginBottom: 8 }}>{frag.archivo}</div>
      {frag.lineas.map((l) => (
        <div key={l} style={{ whiteSpace: "pre" }}>
          {l}
        </div>
      ))}
    </div>
  );
};

const Dato: React.FC<{ desde: number; texto: string; fila?: number }> = ({ desde, texto, fila = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const o = aparecer(frame, fps, desde);
  return (
    <div
      style={{
        position: "absolute",
        left: 36,
        bottom: 36 + fila * 86,
        maxWidth: 1220,
        padding: "16px 26px",
        borderRadius: 16,
        background: "rgba(15, 16, 20, 0.93)",
        border: `2px solid ${COLOR.cobaltoClaro}`,
        fontSize: 32,
        fontWeight: 650,
        color: COLOR.crema,
        opacity: o,
        translate: `${interpolate(o, [0, 1], [-30, 0])}px 0px`,
      }}
    >
      {texto}
    </div>
  );
};

const Formula: React.FC<{ desde: number; children: React.ReactNode }> = ({ desde, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const o = aparecer(frame, fps, desde);
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 60,
        textAlign: "center",
        fontFamily: '"Cambria Math", "STIX Two Math", Georgia, serif',
        fontSize: 52,
        color: COLOR.crema,
        opacity: o,
      }}
    >
      <span style={{ background: "rgba(15,16,20,0.93)", border: `2px solid ${COLOR.cobaltoClaro}`, borderRadius: 18, padding: "14px 34px" }}>{children}</span>
    </div>
  );
};

const Tarjeta: React.FC<{ desde: number; titulo: string; lineas: string[]; fuente: string }> = ({ desde, titulo, lineas, fuente }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const o = aparecer(frame, fps, desde);
  return (
    <div
      style={{
        position: "absolute",
        right: 36,
        bottom: 36,
        width: 640,
        padding: "28px 34px",
        borderRadius: 22,
        background: "rgba(15, 16, 20, 0.95)",
        border: `2px solid ${COLOR.cobaltoClaro}`,
        color: COLOR.crema,
        opacity: o,
        translate: `0px ${interpolate(o, [0, 1], [30, 0])}px`,
      }}
    >
      <div style={{ fontSize: 46, fontWeight: 800, color: COLOR.cobaltoClaro }}>{titulo}</div>
      {lineas.map((l, i) => (
        <div key={l} style={{ fontSize: 30, marginTop: 10, opacity: aparecer(frame, fps, desde + 0.8 + i * 1.2) }}>
          · {l}
        </div>
      ))}
      <div style={{ fontFamily: MONO, fontSize: 18, marginTop: 16, color: COLOR.cremaSuave }}>{fuente}</div>
    </div>
  );
};

// ------------------------------------------------------------------------------------------------ inicio y cierre
const Rotulo: React.FC<{ arriba: string; abajo: string }> = ({ arriba, abajo }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const o = aparecer(frame, fps, 0.6);
  return (
    <div
      style={{
        position: "absolute",
        left: 90,
        bottom: 90,
        padding: "22px 34px",
        borderRadius: 20,
        background: "rgba(15, 16, 20, 0.88)",
        borderLeft: `8px solid ${COLOR.cobaltoClaro}`,
        color: COLOR.crema,
        opacity: o,
        translate: `${interpolate(o, [0, 1], [-40, 0])}px 0px`,
        zIndex: 2,
      }}
    >
      <div style={{ fontSize: 48, fontWeight: 800 }}>{arriba}</div>
      <div style={{ fontSize: 28, color: COLOR.cremaSuave, marginTop: 6 }}>{abajo}</div>
    </div>
  );
};

const Intro: React.FC = () => (
  <AbsoluteFill style={{ zIndex: 2 }}>
    <Rotulo arriba="Daniel González Henao" abajo="Contribución individual · Trabajo 3 · Redes neuronales · UNAL 2026-02" />
  </AbsoluteFill>
);

const Cierre: React.FC = () => (
  <AbsoluteFill style={{ zIndex: 2 }}>
    <Rotulo arriba="Con IA, el trabajo se mueve a verificar" abajo="Cada cifra del reporte sale de un archivo de resultados" />
  </AbsoluteFill>
);
