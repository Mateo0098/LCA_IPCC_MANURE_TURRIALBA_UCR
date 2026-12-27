# Decisiones metodológicas del TFG

## 1. Propósito del documento

Este documento interno registra decisiones metodológicas validadas por el investigador para el TFG sobre el análisis de ciclo de vida del manejo de estiércol bovino en la lechería de la Sede del Atlántico de la Universidad de Costa Rica. Estas decisiones deben conservarse en futuras regeneraciones documentales y ejecuciones del modelo, salvo que el investigador autorice expresamente una modificación posterior. Este archivo no sustituye la metodología académica de la tesis.

## 2. Unidad funcional

- La unidad funcional es **1 kg de estiércol fresco manejado**.
- El flujo anual común de referencia es aproximadamente 26 278,7 kg de estiércol fresco/año; la precisión completa se conserva internamente para los cálculos.
- El flujo anual representa la escala operacional utilizada para anualizar el inventario; no redefine la unidad funcional.
- No debe describirse la unidad funcional como estiércol únicamente recolectado ni como 1 kg/año.

## 3. Fuente operativa Sánchez-Romero y Brenes-Gamboa (2026)

Sánchez-Romero y Brenes-Gamboa (2026) estudiaron la misma lechería de la Sede del Atlántico de la Universidad de Costa Rica evaluada en este TFG. Los parámetros operativos publicados utilizados son:

- peso vivo promedio: 396,6 kg/animal;
- población media: 18 vacas en ordeño;
- permanencia aproximada en sala: 3,5 h/día;
- estiércol fresco recolectado: 2,7 kg/animal;
- estiércol fresco recolectado total: 17 525,1 kg/año;
- agua de lavado: 686,5 L/día, equivalente a 250 572,5 L/año.

Los 17 525,1 kg/año representan el estiércol efectivamente recolectado durante las actividades de ordeño, no la excreción fisiológica total diaria.

## 4. Supuesto de generación de estiércol

El artículo citado refiere bibliográficamente un intervalo de producción diaria de estiércol equivalente al 7–10 % del peso vivo. El presente TFG adoptó el límite inferior de 7 % como supuesto conservador para evitar sobreestimar una fracción no medida directamente.

El balance derivado produjo aproximadamente 33,31 % de estiércol remanente y 66,69 % de estiércol recolectado. Estas fracciones no son mediciones directas realizadas por Sánchez-Romero y Brenes-Gamboa (2026); son estimaciones metodológicas del TFG.

## 5. Realidad operativa y balance entre escenarios

El Escenario A representa la operación habitual observada en la lechería. Parte
del estiércol se recoge con pala y la fracción paleada sigue la secuencia A1:
Precomposteo → A2: Lombricompostaje. El remanente que permanece en el piso se
incorpora al agua de lavado; las aguas verdes resultantes llegan mediante el
sistema de drenaje o canal a la tanqueta, donde se almacenan en A3 antes de su
aplicación en A4. La tanqueta cumple la función de almacenamiento. El cañón VAIA,
accionado por el tractor, cumple la función distinta de aplicar el efluente al
campo.

El Escenario A mantiene dos corrientes físicamente separadas:

- la fracción paleada, correspondiente a 17 525,1 kg/año de estiércol fresco,
  ingresa a A1: Precomposteo y la masa resultante continúa hacia A2:
  Lombricompostaje;
- la fracción no paleada o remanente, correspondiente a 8 753,625181 kg/año,
  permanece en el piso, se incorpora al agua de lavado y continúa hacia A3:
  Almacenamiento de aguas verdes y A4: Aplicación de aguas verdes en campos de
  pastoreo;
- la suma corresponde al flujo común de 26 278,725181 kg/año.

El drenaje producido durante A1 no se representa como un flujo hacia A3. La
corriente de aguas verdes procede del estiércol no paleado que permanece en el
piso y se incorpora al lavado.

En el Escenario B, el 100 % del flujo común de 26 278,725181 kg/año ingresa a B1: Almacenamiento de purines. Ambos escenarios representan alternativas para el mismo flujo anual de referencia.

El Escenario B no corresponde a la operación habitual permanente, pero tampoco
es una construcción puramente hipotética. Para obtener su condición
representativa se modificó temporalmente la operación: se suspendió la
desviación normal del sólido hacia precomposteo y lombricompostaje, el estiércol
paleado se dirigió a la tanqueta y el remanente del piso se incorporó mediante
lavado. Los purines así generados y acumulados fueron observados y muestreados.
Las campañas de aguas verdes y purines ocurrieron en momentos distintos usando
la misma tanqueta; no representan contenidos simultáneos. B1 representa el
almacenamiento y B2 la aplicación con el mismo conjunto tractor–cañón utilizado
para A4.

## 6. Representación de A1, A2, A3 y B1

### A1: Precomposteo

A1 representa el precomposteo del estiércol paleado durante aproximadamente
tres a cuatro semanas. La duración habitual comunicada varió entre 21 días y
cerca de un mes; por tanto, cuatro semanas constituye una descripción
representativa y no una medición instrumentada ni un seguimiento exacto de 28
días. La pila permanece sin volteo
mecánico y sin aireación forzada. Durante esta etapa existe pérdida de humedad y
drenaje. El drenaje no dispone de una infraestructura estable de tratamiento y,
para la frontera del sistema modelado, termina depositándose sobre el suelo
agrícola o matorral adyacente. La recolección ocasional en recipientes no se
considera una operación representativa.

Se aprueba `Composting – Passive Windrow` como proxy de la categoría IPCC más
próxima a estas condiciones. La selección no afirma que el manejo real
constituya literalmente un windrow. Para vaca lechera se adoptan los siguientes
factores IPCC:

- MCF = 2,5 % para CH₄;
- EF3 = 0,005 kg N₂O-N/kg N para N₂O directo;
- FracGasMS = 0,45 únicamente como benchmark IPCC y control QA/QC de orden de
  magnitud;
- FracLeachMS = 0,04 para el N perdido mediante lixiviación o escorrentía.

Estos factores no se multiplican por `28/365` ni por otro ajuste lineal de
duración. FracGasMS no genera una segunda masa física de volatilización ni se
utiliza para calcular el N₂O indirecto objetivo. El precursor de EF4 es
exclusivamente `NH₃-N_explícito + NOx-N_explícito`.

FracLeachMS = 0,04 se interpreta como la fracción de N que abandona el sistema
de manejo A1 mediante drenaje, lixiviación o escorrentía:

`N_drenaje_A1 = N_manejado_A1 × FracLeachMS`

Ese N no se convierte directamente a NO₃⁻. Debido a que el drenaje termina
depositándose sobre el suelo agrícola o matorral adyacente, se representa como
una entrada de N al compartimento suelo. La secuencia física aprobada es:

`N_A1 → FracLeachMS → N_drenaje_A1 → suelo`

Una vez incorporado al suelo, el N del drenaje debe pasar al mismo marco IPCC
de suelos gestionados que se utiliza para representar otras entradas de N al
suelo. La secuencia metodológica objetivo es:

`N_drenaje_A1 → entrada de N al suelo → lixiviación/escorrentía IPCC desde suelo → N_lixiviado_suelo → conversión estequiométrica a NO₃⁻ → flujo explícito de NO₃⁻ en el ICV → caracterización EF 3.1`

### A2: Lombricompostaje

A2 comienza después de A1, cuando el material precompostado ingresa a las camas.
La operación regular dura aproximadamente 13 semanas, excluidas las tres a
cuatro semanas anteriores de precomposteo. Vargas Sarmiento (2023, sección
5.2.2.1, p. 14; sección 6.1.3, p. 25) documentó en el mismo lombricario un
procesamiento de 13 semanas desde la siembra de las lombrices y precisó que ese
lapso permitía procesar toda la boñiga. La condición regular se conserva además
como confirmación del investigador para el sistema estudiado.

Las 13 semanas son una duración operativa y contextual. No multiplican ni
escalan factores IPCC, EMEP/EEA o Komakech. El material muestreado en el presente
TFG fue estiércol precompostado listo para alimentar las lombrices, no
lombricompost terminado; no se tomó una muestra del producto final de A2.

## 15. Caracterización EF 3.1 e inventario operativo

Environmental Footprint 3.1 es el único método activo de caracterización de las
emisiones directas del modelo. Se aplican cambio climático (kg CO₂-eq),
eutrofización terrestre (mol N-eq) y eutrofización marina (kg N-eq). El CH₄ del manejo se
representa como biogénico; N₂O como masa molecular; NH₃ y NOx como NO₂ se
asignan al aire; NO₃⁻ se asigna a agua dulce como receptor continental final.

### Régimen de lavado y vaciado

Se adopta como referencia de lavado el régimen de Sánchez-Romero y
Brenes-Gamboa (2026, DOI 10.15517/6135ky76) para la misma lechería entre
mayo de 2022 y mayo de 2023: 686,5 L diarios, dos lavados diarios, 8,1 min
por lavado y 365 días de modelado. La base por evento de los 8,1 min se
interpreta mediante la metodología, la ecuación 1 y los cuadros 1 y 3.
El volumen diario ya incluye los lavados y se anualiza una sola vez.
El agua es pluvial y se almacena en un reservorio existente.

El tiempo de lavado aproxima el funcionamiento efectivo de la bomba como
supuesto del estudio. La publicación aporta tiempos de lavado y volúmenes,
mientras la placa observada aporta 1,50 kW nominales de eje. La potencia
eléctrica estimada es 1,875 kW con eficiencia supuesta de 0,80. La referencia
resulta en 730 lavados, 98,55 horas de bomba y 184,78125 kWh al año por
escenario. La publicación carece de mediciones directas de electricidad,
potencia activa u horas de motor. El régimen publicado reconstruye la
operación histórica y su representatividad para 2026 es limitada. El
régimen de dos lavados cada tres días y siete minutos por lavado comunicado
en campo en 2026 se conserva para sensibilidad.

El vaciado y la aplicación conservan un ciclo independiente de tres días y
30 minutos de tractor por vaciado, con 182,5 L/año de diésel en A4 o B2.
El cañón usa la potencia del tractor. Esa anualización procede del régimen
comunicado en campo, separado de la frecuencia diaria usada para el bombeo.
Los escenarios representan alternativas completas.

### Tratamiento aprobado de recursos energéticos mediante IMN

La fuente documental oficial consultada directamente es
`Academic_documents/references/FactoresEmision-GEI-2026.pdf`. En la taxonomía
académica del inventario corresponde a una fuente secundaria de tipo oficial,
no a evidencia primaria levantada específicamente para el TFG.
Se preserva la discrepancia editorial: portada 16.ª edición, 2026; encabezados
de las páginas interiores 2–10, 15.ª edición / 2025. La identificación
bibliográfica principal sigue la portada y declara la divergencia interior en
una nota. Los factores y metadatos residen únicamente en
`processed/acv_factores_imn_recursos_operativos.csv`, incluyendo páginas,
categorías, unidades originales, incertidumbres y hash del PDF. ND no significa cero.

- Electricidad: factor de **consumo 2025 = 0,0415 kg CO₂-eq/kWh** (p. 4), último
  año disponible en esta copia, aplicado al consumo estimado con el régimen
  de lavado de referencia. El año del factor corresponde a la electricidad
  nacional y el periodo de la actividad se documenta por separado. El agregado
  se aplica directamente al cambio climático.
- Diésel: CO₂ general por combustible **2,613 kg/L** (p. 3); CH₄ **0,382 g/L**
  (p. 3) y N₂O **0,02442 g/L** (p. 4), categoría **Residencial y agrícola/Diésel**.
  Esta última es un proxy sectorial aprobado para la operación agrícola del
  Massey Ferguson 6711 con toma de fuerza 540E y cañón. No implica una categoría
  literal «tractor agrícola» en el IMN. Transporte terrestre sin catalizador se
  descarta para el modelo principal: el transporte vial no está en la frontera
  y no se acreditó la condición sin catalizador. No se implementa sensibilidad.
- Ruta del diésel: litros → kg CO₂ fósil, kg CH₄ fósil y kg N₂O molecular → EF 3.1.
  Los factores físicos en g/L se dividen entre 1000 para obtener kg. Se aplican
  CF de CO₂ fósil=1, CH₄ fósil=29,8 y N₂O=273. CH₄ biogénico del manejo conserva
  27. La identidad del flujo elemental evita mezclar orígenes con igual fórmula.
  CO₂ fósil y CH₄ fósil se verifican en JRC130796, sección 3.1, tabla 3, p. 9
  (https://publications.jrc.ec.europa.eu/repository/bitstream/JRC130796/JRC130796_01.pdf).
  No se utilizan los GWP IMN 1/28/265 para caracterizar el diésel canónico.

El total climático suma tres contribuciones disjuntas: manejo EF 3.1,
electricidad agregada IMN y diésel físico IMN caracterizado con EF 3.1. Se conserva
el subtotal del manejo y se muestra además el subtotal energético y la
normalización por la misma unidad funcional. No se duplica N₂O ni se añaden
NOx, NH₃, SO₂, partículas u otras categorías energéticas sin fuente y decisión.

La electricidad atribuye al consumo emisiones de generación externa a la finca;
la frontera no significa «solo emisiones dentro de la finca». Se excluye el
modelado completo mediante ecoinvent de extracción/producción de combustible,
refinación, infraestructura y transporte/distribución aguas arriba, así como
las cadenas completas de fondo eléctrico. No se añaden créditos ni cargas de
etapas posteriores a A2 mediante esta decisión.

Python sigue siendo la fuente de verdad del inventario, cálculo y normalización.
SimaPro se utiliza como herramienta externa de verificación independiente/QA-QC
de la caracterización EF 3.1 de emisiones elementales, sin reconstruir el ACV,
sin reimportar un total y sin caracterizar como CO₂ elemental la electricidad
IMN agregada. La verificación comienza con casos unitarios y continúa, cuando las
identidades sean comparables, con las mismas cantidades elementales de la corrida
Python vigente. Una discrepancia exige revisar identidad, compartimento, unidad,
versión, configuración, conversión y redondeo antes de modificar Python. El
protocolo operativo reside en `docs/PROTOCOLO_QA_QC_SIMAPRO_EF31.md`.

Para el cierre de M3, Mateo aprobó reutilizar la evidencia de la sesión del
7 de octubre de 2026, que se ejecutó únicamente con M1–M2. La continuidad del
algoritmo, los nueve factores, las unidades y las correspondencias permite
cotejar internamente los seis subtotales M3 con los factores observados en
octubre. El control incluye las emisiones elementales del diésel y excluye la
electricidad IMN agregada. Esta decisión sustituye la repetición agregada
prevista históricamente y la dependencia de cierre citada en la sección 9.
Los registros de la sesión se usan solo en pruebas. El inventario M3 se evaluó
en Python y el control cubre únicamente la caracterización. Todo cambio
material del método, algoritmo, factores, unidades o correspondencias exige
reevaluar la aplicabilidad del contraste.

FracLeachMS y la fracción de lixiviación o escorrentía del modelo IPCC de
suelos representan fronteras físicas sucesivas y no deben confundirse.
FracLeachMS determina cuánto N sale del sistema de manejo de estiércol A1 y
llega al suelo. El parámetro de suelos determina posteriormente qué fracción
del N ya depositado abandona el suelo por lixiviación o escorrentía. Esta
secuencia no aplica dos veces una misma pérdida: el NO₃⁻ del ICV se deriva
únicamente de la segunda pérdida, desde el suelo, y no directamente del 4 % que
sale de A1.

Esta representación es coherente con la frontera de A4 y B2: en A1 el N llega
al suelo mediante una descarga incidental de drenaje, mientras que en A4 y B2
llega mediante la aplicación deliberada de efluentes. Una vez introducido en
el suelo, la lixiviación o escorrentía se representa mediante el marco IPCC de
suelos gestionados. Esta equivalencia de frontera no implica que los líquidos
tengan composición química idéntica ni que el drenaje de A1 haya sido
caracterizado químicamente.

### A3 y B1: manejo del estiércol

A3: Almacenamiento de aguas verdes y B1: Almacenamiento de purines se
representan como `Liquid/Slurry without natural crust`, no como `Uncovered
Anaerobic Lagoon`. En ambos casos la condición operativa representativa es una
tanqueta de concreto destinada a contener líquidos, bajo una estructura o
techo y con recepción periódica o continua de nuevas aguas durante el ciclo.
La superficie no tiene una cubierta directa ni un sellado hermético, no se
agita y no se documentó una costra natural. Predominan condiciones anaerobias.
La residencia operacional aproximada es de tres días.

Esta residencia describe el vaciado habitual de la tanqueta. La sección 15
distingue esa operación de la reconstrucción del régimen de lavado. Antes de
cada campaña líquida, la tanqueta se vació el jueves por la tarde y recibió
entradas continuas y dos lavados hasta el lunes por la mañana. El registro
primario documenta un rebalse extraordinario durante la acumulación de purines
de M2, con volumen y composición desconocidos. El evento limita la
representatividad de ese ciclo para la operación habitual. Se conserva la
elegibilidad de M2 y el balance productivo aprobado.

Se adopta la zona climática `Tropical Wet`, de acuerdo con la caracterización
climática documentada para el sitio. Para CH₄ se utiliza MCF = 38 %, valor IPCC
de un mes para `Liquid/Slurry` en `Tropical Wet`, como proxy conservador de la
residencia real de unos tres días. Un mes es el menor periodo tabulado por IPCC
para esta parametrización. El valor de 38 % no se interpreta como una
estimación del MCF verdadero a tres días y no se escala como `38 % × 3/30` ni
mediante otra relación lineal.

La revisión de Møller, Sommer y Ahring (2004), VanderZaag et al. (2013),
VanderZaag (2018) y el Refinamiento 2019 del IPCC, volumen 4, capítulo 10,
respalda que la temperatura y el tiempo de retención influyen en el MCF y que
la respuesta temporal no debe simplificarse mediante una proporcionalidad
lineal. No se identificó una ecuación o un factor validado que proporcione
directamente un MCF oficial para una residencia de aproximadamente tres días.
El modelo o spreadsheet publicado por IPCC trabaja con una resolución temporal
que no ofrece directamente esa parametrización. Por ello se adopta el valor
tabulado de un mes como proxy conservador, sin cuantificar cuánto menor podría
ser el MCF real a tres días.

Para la capacidad máxima de producción de metano se aprueba `B₀ = 0,24 m³
CH₄/kg SV`, default del Refinamiento 2019 del IPCC, volumen 4, capítulo 10,
tabla 10.16A, para ganado lechero de sistemas de alta productividad en `Other
Regions`. Es un proxy/default central del modelo y no una medición local, un
valor nacional de Costa Rica, un valor específico de la raza Jersey ni un
resultado experimental del TFG. El IPCC indica que B₀ depende de la especie y
la dieta. La sección 17 documenta la evaluación de la incertidumbre
paramétrica alrededor del valor de alta productividad aprobado.

La clasificación de alta productividad se sustenta en las características del
sistema y en evidencia histórica publicada del mismo establecimiento.
Conejo-Morales y WingChing-Jones (2020) identificaron el sistema de Turrialba a
660 msnm como el Módulo Lechero de la Sede del Atlántico de la Universidad de
Costa Rica y reportaron 15,23 kg leche/vaca/día como promedio de los años
evaluados y aproximadamente 16,50 kg leche/vaca/día para los años comparables
2011–2014. Ambos valores superan las referencias representativas de 9,3 y 3,4
kg leche/vaca/día usadas por el IPCC para construir, respectivamente, los
sistemas latinoamericanos de alta y baja productividad de la tabla 10A.1. No
se interpretan como umbrales universales ni como productividad actual de 2026:
la publicación documenta un periodo histórico y no mide B₀. Sánchez-Romero y
Brenes-Gamboa (2026) respalda la continuidad del establecimiento y del sistema
Jersey, no el valor de producción láctea usado para esta clasificación.

La ecuación productiva consume desde
`processed/reactive_n_ledger_parameters.csv` el B₀ aprobado, el factor IPCC de
conversión de volumen a masa de CH₄ de 0,67 kg CH₄/m³ (ecuación 10.23) y
`AWMS = 1`. AWMS representa la fracción de la corriente de estiércol ya
asignada a la etapa que se maneja mediante el sistema seleccionado; no significa
que todo el estiércol producido en la finca ingrese a cada etapa.

En operación normal no se modela una ruta de infiltración o lixiviación desde
la fosa contenida. Se establece FracLeachMS = 0 tanto para A3 como para B1. El
cero expresa la ausencia de esa ruta en la operación normal modelada; no afirma
que sean físicamente imposibles fugas accidentales.

Para el ledger de N/TAN se utiliza EF3 = 0, correspondiente a
`Liquid/Slurry without natural crust`. El modelo EMEP mineraliza antes del
almacenamiento el 10 % del N orgánico (`fmin = 0,10`) y calcula las pérdidas de
NH₃-N, NO-N y N₂-N sobre el TAN disponible. Se aprueba mantener `fmin = 0,10`
como aproximación EMEP por defecto y no escalarlo linealmente por los tres días.
La decisión metodológica está cerrada; la incertidumbre sobre su
representatividad para una residencia tan corta debe acompañar los resultados.

En consecuencia, el tiempo físico de la operación, el intervalo específico de
preparación de las muestras y la duración tabulada que sustenta el proxy IPCC
son conceptos distintos. Ninguno autoriza un escalado temporal lineal de los
factores.

- En A3, la masa de actividad es la masa de estiércol remanente sometida al sistema de manejo.
- En B1, la masa de actividad es la totalidad del estiércol teóricamente depositado.
- En ambas etapas se utiliza la caracterización química del estiércol fresco y los factores del sistema IPCC seleccionado.
- El agua de lavado se excluye de la masa de actividad de estas ecuaciones.

El agua existe físicamente en los sistemas de almacenamiento. Su exclusión significa únicamente que no se introduce como masa de estiércol en las ecuaciones IPCC de manejo.

### A4 y B2: aplicación del efluente al suelo

A4: Aplicación de aguas verdes en campos de pastoreo y B2: Aplicación de
purines en campo de pastoreo representan la aplicación al suelo de estiércol
líquido previamente manejado. No representan excretas depositadas directamente
por animales durante el pastoreo. A4 recibe exactamente el N total y el TAN que
salen de A3; B2 recibe exactamente los que salen de B1. Las mediciones de aguas
verdes y purines se conservan como benchmarks y no reinicializan esos pools.

La volatilización de NH₃ durante la aplicación utiliza el factor EMEP/EEA Tier
2 para `dairy cattle slurry`, 0,55 kg NH₃-N/kg TAN aplicado. El NOx utiliza el
factor Tier 1 de EMEP/EEA para N aplicado en fertilizante, estiércol y excretas:
0,04 kg NO₂/kg N aplicado; para el ledger se convierte a N mediante 14/46. El
precursor del N₂O indirecto por volatilización es exclusivamente la suma de
NH₃-N y NOx-N explícitos.

El N₂O directo y la lixiviación/escorrentía del suelo se calculan con el marco
IPCC del capítulo 11 y conservan como base el N de estiércol aplicado, no el N
remanente después de la volatilización. El N realmente lixiviado o escurrido se
convierte a NO₃⁻ mediante 62/14; el N₂O indirecto derivado mediante EF5 no se
descuenta después de esa masa de NO₃⁻.

## 7. Arquitectura objetivo del ICV nitrogenado

### Retiro de la adaptación artificial 50/50

Queda retirada como metodología objetivo vigente la adaptación que sumaba
`N_G + N_L` en un pool `N_eut` y asignaba artificialmente 50 % a N asociado a
NH₃ y 50 % a N asociado a NO₃⁻. Esa adaptación no pertenece al IPCC y no debe
utilizarse para construir el nuevo ICV.

El pipeline productivo representa rutas y especies reactivas explícitas sin
reparto 50/50. Las funciones históricas que construían `N_eut` y lo dividían en
partes iguales fueron retiradas de la ruta ejecutable. El módulo canónico del
ledger alimenta directamente las seis etapas y el orquestador principal.

Komakech et al. (2016) permanece como antecedente bibliográfico del supuesto
histórico, pero no valida la construcción integrada `N_eut` ni una especiación
general del ICV. La adaptación histórica tampoco debe atribuirse al IPCC.

### Ledger secuencial de N total y TAN

El N total es el ledger físico principal. El TAN es un subpool contable dentro
del N total requerido por EMEP. En la frontera de estiércol fresco se establece
`TAN/N = 0,60`, valor para vaca lechera de EMEP/EEA 2023. En todo momento debe
cumplirse `0 ≤ TAN ≤ N_total`; A2, A4 y B2 reciben ambos pools de la etapa
anterior y nunca se reinicializan con mediciones intermedias.

Las pérdidas EMEP definidas sobre TAN —NH₃-N, NO-N y N₂-N— reducen a la vez TAN
y N total. Las pérdidas IPCC definidas sobre N total reducen N total, pero no
TAN automáticamente si la fuente no asigna la pérdida a ese pool. Por tanto,
el N₂O-N directo IPCC y el drenaje de A1 se descuentan una sola vez de N total,
sin partición proporcional ni descuento automático de TAN. N₂ permanece como
pérdida física central del ledger, aunque no se caracteriza en LCIA.

En A1 se aplican sobre TAN los factores EMEP de almacenamiento sólido: 0,32 kg
NH₃-N/kg TAN, 0,010 kg NO-N/kg TAN y 0,300 kg N₂-N/kg TAN. En A2 el NH₃ procede
de Komakech et al. (2016), 12,8 g NH₃/Mg de residuo orgánico de entrada, y NO y
N₂ utilizan provisionalmente los factores EMEP sólidos porque EMEP no contiene
una categoría explícita de lombricompostaje. El N₂O directo de A1 y A2 se
calcula una sola vez con EF3 IPCC = 0,005 kg N₂O-N/kg N total de entrada.

La arquitectura metodológica vigente de A1 y A2 es deliberadamente híbrida,
explícita y trazable; no constituye la aplicación íntegra de una sola guía. En
A1, IPCC aporta CH₄, N₂O directo y la ruta de drenaje, mientras EMEP/EEA aporta
NH₃, NO y N₂. En A2, IPCC aporta CH₄ y N₂O directo, Komakech et al. (2016)
aporta el proxy experimental de NH₃ y EMEP/EEA aporta los proxies de NO y N₂.
Esta combinación es una decisión metodológica vigente y no requiere una
armonización completa bajo IPCC o EMEP para validar el modelo pre-M3.

El factor de Komakech et al. (2016) fue estimado para reactores pequeños de
lombricompostaje en Kampala, alimentados con residuo predominantemente ganadero,
a partir de concentraciones gaseosas medidas y un flujo de aire que no pudo
medirse directamente y se aproximó mediante el índice respirométrico dinámico.
El artículo expresa el factor como g NH₃/Mg de residuo biológico y organiza su
unidad funcional y balance por tonelada de residuo o estiércol húmedo; por ello,
la implementación interpreta el denominador como masa húmeda de entrada. Su uso
en A2 es un proxy experimental trazable, no un factor directamente equivalente:
difieren la escala, la alimentación, el clima, la duración y la operación. La
masa húmeda inferida de A2 se utiliza en esta ruta y en CH₄; no reconstruye ni
reinicializa el N total o el TAN propagados desde A1.

Para esta fase, Komakech se clasifica como **proxy experimental aprobado y
extrapolación con limitaciones**. Su incertidumbre de transferibilidad no lo
convierte en una decisión abierta ni exige su sustitución inmediata. Del mismo
modo, los factores EMEP/EEA de almacenamiento sólido para NO-N y N₂-N en A2 son
**proxies metodológicos aprobados provisionalmente** por ausencia de una
categoría específica de lombricompostaje. El factor de N₂-N de 0,300 kg/kg TAN
tiene alta influencia sobre el balance y se conserva como fuente explícita de
incertidumbre, no como evidencia de error ni como motivo para imponer una
relación IPCC N₂:N₂O.

La fracción IPCC de volatilización de `composting_pasive` se conserva para A1 y
A2 exclusivamente como benchmark. No calcula NH₃, NO, N₂ ni N₂O indirecto en la
ruta productiva y, por tanto, no duplica las pérdidas explícitas de Komakech y
EMEP/EEA.

En A3 y B1, tras la mineralización EMEP, se aplican sobre TAN disponible los
factores `slurry`: 0,25 kg NH₃-N/kg TAN, 0,0001 kg NO-N/kg TAN y 0,003 kg
N₂-N/kg TAN. EF3 y FracLeachMS son cero. Fugas, reboses y pérdidas accidentales
no se representan como lixiviación sistemática.

FracGasMS se conserva exclusivamente como benchmark IPCC y control de orden de
magnitud. El `FracGas_modelado` se calcula como `(NH₃-N + NOx-N) / N_total_in`;
no se fuerza coincidencia. EF4 utiliza exclusivamente el precursor explícito
`NH₃-N + NOx-N`; FracGasMS no se utiliza para calcular el N₂O indirecto objetivo.

La aplicación sucesiva de factores en A1 y A2 no constituye por sí misma un
doble conteo: el ledger es secuencial y A2 recibe el N total y el pool residual
de TAN que salen de A1, no los pools originales. Las duraciones subanuales de
aproximadamente tres a cuatro semanas y trece semanas introducen incertidumbre
de representatividad temporal y de transferencia de los proxies, pero no
autorizan escalado lineal ni demuestran duplicación matemática de una masa.

Las concentraciones experimentales de precompostado, aguas verdes y purines se
mantienen como benchmarks independientes. Para A4/B2 se calcula además una
concentración teórica diluida como `N_propagado / masa_total_mezcla`, usando los
flujos anuales de estiércol y agua de lavado. Es una comparación diagnóstica de
plausibilidad química, no una validación estricta de M2, porque no reconstruye
la dilución, lluvia, animales, residencia ni posibles reboses del día muestreado.

Las salidas auxiliares distinguen dos referencias de masa que no son mediciones
directas. En A1, el benchmark parcial combina el N analítico del precompostado,
su conversión a base húmeda y la masa A2 inferida por conservación supuesta de
cenizas. En A3/B1, la referencia se construye multiplicando la concentración M2
por la masa anual teórica de mezcla A4/B2; no representa una descarga medida.
La comparación histórica denominada en el nombre de archivo
`comparacion_ipcc_actual_vs_n_propagado.csv` contrasta una formulación anterior
de referencia con el ledger secuencial vigente. “Actual” forma parte del nombre
heredado del artefacto y no significa observación real, modelo vigente ni
validación experimental.

## 8. Decisiones que no deben cambiarse automáticamente

No deben cambiarse automáticamente:

- los sistemas IPCC seleccionados;
- los factores IPCC y de caracterización;
- el tratamiento del CO₂ del lombricompostaje;
- la unidad funcional;
- el supuesto de 7 %;
- el balance 66,69/33,31;
- la separación física de las dos corrientes del Escenario A;
- los proxies y factores IPCC aprobados para A1, A3 y B1;
- el retiro del reparto 50/50 como metodología objetivo.

Estas decisiones solo deben modificarse por decisión expresa del investigador o como resultado de una revisión académica posterior autorizada.

### Representación aprobada de A2

A2: Lombricompostaje utiliza la categoría IPCC `composting_pasive` (Composting
– Passive Windrow) como aproximación para CH₄ y N₂O directo dentro de la
arquitectura híbrida aprobada. La selección responde al manejo de material
sólido sin reactor cerrado, aireación forzada ni volteo mecánico intensivo, con
movilización y aireación no intensiva asociada a la actividad de las lombrices.

Para A2 se establece `FracLeachMS = 0` como parámetro específico del sistema;
no modifica el valor genérico de `composting_pasive`. Vargas Sarmiento (2023)
documentó para el mismo lombricario camas bajo techo, completamente construidas
con piso y paredes de cemento y sin drenajes. El riego descrito en esa tesis
perteneció a su protocolo experimental para mantener una humedad objetivo. De
forma independiente, las giras del presente TFG registraron exclusión de lluvia
directa y ausencia de riego operacional regular. En consecuencia, no se modela
una pérdida de N hacia el ambiente por lixiviación durante A2; esto no equivale
a afirmar que no exista movimiento de agua dentro del sustrato.

### Contraste bibliográfico experimental de A2

La metodología oficial de A2 continúa siendo la arquitectura híbrida aprobada,
con la categoría IPCC `composting_pasive` para CH₄ y N₂O directo y
`FracLeachMS = 0` bajo las condiciones operativas modeladas. Los datos de
Jjagwe et al. (2019; DOI 10.3390/su11195173) se utilizan exclusivamente como
benchmark o contraste experimental bibliográfico para interpretar A2; no
constituyen un modelo `medido`, no sustituyen Komakech ni los factores
IPCC/EMEP vigentes, no fuerzan NH₃ = 0 y no crean un segundo ACV.

La frontera común es la materia seca del estiércol precompostado al ingreso de
A2, derivada como `masa_humeda_A2 × fraccion_materia_seca_A2`. El contraste
principal incluye CH₄ y N₂O directo (`N2O_ec2`) por kg de esa materia seca. Las
vías indirectas de N₂O permanecen en el inventario oficial, pero se excluyen del
contraste experimental directo. El indicador climático armonizado incluye solo
CH₄ y N₂O directo y aplica a ambos lados los factores de caracterización
vigentes del TFG; no se denomina impacto climático total.

Para Jjagwe et al. se adoptan 7,6 g CH₄/kg MS y 39,43 mg N₂O/kg MS. El valor de
N₂O resuelve explícitamente una inconsistencia interna: el resumen presenta
`3,943 × 10⁻⁵ g/kg MS`, mientras los resultados, la Figura 3 y el GWP publicado
respaldan el orden de decenas de mg/kg MS. También se usa TKN inicial de 1,44 %
MS para el indicador complementario N₂O-N/N inicial. La pérdida atmosférica de
N de 18,18 % es solo un contraste conceptual y no se equipara con `FracGasMS`.

No se calcula eutrofización experimental: el NH₃ no fue detectado y el balance
atmosférico no quedó completamente especiado. El reparto histórico basado en
`N_eut`, ya retirado como metodología objetivo, tampoco representaba una
especiación experimental equivalente.

### N retornado en A4/B2

En la aplicación al suelo, `N_returned_EMEP = N_applic - NH3-N_application` representa exclusivamente el N que EMEP considera retornado al suelo después de la volatilización de NH3. NOx-N, N2O-N directo y lixiviación/escorrentía no se descuentan de esta variable. El ledger mantiene por separado `N_soil_remaining`, una cantidad contable para el cierre físico después de NH3-N, NOx-N, N2O-N directo y N lixiviado/escorrentía; esta segunda variable no es una definición oficial EMEP ni IPCC y no reemplaza N aplicado como base de EF1 o FracLEACH.

## 9. Estado de la corrida y del manuscrito

El ACV usa ambas fronteras experimentales definitivas según la sección 12.
El manuscrito integral y sus productos académicos incorporan la corrida M3.
El plan operativo documenta la revisión académica del manuscrito y las
dependencias de cierre, incluida la verificación externa de EF 3.1 con M3.

## 10. Regla para futuras regeneraciones

Las tablas, los gráficos, la metodología, los resultados, las conclusiones y la validación cruzada deben corresponder a una misma corrida vigente y conservar estas decisiones. Si se detecta una discrepancia entre los productos generados, la implementación del modelo y este archivo, debe reportarse al investigador antes de modificar cálculos, parámetros, factores, flujos o decisiones metodológicas.

## 11. Aclaraciones CIA sobre reporte de N y preparación de N/C

### Política de precisión y redondeo

- Para N de aguas verdes y purines, el CIA aclaró que reporta el resultado hasta el segundo decimal, tal como aparece en el informe.
- Los decimales adicionales almacenados en las celdas corresponden a la lectura que conserva el equipo. Deben mantenerse en la ingestión y en los cálculos para evitar redondeo prematuro y asegurar reproducibilidad.
- El redondeo se aplica únicamente en la presentación final, respetando la precisión de reporte del laboratorio.
- Los decimales adicionales no deben interpretarse ni describirse como mayor precisión analítica formal.
- No deben sustituirse por `0,01 %` valores internos diferentes que el informe muestre redondeados de la misma forma.

### N y C del estiércol precompostado

- El CIA determinó N y C por Dumas (combustión seca) después de secar la muestra a 80 °C durante 48 h y realizar la preparación establecida por su metodología.
- El CIA no determinó humedad a 105 °C como parte de ese análisis porque no fue solicitada.
- La humedad y materia seca del TFG proceden de ensayos gravimétricos independientes, con aproximadamente 10 g a 105 °C hasta masa constante o durante el tiempo establecido.
- El secado CIA a 80 °C es una condición de preparación para N/C; no debe mezclarse con la determinación gravimétrica del TFG a 105 °C.
- Para el uso aprobado en A2, el porcentaje de N se interpreta como concentración determinada sobre el material preparado/seco por el CIA. Esta interpretación metodológica no modifica el valor analítico integrado ni se extiende automáticamente al carbono.
- La fracción efectiva de N sobre la masa húmeda de precompostado se calcula como `N_fraction_wet = (n_ex_pct / 100) × (materia_seca_pct / 100)`, usando la materia seca gravimétrica integrada del TFG.
- El secado CIA a 80 °C y la determinación gravimétrica del TFG a 105 °C cumplen funciones distintas. La conversión no reconstruye ni corrige retrospectivamente posibles pérdidas de N durante la preparación CIA.
- El N Kjeldahl integrado del estiércol fresco, determinado directamente sobre una alícuota homogénea sin secado reportado, conserva su tratamiento vigente (`n_ex_pct / 100`). La conversión específica del precompostado tampoco se aplica a aguas verdes ni purines.

## 12. Integración temporal de jornadas

### Jerarquía estadística e igual peso temporal

La jerarquía de análisis es: réplica analítica → muestra compuesta → promedio de jornada → integración entre jornadas. Las réplicas analíticas no constituyen observaciones temporales independientes.

Para variables metodológicamente comparables, cada jornada aporta su promedio de jornada con igual peso temporal. La integración no se pondera por el número de réplicas analíticas ni por el número de muestras compuestas. Por tanto, aunque M1 contenga generalmente dos muestras compuestas y M2 o M3 contengan tres, cada jornada recibe el mismo peso temporal.

### Variables sólidas

Para el N total, humedad, materia seca, cenizas y sólidos volátiles de ambos
sólidos se requieren M1, M2 y M3 con métodos compatibles. El estimador final
es la media de sus tres promedios de jornada.

### N de aguas verdes y purines

La especiación de M1 se conserva como trazabilidad. El N total líquido
definitivo es la media de los promedios Kjeldahl de M2 y M3, ambos obligatorios
y con igual peso. Los resultados se conservan en base húmeda.

### Variabilidad e inferencia estadística

La variabilidad intrajornada, calculada entre muestras compuestas, debe mantenerse separada de la variabilidad interjornada, calculada entre promedios de jornada. La desviación estándar interjornada no debe combinarse automáticamente con la desviación estándar intrajornada.

Con las jornadas actuales no se realizarán automáticamente ANOVA, pruebas t, pruebas de normalidad, modelos mixtos ni declaraciones de diferencia estadísticamente significativa. Las diferencias entre jornadas tienen carácter exclusivamente descriptivo.

### Estado actual y relación con el ACV

M3-05 declara las fuentes reales e integra los estimadores experimentales con
las reglas aprobadas, incluidas las exclusiones M3-04B. La capa experimental
canónica entrega una integración única. M3-06 la promueve al ACV: N fresco
inicial en A1, A3 y B1, materia seca y sólidos volátiles por material, factor
para la masa húmeda inferida de A2 y referencias de N en A2, A4 y B2. La
inicialización de TAN y la propagación siguen la sección 7.

El factor de transformación de masa de estiércol fresco a estiércol precompostado se calcula primero de forma independiente para cada jornada a partir de sus promedios gravimétricos validados. Los factores de jornada reciben igual peso temporal y el parámetro integrado principal es `mass_ratio_precomp_over_fresh`. La pérdida porcentual integrada se deriva de ese factor mediante `(1 - mass_ratio_precomp_over_fresh) × 100`; no se promedia por una ruta independiente. El estimador experimental definitivo integra los factores de M1, M2 y M3.

## 16. Procedencia y tratamiento de los datos del inventario

La clasificación permanente distingue dos dimensiones que no deben
intercambiarse:

1. **Procedencia académica.** Es primaria cuando la información se obtuvo
   específicamente para el TFG mediante muestreo, medición, observación,
   registro de campo o análisis de sus muestras. Los resultados CIA y LASA son
   primarios cuando corresponden a muestras recolectadas para este estudio,
   aunque la determinación se haya contratado como servicio externo. Es
   secundaria cuando la información existía previamente, incluidos datos
   publicados de la finca, artículos, tesis, guías y factores oficiales de
   IPCC, EMEP/EEA, IMN y Environmental Footprint 3.1. La categoría terciaria se
   reserva para compilaciones o herramientas de localización; ninguna entrada
   cuantitativa activa del inventario pertenece actualmente a ella. Las
   identidades temporales puras se registran como convenciones del estudio, sin
   forzarlas dentro de una categoría empírica o bibliográfica. De igual forma,
   un supuesto numérico definido por el estudio sin fuente empírica o
   bibliográfica directa se registra como `No aplica: supuesto del estudio`: la
   evidencia de campo puede justificar su contexto, pero no convierte el valor
   supuesto en información primaria. Esta categoría permanece separada de
   `No aplica: convención del estudio`.
2. **Tratamiento dentro del TFG.** Indica si el valor fue medido, observado,
   publicado, supuesto, calculado o derivado, integrado estadísticamente,
   propagado entre etapas, aplicado como factor metodológico o aplicado como
   factor de caracterización. Un tratamiento no cambia por sí mismo la
   procedencia: los valores calculados conservan la trazabilidad de sus entradas.

Las familias derivadas que combinan información primaria y secundaria se
identifican como mixtas y deben conservar la fuente concreta de cada componente.
La etiqueta mixta no constituye una tercera clase de fuente: resume una
procedencia heredada cuyos componentes permanecen separables. La matriz
metodológica A1–B2 generada aporta el detalle por etapa sin cambiar esta clasificación.
La matriz académica se genera desde las fuentes vigentes y no constituye una
tabla manual independiente ni una nueva fuente científica. La taxonomía,
subtipos y equivalencias de etiquetas se mantienen en
`DICCIONARIO_TRAZABILIDAD_VARIABLES.md`.

## 17. Sensibilidad climática determinística

La sensibilidad de un factor a la vez conserva el caso principal.
Para MCF se mantiene 38 % como referencia y
se impone el mismo valor transitorio a A3 y B1. El dominio 0–100 % se utiliza
para localizar matemáticamente una posible inversión de la comparación
climática; no representa un intervalo de incertidumbre empírica, no valida un
MCF para tres días y no autoriza escalado lineal del valor mensual del IPCC.

Para B₀ se conserva 0,24 m³ CH₄/kg SV como referencia y se evalúan 0,204 y
0,276 m³ CH₄/kg SV, correspondientes a ±15 % según la incertidumbre de la tabla
10.16A del Refinamiento 2019 del IPCC. Cada caso se aplica conjuntamente a A1,
A2, A3 y B1. La sensibilidad reutiliza la ecuación productiva de CH₄ y la
caracterización EF 3.1, preserva los balances de N total/TAN y los componentes
operativos, y nunca sustituye parámetros o resultados canónicos.

La evaluación vigente usa la corrida definitiva con M3 y el lavado consolidado.
Incluye una exploración conjunta que calcula el MCF crítico para cada uno de
los tres B₀ aprobados. El umbral depende de las entradas fijas del modelo y
su plausibilidad física requiere evidencia local. La exploración carece de
interpretación probabilística.

La sensibilidad operativa conserva el caso de referencia de la sección 15 y
evalúa dos lavados cada tres días de siete minutos cada uno. Se mantienen el
volumen anual de agua, el balance de N total y TAN y el ciclo del tractor.
El resultado corresponde exclusivamente al cambio de la estimación eléctrica
del bombeo.

## 18. Sensibilidad determinística del nitrógeno y de la eutrofización

M3-07B2 conserva la corrida central. Las concentraciones Kjeldahl de N fresco
de M1, M2 y M3 se ensayan por separado como entradas comunes a los dos
escenarios, manteniendo el reparto operativo y la caracterización EF 3.1.
Las jornadas observadas son contrastes determinísticos de variabilidad experimental.

El supuesto de generación se explora entre 7 y 10 % del peso vivo por día,
intervalo bibliográfico de la sección 4. Se preservan el prorrateo por
permanencia en sala, el estiércol fresco paleado y el consumo anual de agua
publicados. El remanente de A y el depósito íntegro de B se recalculan en la
misma base húmeda. El rango explora un supuesto estructural de actividad y
no estima la incertidumbre de la excreción en sala para la lechería.

El contraste con líquidos conserva el promedio equiponderado de M2 y M3 y
las dos jornadas por separado. M1 permanece excluido de la agregación a la
espera de aclaración analítica del CIA. El rebalse extraordinario de purines M2
limita su representatividad y se conserva sin imputar pérdidas ni excluir la
jornada. La carga extrapolada resulta de la concentración Kjeldahl y la masa
anual teórica de mezcla. Para el diagnóstico condicionado se mantienen las
etapas anteriores y se escalan juntos N total y TAN en A4 y B2 respecto de
la carga propagada. El cambio de transferencia queda sin destino atribuido.
Los umbrales expresan igualdad matemática de impactos y no representan una
descarga observada, un balance alternativo cerrado ni una calibración.

## Decisión M3-04B — Elegibilidad gravimétrica y corrección documental LASA

Mateo y ChatGPT aprobaron excluir selectivamente BI31 y BI32 de los
estimadores de cenizas y sólidos volátiles porque las porciones incineradas
exceden la masa seca disponible de sus respectivas réplicas. Los originales y
las nueve determinaciones normalizadas por variable se conservan. B31/B32
siguen siendo elegibles para humedad y materia seca. BI33 conserva elegibilidad
y representa la tercera muestra compuesta mediante una única determinación de
incineración. Las otras dos compuestas mantienen tres réplicas elegibles cada
una. Se promedian primero las réplicas elegibles por compuesta y después las
tres compuestas con igual peso; las jornadas mantienen igual peso temporal.
La excepción queda acotada al hash de la fuente aprobada y no autoriza exclusión
automática ante futuras anomalías. La falta de replicación de incineración en
la tercera compuesta es una limitación que deberá comunicarse en el manuscrito.

La revisión LASA v2 corrige únicamente incertidumbre B y mediana C, conservando
las nueve mediciones individuales. Se autoriza reproducirla desde el informe
original público y `Academic_documents/correcciones_documentales_m3.json`,
vinculado por SHA-256 a original y revisión. El PDF v2 y los correos permanecen
en custodia restringida. La lectura original conserva los antecedentes; la
lectura científica conserva la procedencia documental y no duplica la fuente.

Las confirmaciones retrospectivas del investigador cierran el enlace físico,
las fechas de campañas líquidas y la continuidad operativa M2. J22 es residuo
de plantilla sin valor experimental. Se mantiene secado a 105 °C por 16 h,
incineración a 575 °C por 4 h y enfriamiento en desecador. Las 26 h 20 min
corresponden aproximadamente a conservación de muestras secas en desecador,
sin hora exacta de retirada del horno ni verificación de masa constante. Esta
limitación no demuestra causalidad de las anomalías. Densidades complementarias
M3 siguen siendo exclusivamente descriptivas y no cambian masas ni N húmedo.

M3 queda científicamente elegible con estas decisiones y limitaciones. La
configuración productiva de ingestión aplica estas decisiones desde M3-05.
