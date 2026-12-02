# Video promocional: guion final

> Enunciado (Anexo, Entregables 5): un video de 2 a 3 minutos que presente la aplicación como la solución a un problema de
> la empresa de transporte y genere entusiasmo por usarla. Aparecen los 5 integrantes, cada uno presentando lo suyo.
> **Duración: 2:30.** Ya está armado en Remotion (`video/`). Solo faltan los clips; cada escena muestra un aviso amarillo
> «TOMA … falta grabar» hasta que llega el suyo.
> Glosario: «Pantalla» es una grabación de la app en 1920×1080; «Remotion», una animación ya hecha; «Clip», una persona a
> cámara.
> Las cifras salen de `results/data/` (30-nov-2026). No se dice que la red gane donde no ganó.

## Guion

| # | Tiempo | Qué se ve | Qué se dice | Quién |
|---|---|---|---|---|
| 1 | 0:00–0:10 | Remotion: **«¿Cuántos viajarán mañana?»** y un bus que cruza una ruta | (solo música) | Remotion |
| 2 | 0:10–0:25 | Clip de Daniel a cámara, con tres tarjetas encima: **Demanda**, **Seguridad** y **Destinos** | «Una empresa de transporte de pasajeros tiene tres retos. Saber cuántas personas viajarán y con qué flota atenderlas. Detectar conductores distraídos. Y ofrecer a sus clientes destinos que les gusten.» | Daniel (T1) |
| 3 | 0:25–0:35 | Pantalla: inicio de la app. El cursor pasa por las tres tarjetas | «Los tres retos caben en una sola aplicación. Corre en tu navegador. Te la mostramos.» | Daniel, voz en off (T2 + P1) |
| 4 | 0:35–1:05 | Pantalla: **Demanda y operación**. Se elige una ruta (por ejemplo, Bogotá → Cali) y aparece el pronóstico a 30 días con su banda. Luego se sube el cuantil y se mueve la ocupación, y cambian los despachos, los vehículos y los conductores | Andrés (hasta 0:50): «Elige una ruta y mira cuántos pasajeros se esperan en los próximos 30 días, con su banda de incertidumbre.» Camila (desde 0:50): «¿Prefieres no dejar a nadie en la terminal? Sube el cuantil y mira cuánta flota y cuántos conductores harían falta.» | Andrés (T3), Camila (T4), pantalla P2 |
| 5 | 1:05–1:30 | Pantalla: **Conducción distractiva**. Se elige una imagen de ejemplo y se sube otra. Aparecen la clase, las probabilidades, la alerta y el mapa. Se mueve el umbral y la alerta cambia | «Sube una foto de la cabina. El modelo dice qué está haciendo el conductor y qué tan seguro está. En fotos que nunca vio, acierta cerca de 73 de cada 100. Tú eliges el umbral, y el mapa te muestra dónde miró la red.» | José (T5), pantalla P3 |
| 6 | 1:30–1:55 | Pantalla: **Recomendación de destinos**. Se busca un usuario y se ven su historial y su top 5. Luego, en «perfil nuevo», se marcan preferencias y aparece la lista | «Elige un usuario y mira su historial y los destinos que le recomendamos. ¿Un cliente nuevo? Marca lo que le gusta y su lista aparece al instante.» | Juan José (T6), pantalla P4 |
| 7 | 1:55–2:15 | Remotion: **«¿Por qué confiar?»**. Aparecen tres reglas («Mismos datos», «Mismo presupuesto de búsqueda», «30 semillas por modelo») y las cajas reales de las 30 semillas de M3 | Camila: «No te prometemos magia. Cada red compite contra un modelo de referencia, con los mismos datos y el mismo presupuesto.» Andrés: «Repetimos cada entrenamiento con 30 semillas. Y te contamos qué ganó y qué no: en las fotos de cabina ganó la red; en los destinos, nada superó al azar.» | Camila (T4), Andrés (T3), voz |
| 8 | 2:15–2:25 | Remotion: **«El equipo»**, una tarjeta por integrante con lo que hizo (sin toma grupal: el equipo decidió no grabarla) | (música) | Remotion |
| 9 | 2:25–2:30 | Remotion: URL de la app con su QR, enlaces al reporte y al repositorio, y «UNAL · Redes neuronales · 2026-02» | (música final) | Remotion |

Suma: 10 + 15 + 10 + 30 + 25 + 25 + 20 + 10 + 5 = 150 s = **2:30**.

**De dónde salen las cifras:**
- «73 de cada 100»: exactitud media en prueba del ajuste fino de ResNet-18 sobre 30 semillas, 0,728 (`results/data/m2/summary.json`).
- «En los destinos, nada superó al azar»: acierto@10 de la red 0,0098, de la factorización 0,0105 y del aleatorio esperado 0,0100 (`results/data/m3/summary.json`).
- Si cambia alguna cifra antes de editar, se corrige aquí y en la toma.

## Qué graba cada uno

Cada quien graba sus tomas y las sube a la carpeta compartida con el nombre de la columna «Archivo». Daniel las copia a
`video/public/clips/`.

| Toma | Quién | Qué se graba (texto exacto: columna «Qué se dice») | Archivo | Duración |
|---|---|---|---|---|
| T1 | Daniel | Escena 2 a cámara. 3 repeticiones: natural, lenta y con energía | `t1-daniel.mp4` | ~15 s |
| T2 | Daniel | Voz en off de la escena 3 | `t2-daniel.m4a` | ~10 s |
| T3 | Andrés | Su frase de la escena 4 y la de la escena 7. A cámara la de la 4; la de la 7 puede ser solo voz | `t3-andres.mp4` | ~10 s + ~12 s |
| T4 | Camila | Su frase de la escena 4 y la de la escena 7, a cámara | `t4-camila.mp4` | ~10 s + ~8 s |
| T5 | José | Escena 5, a cámara o en voz en off | `t5-jose.mp4` | ~25 s |
| T6 | Juan José | Escena 6, a cámara o en voz en off | `t6-juanjose.mp4` | ~25 s |
| P1 | Daniel | Pantalla: inicio de la app | `p1-inicio.mp4` | ~15 s |
| P2 | Camila | Pantalla: demanda (ruta, banda, cuantil y ocupación) | `p2-demanda.mp4` | ~40 s |
| P3 | José | Pantalla: conducción (ejemplo, subir una imagen, mapa y umbral) | `p3-conduccion.mp4` | ~35 s |
| P4 | Juan José | Pantalla: recomendación (usuario existente y perfil nuevo) | `p4-recomendacion.mp4` | ~35 s |

**Cómo grabar:**
- **A cámara:** celular en horizontal, 1080p o 4K a 30 fps, luz de frente y fondo liso. El micrófono cerca: el de solapa, o
  el del celular a un brazo de distancia. Dejen 1 s de silencio antes y después de hablar.
- **Pantalla:** en https://trabajo3-redes-neuronales.vercel.app/, con el navegador en pantalla completa a 1920×1080, sin
  pestañas ni notificaciones y con el cursor lento. Graben con OBS o con Xbox Game Bar (Win + G). No graben voz en la pantalla,
  porque la voz va en la toma T.
- **P2 y P3:** la app ya tiene los modelos reales de M1 (AN-8) y M2 (JO-9); la página de conducción tarda en cargar el modelo
  la primera vez: empiecen a grabar cuando ya esté listo.

## Pendiente
- Todas las tomas están en las escenas (1-dic): T1, T2, P1, T3 (`t3-andres-e4.mp4`, `t3-andres-e7.mp4`), T4
  (`t4-camila-e4.mp4`, `t4-camila-e7.mp4`), T5, T6, P2, P3 y P4: recortadas a la frase y a 1080p con ffmpeg; P2, P3 y P4
  aceleradas para caber en su escena (40 → 29,5 s, 38 → 24,5 s y 44 → 24,5 s) y P3 y P4 sin la barra del navegador.
- Música con licencia verificada.
- Render final (`npm --prefix video run render`), subida a YouTube como no listado y enlace en la app (`URL_VIDEO_PROMOCIONAL`)
  y en el blog.
