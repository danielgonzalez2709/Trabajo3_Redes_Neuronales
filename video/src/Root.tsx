import { Composition, Folder } from "remotion";
import { E1Gancho } from "./escenas/E1Gancho";
import { E2Retos } from "./escenas/E2Retos";
import { E3App } from "./escenas/E3App";
import { E4Demanda } from "./escenas/E4Demanda";
import { E5Conduccion } from "./escenas/E5Conduccion";
import { E6Recomendacion } from "./escenas/E6Recomendacion";
import { E7Confianza } from "./escenas/E7Confianza";
import { E8Equipo } from "./escenas/E8Equipo";
import { E9Cierre } from "./escenas/E9Cierre";
import { Promocional } from "./Promocional";
import { DURACION_INDIVIDUAL_S, Individual } from "./individual/Individual";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition id="Promocional" component={Promocional} durationInFrames={4500} fps={30} width={1920} height={1080} />
      <Composition
        id="Individual-Daniel"
        component={Individual}
        durationInFrames={Math.round(DURACION_INDIVIDUAL_S * 30)}
        fps={30}
        width={1920}
        height={1080}
      />
      <Folder name="Escenas">
        <Composition id="E1-Gancho" component={E1Gancho} durationInFrames={300} fps={30} width={1920} height={1080} />
        <Composition id="E2-Retos" component={E2Retos} durationInFrames={450} fps={30} width={1920} height={1080} />
        <Composition id="E3-App" component={E3App} durationInFrames={300} fps={30} width={1920} height={1080} />
        <Composition id="E4-Demanda" component={E4Demanda} durationInFrames={900} fps={30} width={1920} height={1080} />
        <Composition id="E5-Conduccion" component={E5Conduccion} durationInFrames={750} fps={30} width={1920} height={1080} />
        <Composition id="E6-Recomendacion" component={E6Recomendacion} durationInFrames={750} fps={30} width={1920} height={1080} />
        <Composition id="E7-Confianza" component={E7Confianza} durationInFrames={600} fps={30} width={1920} height={1080} />
        <Composition id="E8-Equipo" component={E8Equipo} durationInFrames={300} fps={30} width={1920} height={1080} />
        <Composition id="E9-Cierre" component={E9Cierre} durationInFrames={150} fps={30} width={1920} height={1080} />
      </Folder>
    </>
  );
};
