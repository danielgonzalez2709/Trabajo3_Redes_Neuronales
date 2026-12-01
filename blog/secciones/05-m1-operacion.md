## M1 — Operación y dimensionamiento

<!-- borrador CA-10a (redactor-tecnico, Sonnet) para Camila (CA-6). Todas las cifras salen de results/data/m1/operacion/, configs/m1/operacion.yaml y docs/investigacion/. -->

Esta sección traduce el pronóstico de demanda de M1 en flota y conductores. Cubre la tarea 1 del Anexo (caso de uso), las preguntas
de negocio 1, 2 y 4 y las tres limitaciones del enunciado. La pregunta 3 (valor del pronóstico, punto frente a cuantil alto) la
responde la sección de redes de M1 con los pronósticos de test. Los resultados de los 30 días de prueba, la sensibilidad y la
temporada alta **todavía no están**: dependen de los pronósticos de AN-5. Lo que hay hoy es el modelo, su calibración y su
validación, y un ejemplo con demanda observada.

### Caso de uso (tarea 1)

**Quién y para qué.** El usuario del pronóstico es el área de planeación de la operación de una empresa de transporte intermunicipal
de pasajeros por carretera, que debe decidir con anticipación cuántos despachos programar por ruta y por día, cuántos vehículos
tener disponibles y cuántos conductores en nómina. Un pronóstico bajo deja pasajeros en la terminal; uno alto deja vehículos y
conductores ociosos (Anexo, Módulo 1) <!-- revisar: Camila — el perfil del usuario (planeación de operaciones) es una descripción del equipo; el Anexo solo dice «una empresa de transporte intermunicipal». -->.

**Con cuánta anticipación y con qué información.** El pronóstico se emite en un origen $t_0$ y cubre los 30 días siguientes
($h = 1, \dots, 30$). En $t_0$ solo se conoce la serie histórica hasta $t_0$ y el calendario exógeno conocible 30 días antes
(festivos por ley, Semana Santa, vacaciones escolares con la fecha de expedición de su acto, `fin_de_anio`; `data/fuentes.md`).
Ninguna variable puede depender de información posterior (regla 0.9 del Spec); por eso las marcas `anomalo` y `sin_registro`, que
miran la serie completa, no entran a ningún modelo. Los parámetros operativos (capacidades, ciclo de cada ruta, jornada) son
constantes de configuración y no cambian con $t_0$ (`configs/m1/operacion.yaml`).

**Qué entra y qué sale.** La entrada de `dimensionar()` es la demanda por ruta y fecha, ya sea el pronóstico puntual o un cuantil
alto (por defecto el 0,9, `operacion.cuantil`); la salida es, por ruta y día, despachos, vehículos y conductores (núcleo §5.4).
La demanda es el total de pasajeros (origen más tránsito); los despachos de flota se cuentan solo en ORIGEN.

### Fundamentación matemática de flota y conductores

Notación: $r$ es una ruta dirigida; $r'$ su regreso; $c = \{r, r'\}$ el corredor; $d$ el día; $j$ una clase de vehículo. Las
ecuaciones son las del encabezado de `src/m1_demanda/operacion.py` (cada una con su función) y las del Spec de Camila §3.3.

**Capacidad efectiva (1).** La capacidad media de un despacho de la ruta $r$ es el promedio de las capacidades de cada clase,
ponderado por la participación de la clase en los despachos de ORIGEN de $r$ en train:

$$
\mathrm{cap}_{ef}(r) = \sum_{j} \pi(r, j)\,\mathrm{cap}(j). \tag{1}
$$

Se pondera por clase y no por el vehículo más grande porque las rutas no usan la misma flota (Bogotá→Cali es de bus, 40
pasajeros; Pasto→Ipiales es de microbús y campero, 14,5 pasajeros en promedio; [[tab:m1-calibracion]]). $\pi$ se mide solo con
train (núcleo §5.4) y $\mathrm{cap}(j)$ es la capacidad física supuesta de cada clase ([[tab:m1-parametros]]).

**Despachos (2).** La demanda que genera despachos nuevos es la que sube en el origen. Los pasajeros de tránsito suben en
terminales intermedias a vehículos que ya salieron y no piden un despacho adicional del origen. Por eso se multiplica la demanda
$D(r, d)$ por $f(r)$, la fracción que sube en origen, y se divide entre los pasajeros que caben a la ocupación objetivo:

$$
\mathrm{desp}(r, d) = \left\lceil \frac{f(r)\,D(r, d)}{\mathrm{cap}_{ef}(r)\,\rho_r} \right\rceil,
\qquad \rho_r = \min(1,\ \rho\, m_r). \tag{2}
$$

El techo es porque un despacho es indivisible. $\rho$ es la ocupación objetivo, **un solo escalar** que es además el control de la
aplicación; $m_r$ es un multiplicador por ruta que corrige las diferencias de ocupación observada entre rutas, y el tope en 1
impide planear por encima de la capacidad (con $\rho = 0{,}8$ el tope se activa en Pasto–Ipiales; `operacion.yaml`, nota de
`ocupacion_objetivo`). Una sola $\rho$ para todas las rutas sería más simple pero, como muestra la [[tab:m1-validacion]], dejaría
cada ruta entre 46,5 % y 135,0 % de los despachos observados.

**Vueltas por vehículo y día (3).**

$$
v(r) = \frac{H}{T_{\text{ciclo}}(r)}. \tag{3}
$$

$H$ son las horas de operación al día y $T_{\text{ciclo}}$ el tiempo de un ciclo completo de un vehículo, que incluye **ida,
regreso y alistamiento**. Es **fraccionaria y sin piso ni mínimo**: con $H = 18$ y $T_{\text{ciclo}} = 22$ h en Bogotá–Cali,
$v = 18/22 = 0{,}818$ vueltas por día, es decir, un vehículo no alcanza a completar un ciclo cada día y una misma unidad cubre
un despacho cada 1,22 días en promedio. Redondear a 1 vuelta reduciría la flota de ese corredor en cerca de 18 % (0,818 frente a 1) sin que la operación cambiara.

**Vehículos del corredor (4).** Un vehículo que sale de $r$ vuelve como despacho de $r'$. Las dos rutas comparten la misma flota,
así que la flota del corredor la fija el sentido más cargado y **no se suman** los dos sentidos:

$$
\mathrm{veh}(c, d) = \left\lceil \frac{\max\bigl(\mathrm{desp}(r, d),\ \mathrm{desp}(r', d)\bigr)}{v(r)} \right\rceil. \tag{4}
$$

**Piernas y conductores en servicio (5a).** Cada ciclo de un vehículo tiene dos piernas, ida y regreso. Las piernas del corredor
son el doble del sentido más cargado, e incluyen las piernas vacías de reposición del sentido menos cargado:

$$
P = 2\,\max\bigl(\mathrm{desp}(r, d),\ \mathrm{desp}(r', d)\bigr).
$$

La Resolución 315 de 2013 exige un segundo conductor cuando el recorrido supera 8 horas entre origen y destino
[@mintransporte2013, art. 6]. Con $t_r$ el tiempo de recorrido de un sentido y $J_{ef}$ la jornada efectiva de conducción, la
tripulación por vehículo es

$$
k_r = \max\bigl(k_{\text{norma}}(t_r),\ \lceil t_r / J_{ef} \rceil\bigr), \qquad
k_{\text{norma}}(t_r) = \begin{cases} 2 & t_r > 8\ \text{h} \\ 1 & \text{en otro caso,} \end{cases}
$$

de modo que la norma es el mínimo y el segundo término garantiza que nadie maneja más de $J_{ef}$ en una pierna. Cada conductor
maneja $h_r = t_r / k_r \le J_{ef}$ horas por pierna (supuesto: el relevo que descansa a bordo no consume jornada). Como las
piernas son indivisibles, un conductor hace por día $L_r = \lfloor J_{ef} / h_r \rfloor \ge 1$ piernas, y los conductores en servicio son

$$
C_{\text{serv}} = \left\lceil \frac{k_r\, P}{L_r} \right\rceil. \tag{5a}
$$

Con los parámetros actuales ($J_{ef} = 7$ h): Bogotá–Cali tiene $t = 10$ h, $k = 2$, $h = 5$ h y $L = 1$; Bogotá–Sogamoso, $t = 4$ h,
$k = 1$, $h = 4$ h y $L = 1$; Pasto–Ipiales, $t = 1{,}5$ h, $k = 1$ y $L = \lfloor 7 / 1{,}5 \rfloor = 4$ (cálculo propio a partir de
`operacion.yaml`; coincide con las filas de `flota_por_corredor.csv`: p. ej. 71 despachos del sentido mayor en Bogotá–Cali el
2022-12-01 dan $P = 142$ y $C_{\text{serv}} = 2 \cdot 142 / 1 = 284$). Esto resuelve una observación de la verificación de la
normativa: con 10 horas de recorrido en Bogotá–Cali, la Resolución 315 **obliga** al segundo conductor y el modelo lo incluye
(`CA-2_verificacion.md` §9, C-8).

**Nómina diaria y semanal (5b).** Los conductores en servicio no son los conductores contratados: hay ausentismo $a$ y cada
conductor descansa $s$ días por semana. La **nómina diaria**, la columna `conductores` del contrato (núcleo §5.4), es la nómina
que haría falta si ese día se repitiera los siete días de la semana:

$$
C_{\text{nom}}(d) = \left\lceil \frac{C_{\text{serv}}(d)}{1 - a} \cdot \frac{7}{7 - s} \right\rceil. \tag{5b}
$$

Como la demanda cambia de un día a otro, la nómina que hay que tener **en la semana** es menor que el máximo de la nómina
diaria. Para una semana $w$ de lunes a domingo, la nómina semanal mínima es

$$
N^{*}(w) = \left\lceil \frac{\max\!\Bigl(\max_{d \in w} C_{\text{serv}}(d),\ \dfrac{\sum_{d \in w} C_{\text{serv}}(d)}{7 - s}\Bigr)}{1 - a} \right\rceil .
$$

El argumento es el de la construcción envolvente de McNaughton (1959) [@mcnaughton1959]. Con $n$ conductores efectivos, cada uno con
$s$ días libres por semana, hacen falta dos condiciones: $n \ge C_{\text{serv}}(d)$ en todo día (nadie trabaja dos veces el mismo día) y
$n\,(7 - s) \ge \sum_d C_{\text{serv}}(d)$ (el total de conductores-día cabe en los días trabajados). Son también suficientes: se
reparten los huecos libres $n - C_{\text{serv}}(d)$ de cada día, en orden y de forma envolvente, entre los conductores $0, 1, \dots, n-1,
0, 1, \dots$, y cada conductor termina con al menos $s$ días libres distintos (si $\sum_d \bigl(n - C_{\text{serv}}(d)\bigr) > s\,n$ algunos tienen más de $s$; la factibilidad no cambia). La prueba de la suite construye esos turnos y comprueba que
$N^{*}$ es factible y que $N^{*} - 1$ no lo es (`tests/test_operacion_m1.py`). La demostración vale con $a = 0$; con ausentismo, $N^{*}$ es una aproximación (se divide entre $1 - a$ y se redondea hacia arriba, pero los conductores efectivos son un entero). En los datos del ejemplo eso cambia una sola semana, la del 12 al 18 de diciembre de Bogotá–Cali, donde la fórmula da 368 y con conductores efectivos enteros harían falta 369 (cálculo propio a partir de `flota_por_corredor.csv`; verificación matemática de CA-10). En una semana incompleta (borde del horizonte
o días sin datos) $N^{*}$ es solo una cota inferior y se reporta aparte (`nomina_semanal.csv`, campo `semana_completa`).
<!-- revisar: Camila — comprueba que la atribución de la regla envolvente a @mcnaughton1959 corresponde al contenido del artículo; solo se verificaron sus datos bibliográficos (Crossref, 29-nov-2026). -->

### Calibración y validación

**Qué se calibra y con qué.** Todo lo que sale de los datos se calibra **solo con train** (en el YAML, `datos.fin_entrenamiento`
= 2022-12-31, [PROPUESTO] mientras no exista la partición final de AN-1) y con una ventana $W$ de los últimos dos meses de train
(`calibracion.meses_fraccion`, 2022-11-01 a 2022-12-31), para captar el régimen reciente. Con $f$ y $\mathrm{cap}_{ef}$ ya estimados:

$$
A_r = \sum_{d \in W} \frac{f(r)\,D(r, d)}{\mathrm{cap}_{ef}(r)}, \qquad
O_r = \sum_{d \in W} \mathrm{desp}^{\text{ORIGEN}}(r, d), \qquad
\rho^{*} = \frac{\sum_r A_r}{\sum_r O_r}, \qquad
m_r = \frac{A_r / O_r}{\rho^{*}} .
$$

$A_r$ son las cargas llenas que habrían hecho falta con ocupación de 100 % y $O_r$ los despachos de ORIGEN que de hecho salieron:
$A_r / O_r$ es la ocupación observada de la ruta, $\rho^{*}$ su promedio **ponderado por $O_r$** (porque $\sum A_r / \sum O_r = \sum_r \frac{O_r}{\sum O}\cdot\frac{A_r}{O_r}$) y $m_r$ la razón entre la ocupación de la ruta y $\rho^{*}$. La capacidad
de cada clase es la regla $\mathrm{cap}(j) = \min\bigl(\text{máx. del grupo},\ \max(\text{mín. del grupo},\ \lceil \text{máx. de pasajeros por despacho de ORIGEN en train} \rceil)\bigr)$, con los grupos del Decreto 1079 de 2015 (ver más abajo).
Resultado: $\rho^{*} = 0{,}6063$, que se redondea a $\rho = 0{,}61$ (con todo el train sería 0,5396) (`resumen.json`,
`calibracion.ocupacion_calibrada` y `ocupacion_calibrada_todo_train`). [[tab:m1-calibracion]] da el resto.

::: tabla m1-calibracion
Título: Parámetros calibrados con train por ruta: fracción de la demanda que sube en origen, capacidad efectiva y multiplicadores de ocupación
Fuente: `results/data/m1/operacion/resumen.json`, bloque `calibracion` (`fraccion_demanda_en_origen`, `fraccion_todo_train`, `capacidad_efectiva`, `multiplicador_ocupacion_por_ruta` y `multiplicador_ocupacion_por_corredor`). Ventana de calibración: 2022-11-01 a 2022-12-31.

| Ruta | f (ventana, 2 meses) | f (todo el train) | cap_ef (pasajeros) | m_r (por ruta) | m_c (por corredor) |
|---|---:|---:|---:|---:|---:|
| 11001-76001 (Bogotá→Cali) | 0,409 | 0,327 | 40,0 | 1,058 | 1,048 |
| 76001-11001 (Cali→Bogotá) | 0,482 | 0,444 | 40,0 | 1,038 | 1,048 |
| 11001-15759 (Bogotá→Sogamoso) | 0,317 | 0,417 | 34,8 | 0,461 | 0,545 |
| 15759-11001 (Sogamoso→Bogotá) | 0,425 | 0,404 | 35,7 | 0,640 | 0,545 |
| 52001-52356 (Pasto→Ipiales) | 1,000 | 0,983 | 14,5 | 1,346 | 1,335 |
| 52356-52001 (Ipiales→Pasto) | 0,989 | 0,957 | 14,9 | 1,324 | 1,335 |
:::

Dos lecturas. La fracción que sube en origen es 1 (o casi) en Pasto–Ipiales, que casi no tiene tránsito, y entre 0,32 y 0,48 en las
rutas con Bogotá. En Bogotá→Sogamoso cae de 0,417 con todo el train a 0,317 con la ventana de los dos últimos meses: es el
cambio de régimen del tránsito de noviembre de 2022 (sección de descriptivo). Y $m_r$ va de 0,46 a 1,35: Pasto–Ipiales viaja
más llena que la media ($m \approx 1{,}3$), Bogotá–Cali cerca de ella ($m \approx 1{,}05$) y las dos rutas de Sogamoso menos
(0,46 y 0,64).

**Validación fuera de ventana.** La prueba de la calibración repite todo (composición, capacidad, $f$, $\rho^{*}$, $m_r$) con datos
solo hasta 2022-10-31 y mide cuánto de los despachos de ORIGEN observados reproduce el modelo en noviembre y diciembre de 2022
([[tab:m1-validacion]]; `calibracion.validacion` en el YAML y `resumen.json`, `validacion_fuera_de_ventana`). Se comparan tres
variantes del multiplicador: $m = 1$ (ρ global), $m_r$ por ruta (la usada por defecto) y $m_c$ por corredor (igual en los dos
sentidos).

::: tabla m1-validacion
Título: Despachos de ORIGEN reproducidos por el modelo respecto de los observados, según la variante de ocupación (porcentaje del observado)
Fuente: `results/data/m1/operacion/resumen.json`, `calibracion.reproduccion_dentro_de_ventana` y `calibracion.validacion_fuera_de_ventana.reproduccion`. Dentro de la ventana: calibrado y medido en 2022-11-01 a 2022-12-31. Fuera: calibrado con datos hasta 2022-10-31 y medido en 2022-11-01 a 2022-12-31. Las tres últimas columnas son la suma sobre los días del máximo entre los dos sentidos del corredor, la cantidad que fija vehículos y conductores.

| Variante | Dentro de la ventana: total de despachos ORIGEN | Dentro: rango por ruta | Fuera de la ventana: total | Fuera: Bogotá–Sogamoso (suma de máximos diarios) | Fuera: Bogotá–Cali | Fuera: Pasto–Ipiales |
|---|---:|---:|---:|---:|---:|---:|
| ρ global (m = 1) | 100,4 % | 46,5–135,0 % | 108,0 % | 70,3 % | 106,7 % | 143,4 % |
| m por ruta (defecto) | 100,4 % | 100,3–100,9 % | 115,8 % | 171,4 % | 106,1 % | 104,1 % |
| m por corredor | 100,4 % | 84,9–117,9 % | 112,6 % | 135,2 % | 106,2 % | 104,0 % |
:::

Lo que muestra la [[tab:m1-validacion]]:

- **Dentro de la ventana**, las tres variantes reproducen el total (100,4 %); la diferencia está por ruta: con una sola $\rho$
  las rutas quedan entre 46,5 % y 135,0 %, con $m_r$ por ruta entre 100,3 % y 100,9 % y con $m_c$ por corredor entre 84,9 % y
  117,9 %. Esa es la razón de $m_r$, y también la limitación: dentro de la ventana esto es un ajuste, no una prueba.
- **Fuera de la ventana, ninguna variante domina.** En el total de despachos, la mejor es $\rho$ global (108,0 %), seguida de $m_c$
  (112,6 %) y $m_r$ (115,8 %). En el corredor Bogotá–Cali y en Pasto–Ipiales, $m_r$ y $m_c$ quedan entre 104,0 % y 106,2 %; $\rho$
  global da 106,7 % y 143,4 %. **En Bogotá–Sogamoso, el corredor con cambio de régimen, el error es grande con todas:** 70,3 %
  ($\rho$ global), 171,4 % ($m_r$) y 135,2 % ($m_c$). Por ruta, $m_r$ da entre 101,8 % y 107,8 % en cinco de las seis rutas y
  171,9 % en Bogotá→Sogamoso (`operacion.yaml`, nota de `ocupacion_objetivo`).
- Se conserva $m_r$ por ruta como valor por defecto (reproduce mejor cada sentido de las rutas estables) y se reporta $m_c$ como
  sensibilidad (`calibracion.multiplicador`).

La consecuencia es operativa: **la flota de Bogotá–Sogamoso queda sobredimensionada si el régimen reciente del tránsito no se
mantiene**, y la calibración con una ventana corta es sensible a un cambio de reporte o de demanda. Además, $\rho^{*}$ y $m_r$
incluyen el pico de diciembre de la ventana, así que describen más la ocupación de temporada alta que la de una semana
normal (`operacion.yaml`, limitaciones de `ocupacion_objetivo`).

### Normativa de jornada y de capacidad

Cada valor tomado de una norma se cita de su fuente primaria (Anexo, preguntas de negocio). La verificación de las citas, con el
texto de la norma abierto y fecha de consulta, está en `docs/investigacion/CA-2_verificacion.md` (consulta del 26-nov-2026) y la
versión corregida del informe en `docs/investigacion/CA-2_normativa_operacion.md` (con su «Fe de erratas»).

- **Jornada semanal.** La Ley 2101 de 2021 redujo la jornada máxima semanal de forma gradual hasta 42 horas: 47 horas al
  cumplirse dos años de su vigencia, 46 al tercero y, desde el cuarto, dos horas menos por año hasta llegar a 42 [@congreso2021, art. 3]. Las fechas de corte (15 de julio de 2023, 2024, 2025 y 2026) y la entrada en vigor de las 42 horas el 15-jul-2026
  salen del concepto 08SE20231203000000048585 y del comunicado del 15-jul-2026 del Ministerio del Trabajo
  <!-- TODO(cita): agregar a references.bib el concepto 08SE20231203000000048585 y el comunicado de MinTrabajo del 15-jul-2026 (CA-2_verificacion.md §1) -->.
  La operación que se planea es posterior a esa fecha; en el periodo de los datos regían 48 horas hasta el 14-jul-2023.
- **Jornada diaria y descanso.** La Ley 2466 de 2025, art. 11, que sustituye el art. 161 del Código Sustantivo del Trabajo, fija
  «ocho (8) horas al día» y 42 horas a la semana, distribuibles «de cinco (5) a seis (6) días a la semana, garantizando siempre el
  día de descanso» [@congreso2025, art. 11]. Rige desde el 25-jun-2025. Entre el 15-jul-2021 y el 24-jun-2025 el art. 161 vigente
  (Ley 2101, art. 2) no fija tope diario, por lo que no se cita la Ley 50 de 1990 para ese periodo (`CA-2_verificacion.md` §7).
- **Segundo conductor.** Resolución 315 de 2013, art. 6: más de ocho horas de recorrido entre origen y destino exigen un segundo
  conductor, y las empresas deben «garantizar los descansos necesarios» sin cifras [@mintransporte2013]. No fue derogada por la
  Resolución Única de Tránsito 20223040045295 de 2022 (art. 9.2.1) ni afectada por el Decreto 1079 de 2015 (art. 3.1.1); la
  vigencia se comprobó por ausencia en las dos normas compiladoras y por su aplicación reciente por el Ministerio
  (`CA-2_verificacion.md` §3). Es un límite de la verificación: no existe un compilado oficial de resoluciones.
- **No hallamos una norma que fije horas de conducción continua o diaria** para el transporte de pasajeros por carretera. Se
  revisó la Resolución 315, la Resolución Única de Tránsito de 2022, el Decreto 1079, el Código Nacional de Tránsito (Ley 769 de
  2002) y la Resolución 40595 de 2022 (que exige un programa de prevención de la fatiga, pero remite a la legislación). Rige la
  jornada laboral general más el segundo conductor (`CA-2_verificacion.md` §5). Una ausencia no se prueba de forma exhaustiva:
  el valor de 7 horas de conducción efectiva es un **supuesto** del equipo. El tope de 10 horas diarias del art. 56 del
  Decreto 1393 de 1970 existe y lo aplicó la Corte Suprema en 2004, pero su vigencia no se pudo verificar y **no se usa como
  fuente** (`CA-2_verificacion.md` §4).
- **Capacidad de los vehículos.** El Decreto 1079 de 2015, arts. 2.2.1.4.7.3 y 2.2.1.4.7.4 (que compilan el Decreto 171 de 2001),
  agrupa los vehículos por capacidad: Grupo A, de 4 a 9 pasajeros (automóvil, campero, camioneta); Grupo B, de 10 a 19
  (microbús); Grupo C, más de 19 (buseta, bus) [@presidencia2015]. Es un rango, no una capacidad; además, la norma no dice si
  incluye al conductor (el límite de 9 podría ser 8 con conductor incluido). La capacidad por clase es entonces un supuesto
  dentro del rango.

La jornada efectiva y el descanso se verifican contra la jornada semanal, pero el chequeo tiene un alcance limitado. Con $J_{ef} = 7$ h
y $s = 1$ día libre, $J_{ef}\,(7 - s) = 7 \cdot 6 = 42$ h, que cabe en el máximo de 42 horas semanales. **Ese tope acota solo las
horas de conducción**, y depende del supuesto de que el relevo a bordo no consume jornada. En Bogotá–Cali cada conductor va 10 h a
bordo por pierna: 5 h al volante y 5 h de relevo. Si el relevo contara como jornada, serían 10 h al día y 60 h a la semana, muy por
encima de 8 h diarias y 42 h semanales; el modelo no lo cuenta (`operacion.yaml`, nota de `jornada_efectiva_h`; ecuación (5a)).

La hora restante de la jornada diaria (8 h − 7 h) se supone pausa que no es tiempo a disposición del empleador; si lo fuera, serían
$8 \cdot 6 = 48$ h > 42 h (`CA-2_verificacion.md` §9, C-9). Decisión de Camila del 29-nov: el supuesto se mantiene, sin fuente que
lo resuelva, y si la pausa contara la jornada efectiva debería bajar (6 h de conducción más 1 h de pausa dan 7 h y $7 \cdot 6 = 42$ h);
se trata como sensibilidad en CA-6.

<!-- revisar: Camila — confirma que el relevo a bordo no consuma jornada (supuesto de la ec. 5a) y que la pausa no cuente; ambos supuestos fijan el cumplimiento de las 42 h semanales. -->

### Parámetros operativos

[[tab:m1-parametros]] resume los parámetros del archivo de configuración y su origen. Todo valor que no viene de una norma ni de
los datos está marcado como **supuesto** (`supuesto: true` en el YAML) con su justificación.

::: tabla m1-parametros
Título: Parámetros operativos de M1, su valor y su fuente o supuesto
Fuente: `configs/m1/operacion.yaml` (bloques `operacion` y `meta`). Las normas se citan de su fuente primaria y están verificadas en `docs/investigacion/CA-2_verificacion.md`. Los valores calibrados con train están en [[tab:m1-calibracion]].

| Parámetro (clave del YAML) | Valor | Fuente o supuesto |
|---|---|---|
| Ocupación objetivo $\rho$ (`ocupacion_objetivo`) | 0,61 | Supuesto; calibrado con train en 2022-11-01 a 2022-12-31 ($\rho^{*} = 0{,}6063$); sin norma hallada |
| Cuantil de la demanda (`cuantil`) | 0,9 | Supuesto: decisión de negocio; uno de los cuantiles del arnés (0,5; 0,75; 0,9; 0,95) |
| Horas de operación $H$ (`horas_operacion_h`) | 18 h por día | Supuesto; sin fuente oficial; `TODO(dato-faltante)`: horario real de despachos |
| Tiempo de ciclo $T_{\text{ciclo}}$ (`tiempo_ciclo_h`) | 22 h Bogotá–Cali; 9 h Bogotá–Sogamoso; 3,5 h Pasto–Ipiales | Supuesto; ida + regreso + alistamiento (22 = 2·10 + 2; 9 = 2·4 + 1; 3,5 = 2·1,5 + 0,5); igual en los dos sentidos; `TODO(dato-faltante)` |
| Tiempo de recorrido $t_r$ (`tiempo_recorrido_h`) | 10 h; 4 h; 1,5 h (mismo orden) | Supuesto; sin fuente oficial (INVÍAS no se pudo abrir); `TODO(dato-faltante)` |
| Jornada efectiva de conducción $J_{ef}$ (`jornada_efectiva_h`) | 7 h por conductor y día | Supuesto; no hay norma de horas de conducción; ver la limitación sobre la hora de pausa |
| Jornada máxima diaria (`jornada_max_diaria_h`) | 8 h | Ley 2466 de 2025, art. 11 [@congreso2025]; rige desde el 25-jun-2025 |
| Jornada máxima semanal (`jornada_max_semanal_h`) | 42 h | Ley 2101 de 2021, art. 3 [@congreso2021] y Ley 2466 de 2025, art. 11 [@congreso2025]; 42 h desde el 15-jul-2026 |
| Umbral del segundo conductor (`umbral_segundo_conductor_h`) | 8 h de recorrido | Resolución 315 de 2013, art. 6 [@mintransporte2013] |
| Días de descanso por semana $s$ (`dias_descanso_semana`) | 1 | Ley 2466 de 2025, art. 11 [@congreso2025]; el valor es una decisión de modelado dentro de lo que la norma permite |
| Ausentismo $a$ (`ausentismo`) | 0,09 | Supuesto; sin cifra oficial para conductores; orden de magnitud del único dato hallado (9,18 %, no representativo) |
| Capacidad por clase $\mathrm{cap}(j)$ (`capacidad_pasajeros`) | AUTOMOVIL 5; BUS 40; BUSETA 30; CAMIONETA 9; CAMPERO 9; MICROBUS 19 | Supuesto dentro del rango de grupo del Decreto 1079 de 2015, arts. 2.2.1.4.7.3–4 [@presidencia2015]; máximo observado de pasajeros por despacho de ORIGEN en train, acotado al rango |
| Costo de un pasajero sin atender y de un vehículo-día sobrante | 1,0 y 1,0 (relativos) | Supuesto; no hay fuente oficial de costos; solo importa su razón (pregunta 3) |
:::

Dos de los supuestos pesan más de lo que parece. Primero, los tiempos de ciclo y de recorrido son del equipo y fijan $v(r)$
y $k_r$: con $T_{\text{ciclo}} = 22$ h, el corredor Bogotá–Cali necesita 1,22 vehículos por despacho diario. Segundo, las
capacidades por clase se acotan al rango del decreto con el máximo observado de pasajeros por despacho, que es una cota baja de
la capacidad física y sensible a atípicos (por ejemplo, el máximo de BUS, 40, lo fija un solo día alto; `operacion.yaml`, notas
de `por_clase`). Ambos entran en el análisis de sensibilidad.

### Ejemplo de dimensionamiento con demanda observada

Mientras no están los pronósticos, el modelo se ejecutó con la **demanda observada** de diciembre de 2022, un mes de train con fin
de año (`configs/m1/operacion.yaml`, `ejemplo.mes`). Es un **ejemplo con demanda observada, no un pronóstico** y no responde a
ninguna pregunta de negocio: sirve para ver la forma de las salidas ([[fig:m1-flota-ejemplo]]).

::: figura m1-flota-ejemplo
Título: Flota y conductores requeridos por día en diciembre de 2022 (EJEMPLO con demanda observada, no es pronóstico)
Fuente: Elaboración propia a partir de `results/data/m1/operacion/flota_por_corredor.csv` y `nomina_semanal.csv` (modelo de `src/m1_demanda/operacion.py`, parámetros de `configs/m1/operacion.yaml`); figura generada por `src/viz/figs_m1_operacion.py` en `blog/docs/figures/m1/m1_flota_conductores_ejemplo.png`. La línea discontinua es la nómina semanal mínima N* máxima entre las semanas completas.
![Seis paneles, tres corredores en columnas: arriba los vehículos por día y abajo los conductores en servicio, la nómina diaria y la nómina semanal mínima en diciembre de 2022](figures/m1/m1_flota_conductores_ejemplo.png)
:::

Con la demanda observada de ese mes, el máximo diario es de 123 vehículos en Bogotá–Sogamoso, 112 en Bogotá–Cali y 41 en
Pasto–Ipiales, y la nómina diaria máxima, de 629, 467 y 135 conductores (`resumen.json`, `maximo_diario_por_corredor`). Los
conductores en servicio máximos son 490, 364 y 105. [[tab:m1-semanas-ejemplo]] da el
máximo de vehículos por día y la nómina semanal mínima $N^{*}$ de cada semana.

::: tabla m1-semanas-ejemplo
Título: Máximo de vehículos por día y nómina semanal mínima N* (conductores) por semana de diciembre de 2022, EJEMPLO con demanda observada
Fuente: `results/data/m1/operacion/flota_por_corredor.csv` (máximo de `vehiculos` por semana de lunes a domingo) y `nomina_semanal.csv` (`nomina_semanal`). Cada celda: vehículos máximos / N*. Las semanas del 5 al 25 de diciembre son completas; la última tiene 6 días (hasta el 31 de diciembre) y su N* es una cota inferior. La semana del 28-nov al 4-dic (4 días) no se muestra.

| Corredor | 5–11 dic | 12–18 dic | 19–25 dic | 26–31 dic (6 días) |
|---|---:|---:|---:|---:|
| Bogotá–Sogamoso | 76 / 355 | 94 / 414 | 101 / 442 | 123 / 539 (cota inferior) |
| Bogotá–Cali | 97 / 375 | 98 / 368 | 112 / 400 | 107 / 383 (cota inferior) |
| Pasto–Ipiales | 38 / 108 | 41 / 116 | 39 / 110 | 37 / 103 (cota inferior) |
:::

Lo que muestra el ejemplo:

- **Los picos están en las semanas de fin de año, pero no en la misma semana en los tres corredores.** En Bogotá–Sogamoso, $N^{*}$
  pasa de 355 (5–11 dic) a 442 (19–25 dic) y a una cota inferior de 539 en la semana del 26 al 31 de diciembre, que no es completa
  y por eso no entra al máximo de 442 que marca la línea de la figura (`resumen.json`: 442 en semanas completas, 539 como cota
  inferior); allí la última semana, incompleta, es la que más exige. En Bogotá–Cali el pico es la semana del 19 al 25 (400) y su
  cota de la última semana (383) queda por debajo. En Pasto–Ipiales el pico de $N^{*}$ (116) y de vehículos (41) cae en la semana
  del 12 al 18 de diciembre, y el resto de las semanas va de 103 a 110 (`nomina_semanal.csv`).
- **El dimensionamiento sigue la demanda de cada día.** En Bogotá–Cali la flota baja a 53 vehículos el 24 de diciembre, a 59 el 25
  y a 49 el 31, frente a 112 el 23 de diciembre; la demanda observada cae esos días en los tres corredores.
- **El modelo reproduce los despachos observados con un sesgo hacia arriba.** En el mes de ejemplo, el total modelado es 103,1 % de
  los despachos de ORIGEN observados (22 493 frente a 21 825); por ruta, entre 99,2 % y 106,2 %, salvo Bogotá→Sogamoso (113,4 %)
  (`resumen.json`, `reproduccion_despachos_ejemplo`). El 113,4 % es el mismo cambio de régimen de la validación.

### Respuestas a las preguntas de negocio

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) -->

**Pregunta 1. Dimensionamiento de flota.** ¿Cuántos despachos y cuántos vehículos se necesitan por ruta y por día en los próximos
30 días? La fórmula y la justificación de cada término están en las ecuaciones (1) a (4): capacidad efectiva por clase, ocupación
objetivo por ruta, vueltas fraccionarias y flota del corredor por el sentido más cargado. **Las cifras de los 30 días de
prueba son un resultado pendiente** y se llenan con los pronósticos de AN-5.

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — tabla de despachos y vehículos por ruta y día para los 30 días de test (results/data/m1/negocio/flota_30d.csv) y figura de flota por día. -->

Lo que se puede decir ya, sin números de pronóstico: la sensibilidad a un error de ±10 % en la demanda y al parámetro más
influyente sale de `results/data/m1/negocio/sensibilidad.csv`, que todavía no existe. Antes de la corrida se sabe que, sin
considerar los techos, los despachos son proporcionales a la demanda y a $f$ e inversamente proporcionales a la capacidad efectiva y a $\rho_r$ (ecuación (2)); los despachos **no** dependen de $T_{\text{ciclo}}$ ni de $H$. Solo los vehículos dependen además, de forma proporcional, de $T_{\text{ciclo}}$ e inversa de $H$ (ecuaciones (3) y (4)). Así, ±10 % en la demanda
mueve la flota en ±10 % aproximadamente, y +10 % en $\rho$ la baja 9,1 %. **Qué parámetro afecta más es una cuestión empírica que
el análisis de sensibilidad responderá**: los techos, el tope $\rho_r \le 1$ y las diferencias entre rutas rompen esa igualdad.

**Pregunta 2. Conductores.** ¿Cuántos conductores requiere esa flota, considerando jornada máxima, descansos y ausentismo? Se
calculan con las ecuaciones (5a) y (5b), con la jornada del art. 11 de la Ley 2466 de 2025 [@congreso2025], el descanso semanal,
el segundo conductor de la Resolución 315 de 2013 [@mintransporte2013] y un ausentismo supuesto de 0,09 ([[tab:m1-parametros]]).
En el ejemplo de diciembre de 2022 con demanda observada, la nómina semanal mínima de las semanas completas llega a 442, 400 y
116 conductores en Bogotá–Sogamoso, Bogotá–Cali y Pasto–Ipiales ([[tab:m1-semanas-ejemplo]]). **La nómina de los 30 días de
prueba es un resultado pendiente.** Una advertencia: la tripulación depende del tiempo de recorrido, que es un supuesto del equipo. Con
$t = 10$ h en Bogotá–Cali, $k = 2$ y $L = 1$, así que cada despacho del sentido más cargado exige 4 conductores en servicio
(284 con 71 despachos el 2022-12-01).

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — nómina de los 30 días de test (negocio/flota_30d.csv, negocio/nomina_semanal.csv) -->

**Pregunta 4. Temporada alta.** Para la próxima temporada alta del horizonte de prueba, ¿cuántos vehículos y conductores
adicionales se requieren frente a una semana normal, y se recomienda flota propia, arrendada o convenios?

*Cuántos adicionales.* Se calcula como la diferencia entre el dimensionamiento de la semana alta y el de una semana normal con los mismos
parámetros. El ejemplo anterior muestra el orden de magnitud con demanda observada de 2022, no con un pronóstico: entre la
semana del 5 al 11 y la del 19 al 25 de diciembre, la nómina semanal mínima sube de 355 a 442 en Bogotá–Sogamoso (+24,5 %), de 375 a
400 en Bogotá–Cali (+6,7 %) y de 108 a 110 en Pasto–Ipiales (+1,9 %) ([[tab:m1-semanas-ejemplo]]; cálculo propio). El último origen
del arnés (2023-12-01) hace que el test cubra diciembre de 2023 y el fin de año
(núcleo §5.3).

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — vehículos y conductores adicionales de la temporada alta de prueba frente a una semana normal (flota_30d.csv, variante q0.9), y temporada alta del test elegida. -->

*Marco legal de las tres opciones.* El mapeo de las tres figuras a la normativa es una decisión de Camila del 27-nov
(`docs/investigacion/CA-6_costos_flota.md`, «Fe de erratas» y decisiones):

- **Propia** es flota propia o vinculada, hasta la capacidad transportadora máxima fijada a la empresa. Un vehículo propio se
  entiende vinculado sin contrato; al menos el 3 % de la capacidad transportadora mínima debe ser de propiedad de la empresa o de
  sus socios; y la máxima no puede exceder la mínima en más de 20 % (arts. 2.2.1.4.7.1, 2.2.1.4.7.2 y 2.2.1.4.8.3 del Decreto 1079
  de 2015) [@presidencia2015]. El tope que ata es la capacidad máxima fijada por el Ministerio, que puede ser menor que mínima + 20 %,
  y el parque no puede salirse de ese límite sin un trámite que no es de temporada.
- **Arrendada** es, en este marco legal, un contrato con una empresa de transporte de servicio especial en periodos de alta
  demanda, que puede «suplir las necesidades de parque automotor» de las empresas de pasajeros por carretera (art. 2.2.1.6.3.5 del
  Decreto 1079, modificado por el art. 7 del Decreto 1048 de 2026) [@presidencia2015; @presidencia2026], con la planilla de
  despacho de la empresa de carretera y el reporte del contrato a la Supertransporte y al Ministerio. La Resolución 264 de 2020, art. 8,
  fija cinco periodos de alta demanda distintos: Semana Santa; del 5 de junio al 31 de julio; la semana de receso escolar de octubre;
  del 10 de diciembre al 15 de enero; y los puentes festivos [@mintransporte2020, art. 8] (`CA-6_verificacion.md`, V-7). Los arts. 6 y 7 fijan el contenido y el reporte del contrato. En el Capítulo 4 del Decreto 1079 no se
  encontró una figura de arriendo simple entre empresas de carretera (solo aparece el arrendamiento financiero), lo que es una
  ausencia dentro de lo buscado y no una prohibición (`CA-6_verificacion.md`, V-8).
- **Convenio** es una figura estable: un convenio de colaboración empresarial autorizado por el Ministerio entre empresas
  habilitadas, sobre servicios ya autorizados a alguna de ellas (art. 2.2.1.4.6.8 del Decreto 1079), con vigencia de hasta dos
  años y sobre la ruta completa [@presidencia2015; @mintransporte2020, arts. 3 a 5]. No es un refuerzo de pico.

La copia de la Resolución 264 de 2020 es un escaneo firmado y la fecha del acto no es legible, por lo que su fecha y vigencia
exacta quedan como <!-- TODO(cita): fecha del acto y vigencia de la Resolución 264 de 2020 en el normograma de MinTransporte (CA-6_verificacion.md, V-7) --> pendiente; su vigencia en 2026 se infiere de que el Decreto 1048 de 2026 la cita.

*Recomendación.* No hay cifras oficiales de costo en pesos de un vehículo-día, un alquiler o un convenio: la investigación
de CA-6 no encontró fuente oficial, y por eso los costos del modelo son relativos (1,0 y 1,0) y esta sección **no da cifras en
pesos**. La recomendación entre propia, arrendada y convenio se formula con los vehículos adicionales de la temporada alta, el
tope de capacidad fijada y la duración de la alta demanda, con supuestos explícitos.

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — recomendación propia / arrendada / convenio con los vehículos adicionales de la temporada alta de prueba y la sensibilidad. Debe respetar: ese marco legal; sin cifras de costo en pesos. -->

### Limitaciones

El Anexo pide discutir tres limitaciones. [[tab:m1-limitaciones]] las resume con lo que ya se puede decir con datos; las discusiones con los
pronósticos están pendientes.

::: tabla m1-limitaciones
Título: Limitaciones del enunciado, qué dicen los datos y cómo las trata el modelo
Fuente: Anexo del enunciado (Módulo 1, «Limitaciones que deben discutir»); `results/data/m1/eda/hallazgos.json`; `results/data/m1/operacion/resumen.json`, `flota_por_corredor.csv`; `configs/m1/operacion.yaml`.

| Limitación | Qué dicen los datos | Cómo la trata el modelo | Pendiente |
|---|---|---|---|
| Pasajeros que suben en la vía, no en la terminal de origen | La serie suma origen y tránsito: la mayoría de los pasajeros de las rutas con Bogotá se reportan en terminales de tránsito (52,9 % a 72,7 %), no en la de origen; los que suben fuera de una terminal no aparecen | $f(r)$ separa la demanda que sube en origen (0,32 a 1,00); los despachos de tránsito no generan flota nueva | Cuantificar cuánta demanda no registrada hay: no se puede con estos datos |
| El regreso de cada ruta es otra serie | Cada sentido tiene su demanda; en el ejemplo de diciembre de 2022 el sentido de ida manda en 29 de 31 días en Bogotá–Sogamoso, en 22 en Bogotá–Cali y en 13 en Pasto–Ipiales (empates a favor de la ida) | Ecuaciones (4) y (5a): la flota la fija el sentido más cargado y las piernas del sentido menos cargado son vacías; las dos filas de un corredor no se suman | Medir cuántos vehículos se sobrestimarían si se sumaran los sentidos |
| La demanda observada está limitada por la oferta | $\rho$ observada mide la carga media de los despachos que salieron; si no había sillas, ese pasajero no aparece. Los máximos de pasajeros por despacho (cota baja de la capacidad física) y la ocupación calibrada incluyen el pico de diciembre | $\rho$ y $m_r$ son supuestos calibrados con train; se estudian por sensibilidad | Estimar cuánta demanda se pierde: no se puede con estos datos |
:::

- **Pasajeros que suben en la vía.** El Anexo supone que los datos registran a los pasajeros que abordan en la terminal de
  origen. Los datos de M1 incluyen también a los que abordan en terminales en tránsito (descripción literal de la variable
  `pasajeros`: «Las terminales en tránsito sólo deben reportar los pasajeros que abordaron el vehículo en dicha terminal»), pero
  no a quienes suben en la vía fuera de una terminal. Esa demanda no se observa ni se puede estimar con estos datos, así
  que el pronóstico y la flota son una cota inferior de la demanda real de la ruta.
- **Sentido de regreso.** El regreso es otra serie, y el modelo la incorpora en tres lugares: los vehículos se comparten en un
  corredor (la ecuación (4) toma el máximo y no la suma), el ciclo de un vehículo incluye la ida y el regreso (ecuación (3)) y
  los conductores se cuentan por piernas con las piernas vacías de reposición del sentido menos cargado (ecuación (5a)). La
  asimetría es real: los despachos de ORIGEN observados en diciembre de 2022 en Bogotá–Sogamoso suman 4 106 de ida frente a 3 632
  de regreso (`resumen.json`, `reproduccion_despachos_ejemplo`); el modelo da 4 656 y 3 602 (`flota_por_corredor.csv`), así que sobreestima
  la ida (113,4 %) y exagera la asimetría.
- **Demanda limitada por la oferta.** Si no hay sillas, el pasajero no aparece en los datos: la demanda observada es una
  cota inferior de la demanda latente, y la ocupación observada, una ocupación de los despachos que salieron, no la que habría con más
  oferta. Dimensionar con la ocupación calibrada reproduce la oferta pasada y no necesariamente la necesidad. El cuantil alto
  (0,9) es una forma de mitigar parte de este sesgo, y la sensibilidad a $\rho$ permite ver cuánto cambia la flota si el
  supuesto falla.

<!-- pendiente: Camila (CA-6, con los pronósticos de AN-5) — discusión con datos de las tres limitaciones usando los pronósticos de test y la sensibilidad. -->
