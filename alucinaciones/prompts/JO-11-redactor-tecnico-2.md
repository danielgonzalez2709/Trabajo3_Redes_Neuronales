# JO-11 — redactor-tecnico (Sonnet), vuelta 2 — prompt literal

Correcciones de JO-11 tras verificador-matematico (CON ERRORES, menores). Edita solo `blog/secciones/06-m2-conduccion.md` y
`blog/secciones/anexos/D-m2.md`. No toques el .bib, el código ni otras secciones. No hagas commits. Nota: los subtítulos
`#### Política de alertas / Generalización… / Medidas preventivas` ya se cambiaron a párrafos en negrita (`**…**`) porque
`tests/test_blog.py` no admite `####` después del descriptivo; no vuelvas a usar `####` fuera de «Análisis descriptivo».

## Errores a corregir (cifras verificadas con `results/data/m2/semillas/ajuste_fino_predicciones_prueba.csv`)
- E1 (06:~852): de las 17 no detectadas con umbral 0,20, el modelo predice `turning` en 7 y `safe_driving` en 10; si `turning`
  alertara, se detectarían 12 de las 17. El paréntesis actual (14 `other_activities` y 3 `texting_phone`) describe TODAS las no
  detectadas, no las tomadas por giro: reescribe para que cada cifra diga lo que es. Comprueba las cifras con el CSV.
- E2 (06:~950): de las 74 falsas alarmas, 7 tienen P(con alerta) ≥ 0,5; solo 67 dependen del umbral bajo. Corrígelo.
- E3 (06:~692): la media de validación (CNN 0,441; ajuste fino 0,8155) queda POR ENCIMA de prueba en las dos redes (0,382; 0,735).
  Agrega la causa: la validación eligió la época de parada temprana (optimista; `alertas/resumen.json`, `limitaciones`[0]).
- E4 (06:~689 y ~994): `epoca_parada` es la época ELEGIDA (mejor), no donde actuó la parada; la parada actuó 5 épocas después
  (paciencia 5). Reformula: «la mejor época fue la 1–3 en 6 de 30 corridas de la CNN (4 de 30 del ajuste fino)».
- 06:~731: la columna recibe 121, 67, 17 y 12 (de `turning`); suma 217. Completa.

## Notación (menores)
- Convolución del cuerpo (06:~962) sin relleno: usa el índice con paso y relleno, como en el anexo; en el anexo (D-m2.md:~91)
  agrega el paso: `x_{c, s·i+u−p, s·j+v−p}`.
- Aumentos (anexo): volteo con probabilidad 0,5; relleno por reflexión en la rotación (verifica en `src/m2_conduccion/aumentos.py`);
  brillo b ~ U(1−δ, 1+δ) y contraste x' = clip(c·(b·x − m) + m) con c ~ U(1−δ, 1+δ) y m la media de la imagen (verifica en el código).
- AdamW: aclara que es la parametrización de PyTorch (el decaimiento por paso es η·λ), distinta del Alg. 2 de [@loshchilov2019].
- Agrega tras la entropía cruzada el gradiente ∂L/∂z_{n,k} = (p_{n,k} − t_{n,k})/N con un paso de derivación.
- H-M2-3 en la tabla de cierre: la afirmación central es falsa (error de `other_activities` 19,8 % frente a 58,3 % de
  `safe_driving`), pero la parte de dispersión se confirma (su mayor destino concentra 40 %, 14/35, frente a 82 %, 121/147, de
  `safe_driving`). Veredicto: refutada, diciendo eso.

## Integrar las medidas preventivas no basadas en el modelo (D9)
Sustituye la marca `<!-- pendiente: JO-11 D9, … -->` con un párrafo breve basado SOLO en `docs/investigacion/JO-11_fuentes_preventivas.md`
(lee las frases literales). Claves ya en el .bib: `oms2011`, `mintransporte2022`, `congreso2002`. Reglas:
- La OMS dice que la eficacia de estas medidas sobre el uso del teléfono y sobre siniestros «has yet to be adequately documented»:
  NO afirmes que reducen siniestros; preséntalas como recomendaciones con ese límite explícito.
- Política de la empresa que prohíba el teléfono (OMS: «may also be a viable approach»), capacitación (OMS; Res. del
  `mintransporte2022`, Ley 1503 art. 12), programa de prevención de la distracción dentro del PESV (`mintransporte2022`, Anexo, Paso 8),
  y la norma del celular al conducir (`congreso2002`, art. 131 C.38). La medida de fatiga (M-4) NO se presenta como medida contra
  la distracción (si la mencionas, como medida aparte). M-6 (prohibir solo el teléfono en la mano no basta) solo como hipótesis «a evaluar».

## Procedencia (06:~902)
Donde el texto afirme que las imágenes son de Dhaka, atribúyelo a los autores («según los autores, Dhaka»), sin afirmarlo como
hecho medido; el Anexo del enunciado y el artículo lo dicen, pero no lo verificamos sobre las imágenes.

Al terminar: `cd blog && ../.venv/bin/mkdocs build --strict -d <carpeta temporal>` y `.venv/bin/python -m pytest tests/test_blog.py -q`
desde la raíz; reporta resultados y un diff resumido.
