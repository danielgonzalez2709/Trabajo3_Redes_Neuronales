// Video promocional (video/guion.md): 9 escenas seguidas, 2:30 a 30 fps (4 500 cuadros). Las duraciones son las del
// guion; si una cambia aquí, cambia también en Root.tsx (carpeta Escenas) y en la duración total.
import { Series, useVideoConfig } from "remotion";
import { E1Gancho } from "./escenas/E1Gancho";
import { E2Retos } from "./escenas/E2Retos";
import { E3App } from "./escenas/E3App";
import { E4Demanda } from "./escenas/E4Demanda";
import { E5Conduccion } from "./escenas/E5Conduccion";
import { E6Recomendacion } from "./escenas/E6Recomendacion";
import { E7Confianza } from "./escenas/E7Confianza";
import { E8Equipo } from "./escenas/E8Equipo";
import { E9Cierre } from "./escenas/E9Cierre";

export const Promocional: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <Series>
      <Series.Sequence name="1 · Gancho" durationInFrames={300} premountFor={fps}>
        <E1Gancho />
      </Series.Sequence>
      <Series.Sequence name="2 · Tres retos" durationInFrames={450} premountFor={fps}>
        <E2Retos />
      </Series.Sequence>
      <Series.Sequence name="3 · La app" durationInFrames={300} premountFor={fps}>
        <E3App />
      </Series.Sequence>
      <Series.Sequence name="4 · Demanda y operación" durationInFrames={900} premountFor={fps}>
        <E4Demanda />
      </Series.Sequence>
      <Series.Sequence name="5 · Conducción" durationInFrames={750} premountFor={fps}>
        <E5Conduccion />
      </Series.Sequence>
      <Series.Sequence name="6 · Recomendación" durationInFrames={750} premountFor={fps}>
        <E6Recomendacion />
      </Series.Sequence>
      <Series.Sequence name="7 · ¿Por qué confiar?" durationInFrames={600} premountFor={fps}>
        <E7Confianza />
      </Series.Sequence>
      <Series.Sequence name="8 · El equipo" durationInFrames={300} premountFor={fps}>
        <E8Equipo />
      </Series.Sequence>
      <Series.Sequence name="9 · Cierre" durationInFrames={150} premountFor={fps}>
        <E9Cierre />
      </Series.Sequence>
    </Series>
  );
};
