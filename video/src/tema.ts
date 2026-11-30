// Tema del video: los colores de la app (app/app/globals.css) sobre fondo oscuro, como pide el guion.
export const FPS = 30;
export const ANCHO = 1920;
export const ALTO = 1080;

export const COLOR = {
  fondo: "#0f1014",
  fondoTarjeta: "#1b1c22",
  crema: "#fbe8cc", // --ds-pagina de la app
  cremaSuave: "#d9c7ab",
  cobalto: "#1f33c2", // --ds-acento de la app
  cobaltoClaro: "#8f9cff", // el cobalto aclarado para leerse sobre el fondo oscuro
  verde: "#5fd38a",
  borde: "rgba(251, 232, 204, 0.18)",
  aviso: "#ffcf66",
};

export const FUENTE = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';

// Margen seguro (video-layout: ≥ 80 px a los lados y ≥ 100 px arriba y abajo en 1080; aquí escalado a 1920 de ancho).
export const MARGEN = { lados: 140, vertical: 110 };

export const ENLACES = {
  app: "https://trabajo3-redes-neuronales.vercel.app/",
  reporte: "https://danielgonzalez2709.github.io/Trabajo3_Redes_Neuronales/",
  repositorio: "https://github.com/danielgonzalez2709/Trabajo3_Redes_Neuronales",
};
