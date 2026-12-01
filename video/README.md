# Video promocional (Remotion)

Guion: [`guion.md`](guion.md). 2:30, 1920×1080, 30 fps (4 500 cuadros). Composición principal `Promocional`; cada escena
está también registrada por separado en la carpeta *Escenas* del Studio.

## Estado
- [x] Proyecto Remotion (`package.json`, `src/`, `public/`), con las 9 escenas del guion en `src/escenas/`.
- [x] Escenas animadas sin grabación:
  - 1, gancho;
  - 2, tarjetas de los retos;
  - 3 a 6, marcos de navegador y rótulos;
  - 7, «¿Por qué confiar?» con las cajas reales de las 30 semillas de M3;
  - 8, nombres;
  - 9, URL, QR y enlaces.
- [x] Licencia de Remotion revisada en su `LICENSE.md` (paquete `remotion` 4.0.547). El *Free License* cubre a personas y a
  organizaciones sin ánimo de lucro, y este es un trabajo académico de estudiantes. El instalador repite «free for teams of up
  to 3», pero eso se refiere a empresas con ánimo de lucro.
- [ ] Clips y grabaciones de pantalla. Cada escena muestra un aviso amarillo «TOMA … falta grabar» con quién y qué dice.
- [ ] Música con licencia verificada.
- [ ] Cifras de M1 y M2 para las escenas 4, 5 y 7, cuando existan en `results/data/`.

## Ver y editar
```bash
npm --prefix video install
npm --prefix video run dev
```
Abre el Studio en http://localhost:3000. Si la app también está corriendo, usa `npm --prefix video run dev -- --port 3001`.

## Agregar los clips grabados
1. Copia cada toma a `video/public/clips/`. Los nombres son libres; por ejemplo `t1-daniel.mp4` o `p2-demanda.mp4`.
2. Escribe ese nombre en la prop `archivo` de su `<Toma>`, ya sea desde el panel de props del Studio o en la escena. Cada
   `<Toma>` lleva un `name` con su id del guion (T1…T7, P1…P4).
3. Si la toma empieza con silencio, ajusta `inicio`, que son los segundos que se saltan. Para una grabación de pantalla con voz
   en off, usa `silenciar`.

| Toma | Escena | Dónde |
|---|---|---|
| T1 | 2 | `E2Retos.tsx`, pantalla completa |
| P1 + T2 | 3 | `E3App.tsx`, dentro del navegador |
| P2 · T3 · T4 | 4 | `E4Demanda.tsx`: pantalla y franja inferior; T3 hasta 0:15 de la escena y T4 después |
| P3 · T5 | 5 | `E5Conduccion.tsx` |
| P4 · T6 | 6 | `E6Recomendacion.tsx` |
| T4 + T3 (voz) | 7 | `E7Confianza.tsx`, franja inferior |
| T7 | 8 | `E8Equipo.tsx`, pantalla completa |

## Cifras
Ninguna cifra se escribe a mano. `npm run datos` copia de `results/data/` a `public/datos/` lo que muestra el video. Hoy copia
el NDCG@5 de prueba de las 30 semillas de los 4 modelos de M3 (escena 7). Las cajas se calculan con esos valores al
renderizar.

## Exportar el MP4
```bash
cd video
npm run render          # out/promocional.mp4 (out/ está en .gitignore)
```
Sube el video a YouTube como no listado y pon el enlace en la app (`URL_VIDEO_PROMOCIONAL`) y en el blog.
