# Diccionario de trazabilidad de variables

Este diccionario conecta los nombres usados en el codigo con nombres recomendados
para la tesis, definiciones, unidades, fuentes, formulas, scripts y archivos de
salida. Sirve como base para redactar la metodologia y para construir tablas
finales en `outputs/tablas_tesis/`.

Las filas que citan `compute_sample_parameters.py` o tablas `volatile_solids_*`
describen trazabilidad histórica de M1. La ruta experimental vigente es
`build_sampling_ingestion.py` → `validate_sampling_ingestion.py` →
`build_sampling_integration.py` → `validate_sampling_integration.py` →
`ACV_orquestador.py`, seguida de tablas, gráficos, documentos y validación
cruzada. El orquestador promueve la integración vigente; no ejecuta ingestión
ni integración estadística. Una capacidad o un nombre de salida conservado en
el código no implica que sea metodología productiva del TFG.

## Taxonomía de procedencia y tratamiento de los datos

La trazabilidad del inventario utiliza dos dimensiones independientes. La
**procedencia académica** responde de dónde proviene la información; el
**tratamiento dentro del TFG** describe qué se hizo con el valor. Por tanto, un
valor calculado a partir de mediciones del estudio conserva trazabilidad hacia
una fuente primaria y no se convierte en fuente terciaria por haber sido
derivado.

### Procedencia académica

| Categoría | Subtipo gobernado | Criterio de uso en este TFG | Ejemplos vigentes |
|---|---|---|---|
| Primaria | Medición experimental del TFG | Muestreo, determinación o análisis realizado específicamente para este estudio. Un servicio analítico externo conserva este carácter cuando analiza muestras del TFG. | Muestreo del investigador; determinaciones del Laboratorio de Bioenergía de la Escuela de Ingeniería de Biosistemas de la Universidad de Costa Rica; informes CIA y LASA de M1–M3. |
| Primaria | Observación directa | Característica o condición verificada presencialmente por el investigador, sin inferir una medición que no se realizó. | Potencia nominal observada en la placa de la bomba. |
| Primaria | Comunicación de campo | Información operativa comunicada presencialmente por un informante clave, incluidas estimaciones obtenidas mediante consulta al personal encargado. | Tiempos y frecuencias comunicados por Saúl Brenes Gamboa; no son mediciones instrumentadas. |
| Secundaria | Datos publicados del sitio | Información preexistente de la misma lechería, publicada antes de su uso en el TFG. | Parámetros operativos de Sánchez-Romero y Brenes-Gamboa (2026). |
| Secundaria | Guía o documento oficial | Factores y procedimientos de organismos técnicos utilizados para estimar inventario o impacto. | IPCC, EMEP/EEA, IMN y Environmental Footprint 3.1. |
| Secundaria | Literatura científica cuantitativa | Artículos o tesis previas usados como parámetro, aproximación o contraste. | Factor de Komakech et al. (2016) aplicado en A2. |
| Terciaria | Compilación o herramienta de localización | Material que resume o remite a fuentes primarias o secundarias y se usa principalmente para contexto o localización. | No existe actualmente una entrada cuantitativa activa del inventario clasificada en esta categoría. |
| No aplica | Supuesto del estudio | Valor definido explícitamente para el modelo sin fuente empírica o bibliográfica directa. La evidencia de campo puede aportar contexto, pero no transforma el valor supuesto en dato primario. | Eficiencia de bomba de 0,80 y consumo de diésel de 3 L/h. |
| No aplica | Convención del estudio | Identidad o convención necesaria para expresar el cálculo, sin atribuirle un origen empírico o bibliográfico artificial. | Día de 24 h y año de modelado de 365 días. |

Las familias que combinan mediciones primarias con factores secundarios se
identifican como de procedencia mixta, pero cada componente conserva su fuente
concreta. Esta etiqueta no crea una tercera fuente ni reemplaza la trazabilidad
fina; la matriz metodológica A1–B2 desagrega los vínculos por etapa y se genera
en `outputs/tablas_tesis/tabla_11_trazabilidad_metodologica_a1_b2.csv` desde
`scripts/methodological_traceability.py`.

### Tratamiento dentro del TFG

Los estados controlados son: `medido`, `observado`, `publicado`, `supuesto del
estudio`, `calculado o derivado`, `integrado estadísticamente`, `propagado entre
etapas`, `factor metodológico`, `factor de caracterización` y `convención de
cálculo`. Pueden combinarse cuando describen pasos sucesivos. Las etiquetas
heredadas se normalizan así:

| Etiqueta existente | Procedencia académica | Tratamiento normalizado |
|---|---|---|
| `primario_campo` / `Comunicación primaria de campo` | Primaria: comunicación presencial con informante clave | Comunicado como estimación operativa; puede anualizarse después. |
| `observado_placa` / `Observación directa` | Primaria: observación directa de equipo | Observado. |
| `dato_publicado` | Secundaria: datos publicados del sitio | Publicado. |
| `supuesto_estudio` / `supuesto_tfg` con base empírica o bibliográfica directa | La de la evidencia que sustenta el supuesto | Supuesto del estudio. |
| `supuesto_estudio` sin base empírica o bibliográfica directa | No aplica: supuesto del estudio | Supuesto del estudio. |
| `identidad_temporal` | No aplica: convención del estudio | Convención de cálculo. |
| Resultados de ecuaciones, integración o balance productivo | Heredada de sus entradas primarias y secundarias | Calculado, integrado o propagado, según corresponda. |

La matriz académica generada por familias reside en
`outputs/tablas_tesis/tabla_10_procedencia_datos_icv.csv`; su definición y sus
controles se mantienen en `scripts/inventory_data_provenance.py`. La matriz no
es una fuente nueva de valores: presenta la trazabilidad derivada de las fuentes
vigentes enumeradas en este diccionario.

## Variables de laboratorio y caracterizacion de muestras

| Variable en codigo | Nombre recomendado para la tesis | Definicion | Unidad | Fuente del dato | Formula usada | Script donde se calcula | Archivo de salida donde aparece | Seccion de tesis |
|---|---|---|---|---|---|---|---|---|
| `wet_sample_mass_g` | Masa fresca de muestra | Masa de la muestra antes de secado, calculada por diferencia entre crisol con muestra humeda y crisol vacio. | g | `Academic_documents/resultados CIA y LASA muestreo 1/Material_laboratorio_copy_to_work_python.xlsx` | `crisol_con_humeda - crisol_solo` | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv` | Caracterizacion de muestras y procesamiento de laboratorio |
| `dry_sample_mass_g` | Masa seca de muestra | Masa de la muestra despues de secado, calculada por diferencia entre crisol con muestra seca y crisol vacio. | g | `Material_laboratorio_copy_to_work_python.xlsx` | `crisol_con_seca - crisol_solo` | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv` | Procesamiento de laboratorio: materia seca |
| `moisture_content_pct` | Humedad | Fraccion porcentual de masa perdida durante el secado respecto a la masa fresca. | % masa humeda | `Material_laboratorio_copy_to_work_python.xlsx` | `((wet_sample_mass_g - dry_sample_mass_g) / wet_sample_mass_g) * 100` | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv`; resumida en `volatile_solids_representative_table.csv` y `volatile_solids_treatment_table.csv` | Procesamiento de laboratorio: humedad |
| `dry_matter_pct` | Materia seca | Fraccion porcentual de masa seca respecto a la masa fresca. | % masa humeda | `Material_laboratorio_copy_to_work_python.xlsx` | `(dry_sample_mass_g / wet_sample_mass_g) * 100` | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv`; resumida como `dry_matter_mean_pct` y `dry_matter_treatment_mean_pct` | Procesamiento de laboratorio: materia seca |
| `dry_sample_mass_for_ash_test_g` | Masa seca usada para calcinacion | Masa seca de la submuestra sometida a calcinacion. | g | `Material_laboratorio_copy_to_work_python.xlsx` | `crisol_con_seca - crisol_solo` en bloque de incineracion | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv` | Procesamiento de laboratorio: cenizas y solidos volatiles |
| `ash_mass_g` | Masa calcinada o masa de cenizas | Masa remanente despues de calcinacion. | g | `Material_laboratorio_copy_to_work_python.xlsx` | `crisol_con_ceniza - crisol_solo` | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv` | Procesamiento de laboratorio: cenizas |
| `ash_content_pct` | Contenido de cenizas | Porcentaje de cenizas respecto a la masa seca usada en calcinacion. | % base seca | `Material_laboratorio_copy_to_work_python.xlsx` | `(ash_mass_g / dry_sample_mass_for_ash_test_g) * 100` | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv`; resumida en tablas representativas y por tratamiento | Procesamiento de laboratorio: cenizas |
| `volatile_solids_pct` | Solidos volatiles | Fraccion de solidos volatiles estimada como complemento del contenido de cenizas. | % base seca | `Material_laboratorio_copy_to_work_python.xlsx` | `100 - ash_content_pct` | `scripts/compute_sample_parameters.py` | `processed/volatile_solids_table.csv`; resumida como `volatile_solids_mean_pct` y `volatile_solids_treatment_mean_pct` | Procesamiento de laboratorio: solidos volatiles |
| `vs_t_pct` | Sólidos volátiles integrados | Promedio temporal de sólidos volátiles por material para las etapas con estiércol sólido. | % base seca | `processed/muestreos_integracion_interjornada.csv` | Igual peso temporal entre promedios de jornada compatibles | `scripts/build_sampling_integration.py`; promovido por `scripts/generate_acv_parametros_escenario_etapa.py` | `processed/muestreos_integracion_interjornada.csv`; `processed/acv_parametros_escenario_etapa.csv` | Parámetros activos del modelo ACV |
| `n_total_mg_kg` | Nitrógeno total histórico | Concentración de N total conservada en la familia histórica de tablas M1; no sustituye la ingestión multijornada. | mg N/kg muestra | Reportes CIA/LASA M1 | Extracción histórica desde reportes de laboratorio | `scripts/extract_analysis_results.py` | `processed/CIA_samples_table_v6.csv` | Trazabilidad histórica, no fuente vigente del ACV |
| `jornada_muestreo` | Jornada experimental | Identificador explícito de la campaña; distingue M1, M2 y M3. | No aplica | `scripts/sampling_ingestion_config.py` | Asignación explícita por fuente, no inferida solo del nombre del archivo | `scripts/build_sampling_ingestion.py` | `processed/muestreos_observaciones_normalizadas.csv`; `processed/muestreos_resumen_intrajornada.csv`; `processed/muestreos_integracion_interjornada.csv` | Trazabilidad experimental previa a la promoción al ACV |
| `identificador_muestra` / `replica_analitica` | Muestra compuesta y réplica analítica | Conserva la jerarquía réplica analítica → muestra compuesta → jornada. M1 identifica conjuntos disjuntos por fuente; desde M2 los sólidos comparten identidad física entre el Laboratorio de Bioenergía y el laboratorio externo. | No aplica | Identificadores de informes CIA/LASA y hoja `Data` de los libros gravimétricos | Normalización sin destruir `identificador_muestra_origen`; dos muestras M1 por fuente y material; tres muestras compartidas y tres réplicas gravimétricas originales por muestra en M2 y M3 | `scripts/extract_analysis_results.py`; `scripts/compute_sample_parameters.py` | `processed/muestreos_observaciones_normalizadas.csv` | Ingestión y resumen intrajornada |
| `uso_modelo` | Estado de elegibilidad metodológica | Distingue datos elegibles, de solo trazabilidad o de caracterización; la integración aplica después las reglas por variable. | No aplica | Decisión explícita del investigador en `scripts/sampling_ingestion_config.py` | Regla declarativa por fuente y método | `scripts/build_sampling_ingestion.py`; validado por `scripts/validate_sampling_ingestion.py` | `processed/muestreos_observaciones_normalizadas.csv`; `processed/muestreos_resumen_intrajornada.csv` | Control de calidad previo a la integración activa |
| `N total` de líquidos M2–M3 | Nitrógeno total en aguas verdes o purines | N de los reportes CIA 100750, 100788, 101874 y 101912; contraste experimental de A4/B2, sin reinicializar el N aplicado. | % masa | Reportes CIA M2 y M3 y metodología oficial CIA suministrada por el investigador | Kjeldahl: digestión húmeda de 10 g con H2SO4, volumen final de 250 mL y determinación colorimétrica con FIA | `scripts/extract_analysis_results.py`; configuración en `scripts/sampling_ingestion_config.py` | `processed/muestreos_observaciones_normalizadas.csv`; `processed/muestreos_integracion_interjornada.csv`; `processed/acv_parametros_escenario_etapa.csv` | Referencia experimental promovida al ACV para el contraste con N propagado |
| `N amoniacal`, `N nítrico`, `N ureico` de líquidos M1 | Especies de nitrógeno en aguas verdes o purines | Componentes medidos por especiación y conservados sin sumar ni transformar a un N total comparable. | mg/L | Reportes CIA 97601 y 97679 | Valores primarios separados del informe | `scripts/extract_analysis_results.py`; configuración en `scripts/sampling_ingestion_config.py` | `processed/muestreos_observaciones_normalizadas.csv`; `processed/muestreos_resumen_intrajornada.csv` | Solo trazabilidad; no elegible para combinar automáticamente con M2/M3 |
| `N total` de precompostado | Nitrógeno total del estiércol precompostado | Porcentaje determinado por Dumas sobre muestra seca/acondicionada por CIA a 80 °C durante 48 h. | % masa sobre muestra acondicionada | Reportes CIA, metodología oficial CIA y aclaración suministrada por el investigador | Para el benchmark húmedo A2: `(n_ex_pct / 100) × (materia_seca_pct / 100)`, con materia seca independiente del Laboratorio de Bioenergía a 105 °C durante 16 h | `scripts/extract_analysis_results.py`; `scripts/generate_acv_parametros_escenario_etapa.py` | `processed/muestreos_observaciones_normalizadas.csv`; `processed/muestreos_integracion_interjornada.csv`; `processed/acv_parametros_escenario_etapa.csv` | Benchmark experimental de A2; no reinicializa el ledger productivo |
| `carbono` / `relación C/N` de precompostado | Carbono y relación carbono/nitrógeno | Caracterización determinada tras el acondicionamiento CIA a 80 °C durante 48 h. | `%` / adimensional | Reportes CIA y metodología oficial CIA | Dumas para C; sin conversión a base húmeda | `scripts/extract_analysis_results.py`; configuración en `scripts/sampling_integration_rules.py` | `processed/muestreos_observaciones_normalizadas.csv`; `processed/muestreos_integracion_interjornada.csv` | Solo caracterización; sin consumidor productivo en el ACV |
| `nota_precision_reporte` | Política de presentación del laboratorio | El CIA reporta N líquido hasta el segundo decimal; la ingestión conserva la lectura completa almacenada por el equipo sin atribuirle mayor precisión analítica formal. | No aplica | Aclaración oficial CIA suministrada por el investigador | Sin redondeo antes del cálculo; redondeo únicamente en presentación final | `scripts/sampling_ingestion_config.py`; `scripts/extract_analysis_results.py`; `scripts/build_sampling_ingestion.py` | `processed/muestreos_observaciones_normalizadas.csv` | Trazabilidad de precisión y redondeo |
| `solo_caracterizacion` | Estado de conservación descriptiva | Variable retenida para caracterización y trazabilidad que no es un parámetro consumido actualmente por el modelo ACV. | No aplica | Regla semántica en `scripts/extract_analysis_results.py` | Se asigna a densidad, carbono y relación C/N | Capas normalizadas M1–M3 | Control de alcance previo al modelo |
| `n_total_porcentaje` / `n_pctmasa` | Nitrógeno total histórico | Contenido porcentual conservado en tablas históricas M1. | % masa | Reportes CIA/LASA M1 | `n_total_mg_kg / 10000` cuando aplica; o valor porcentual del reporte | `scripts/extract_analysis_results.py` | `processed/CIA_samples_table_v6.csv` | Trazabilidad histórica, no fuente vigente del ACV |
| `n_ex_pct` | Nitrógeno total integrado | Promedio temporal de los promedios de jornada elegibles. En A2 conserva el porcentaje analítico Dumas del precompostado solo para el benchmark experimental húmedo; el ledger productivo recibe N total y TAN de A1. No se fuerza coincidencia entre ambas bases. | % N total | `processed/muestreos_integracion_interjornada.csv` | Igual peso temporal entre jornadas compatibles; para el benchmark A2, `(n_ex_pct / 100) × (materia_seca_pct / 100)` | `scripts/build_sampling_integration.py`; promovido por `scripts/generate_acv_parametros_escenario_etapa.py` | `processed/muestreos_integracion_interjornada.csv`; `processed/acv_parametros_escenario_etapa.csv` | Parámetros experimentales y contraste de N; no reinicializa A2 |

### Metadatos y controles de extracción experimental

`elegibilidad_observacion`, `motivo_elegibilidad` y `decision_elegibilidad`
conservan la decisión por observación, separada de `uso_modelo` de la fuente y
de las banderas de calidad. La ausencia del nuevo campo en datos anteriores
equivale a elegible. Solo cenizas/SV de B31/B32 M3 se marcan excluidas por
M3-04B. El resumen cuenta nueve observaciones originales, dos excluidas y siete
válidas por variable de incineración precompostada, conservando tres compuestas
con igual peso. Humedad y materia seca mantienen nueve válidas.

`fuente_correccion_documental`, `sha256_revision_documental` e
`id_reporte_laboratorio_original` identifican la corrección LASA v2 pública.
`mediana_original`, `incertidumbre_original` y `bandera_calidad_original`
conservan el contenido de la fuente leída, mientras los campos científicos
reflejan la revisión aprobada. El original público más el JSON de corrección
permiten reproducción sin acceso al PDF restringido. No se generan nuevas
observaciones ni se suman las dos versiones del mismo análisis.

`fecha_recepcion`, `fecha_analisis` y `fecha_emision` distinguen ingreso,
ejecución analítica y expedición del informe. `fecha_revision_documental`
identifica la entrega de LASA v2, `inicio_secado` consigna el inicio documentado
en Bioenergía y `id_muestra_laboratorio` separa el identificador de muestra CIA
del número de informe. CIA M1/M2/M3 conserva la fecha
analítica vacía cuando solo se informa emisión. LASA conserva la fecha analítica
reportada y añade la emisión del informe, diferenciada de la fecha de versión
del formulario.

`incertidumbre_original` conserva la notación extraída de LASA. `incertidumbre`
contiene su valor numérico solo cuando la notación es completa. Las medianas
`mediana_reportada` y `mediana_calculada` son metadatos por muestra repetidos en
sus réplicas para QA/QC y no añaden observaciones al resumen. Todas corresponden
a la misma unidad que `valor`.

`bandera_calidad` registra `incertidumbre_incompleta`,
`mediana_reportada_discrepante`, `masas_fuera_de_orden_fisico` y
`porcion_incinerada_excede_masa_seca_disponible`. Se propaga al resumen
intrajornada sin alterar cifras, excluir réplicas ni cambiar `uso_modelo`.
La comparación de masas usa una tolerancia numérica de 10⁻⁹ g para errores de
coma flotante; no representa incertidumbre instrumental. La elegibilidad y
activación siguen sujetas a la revisión científica y la configuración vigente.

## Variables de flujo masico e inventario

| Variable en codigo | Nombre recomendado para la tesis | Definicion | Unidad | Fuente del dato | Formula usada | Script donde se calcula | Archivo de salida donde aparece | Seccion de tesis |
|---|---|---|---|---|---|---|---|---|
| `estiercol_recolectado_anual` | Flujo anual de estiércol fresco recolectado | Cantidad publicada para las actividades de ordeño evaluadas; no equivale a la excreción fisiológica de 24 horas. | kg/año | `Academic_documents/references/Sanchez-ganado.pdf`; `Academic_documents/references/parametros_operativos_sanchez_2026.csv` | Valor publicado usado directamente: 17 525,1 | `scripts/compute_masa_etapas_escenarios.py` | `processed/masa_total_escenario_etapa.csv` | Inventario de ciclo de vida: flujos de actividad |
| `agua_lavado_diaria` | Consumo diario de agua de lavado | Consumo promedio publicado para el lavado durante las actividades evaluadas. | L/día | `Academic_documents/references/Sanchez-ganado.pdf`; `Academic_documents/references/parametros_operativos_sanchez_2026.csv` | `agua_lavado_diaria * dias_ano` | `scripts/compute_masa_etapas_escenarios.py` | `processed/masa_total_escenario_etapa.csv` | Inventario de ciclo de vida: aguas verdes y purines |
| `fraccion_remanente` | Fracción de estiércol remanente en sala | Proporción teórica no recuperada mediante paleado respecto a la masa depositada durante 3,5 horas. | adimensional | Parámetros publicados y supuesto conservador del TFG de 7 % del peso vivo por día | `1 - estiercol_recolectado_animal / (peso_vivo * 0,07 * permanencia / 24)` | `scripts/compute_masa_etapas_escenarios.py` | `processed/masa_total_escenario_etapa.csv` | Inventario de ciclo de vida: formación de aguas verdes |
| `boniga_kg` | Masa de estiércol por etapa | A1 usa la masa recolectada; A2 aplica el factor integrado de transformación; A3/A4 usan el remanente; B1/B2 usan el total teóricamente depositado. En A1/A2/A3/B1 es la masa de actividad para CH₄ de manejo, sin agua. | kg/año | Parámetros operativos Sánchez-Romero y Brenes-Gamboa (2026); supuesto conservador del TFG; transformación interjornada vigente de A2 | Definición explícita por etapa y validación de igualdad del flujo de referencia entre escenarios | `scripts/compute_masa_etapas_escenarios.py` | `processed/masa_total_escenario_etapa.csv` | Inventario de ciclo de vida: masas de actividad |
| `agua_l` | Flujo de agua de lavado por escenario y etapa | Volumen anualizado incorporado únicamente a las etapas de aplicación A4 y B2. | L/año | Parámetros operativos Sánchez-Romero y Brenes-Gamboa (2026) | `686,5 * 365`, con control de inclusión por etapa | `scripts/compute_masa_etapas_escenarios.py` | `processed/masa_total_escenario_etapa.csv` | Inventario de ciclo de vida: aguas verdes y purines |
| `masa_total_kg_eq` | Masa equivalente total por etapa | Campo de masa equivalente: en A1/A2/A3/B1 coincide con la masa de actividad de estiércol sin agua; en A4/B2 incorpora el agua de lavado para representar la mezcla y su dilución. No es la masa funcional de referencia, un impacto ni una masa de estiércol que escale indiscriminadamente emisiones. | kg eq/año | `processed/masa_total_escenario_etapa.csv` | `(boniga_kg + agua_l) × factor_masa_total_override`, con `1 L agua = 1 kg equivalente` y factores de inclusión por etapa | `scripts/compute_masa_etapas_escenarios.py`; el exportador de emisiones conserva este campo, pero las filas productivas del ledger ya están anualizadas | `processed/masa_total_escenario_etapa.csv`; `processed/ACV_resumen_emisiones.csv` | Inventario de masas y dilución; no genera una segunda masa de N ni emisiones |
| `mass_ratio_integrado` / `factor_restante_a2` | Razón estimada de masa húmeda fresco a precompostado | Razón inferida mediante conservación supuesta de cenizas, calculada por jornada e integrada con igual peso temporal; no es rendimiento ni salida pesada de A1. | kg/kg | Promedios gravimétricos de materia seca sobre masa húmeda y cenizas sobre materia seca, por jornada; `processed/muestreos_transformacion_masa_interjornada.csv` | Por jornada: `(cenizas_fresco/cenizas_precompostado) × (MS_fresco/MS_precompostado)`; después media temporal de factores | `scripts/build_sampling_integration.py` | `processed/muestreos_transformacion_masa_interjornada.csv`; `processed/masa_total_escenario_etapa.csv` | Masa húmeda inferida de entrada a A2; no cierra balance de agua o sólidos |
| `masa_total_kg_eq` en A4/B2 | Mezcla equivalente de aplicación | A4 representa aguas verdes y B2 purines: cada mezcla incluye la masa de estiércol de su flujo y el agua de lavado. El N aplicado procede del N total propagado desde A3/B1, no de multiplicar esta mezcla por una concentración experimental. | kg eq/año | `processed/masa_total_escenario_etapa.csv`; ledger productivo | `boniga_kg + agua_l × 1 kg/L`, con los factores de inclusión vigentes | `scripts/compute_masa_etapas_escenarios.py`; `scripts/reactive_n_ledger.py` | `processed/masa_total_escenario_etapa.csv`; `processed/reactive_n_ledger.csv` | Inventario de mezclas y concentración diagnóstica |

La estimación A1→A2 presupone que no se agregan ni retiran cenizas y que los
materiales caracterizados representan la misma corriente. La masa de A2
(`boniga_kg`, 7 429,968647 kg/año) es inferida a partir de la masa fresca de A1
(17 525,1 kg/año) y la razón 0,4239615549830651; coincide numéricamente con
la masa de actividad de CH₄ y con la entrada por residuo del factor Komakech
para NH₃. La disminución húmeda no es una medición de evaporación ni de
degradación. Solo hay humedades de muestras, sin flujos de agua agregada,
evaporada, drenada o pérdidas de sólidos cuantificados. El agua de lavado
registrada corresponde a aguas verdes y purines, no a A1/A2. El N total y TAN
productivos de A2 se propagan desde A1; la masa inferida y el N analítico del
precompostado conforman únicamente el benchmark experimental.

La **masa funcional de referencia** es el mismo flujo anual de estiércol fresco
que sustenta ambos escenarios y sirve de denominador para expresar los impactos
por 1 kg. Se distingue de la **masa de actividad** de cada etapa, de la
**mezcla equivalente** de A4/B2 y del **N propagado** por el ledger. La mezcla
equivalente puede servir para un contraste de concentración por dilución, pero
no crea una segunda entrada física de N.

En la auditoría auxiliar del ledger, `derived_n_reference_kg` designa una
cantidad calculada y nunca una masa medida directamente. Para A1 corresponde al
benchmark parcial construido con N del precompostado y masa A2 inferida; para
A3/B1 corresponde al escenario teórico que multiplica la concentración M2 por
la mezcla anual A4/B2. `model_minus_derived_reference_kg` y
`relative_difference_vs_derived_reference_pct` comparan el modelo con esas
referencias derivadas. El cierre matemático y estas diferencias son controles
QA/QC; no constituyen validación experimental ni identifican pérdidas físicas.

La masa funcional de referencia de aproximadamente 26 278,7 kg/año es un
**resultado calculado**, no un dato publicado directamente. Sánchez-Romero y
Brenes-Gamboa (2026) aportan la masa viva media, la población, la permanencia en
sala, el estiércol recolectado por animal y el total anual recolectado. El TFG
adopta por separado el 7 % de la masa viva por día como supuesto de generación,
prorratea esa generación por 3,5/24, obtiene la fracción recolectada a partir de
2,7 kg/animal y divide los 17 525,1 kg/año publicados entre dicha fracción. La
precisión completa se conserva en el cálculo; la presentación académica se
redondea de acuerdo con la precisión de las entradas.

## Condiciones físicas y temporales

| Condición | Significado académico | Naturaleza | Fuente responsable | Uso en el modelo | Efecto numérico |
|---|---|---|---|---|---|
| A1: aproximadamente 3–4 semanas | Duración habitual comunicada entre 21 días y cerca de un mes; no equivale a seguimiento cronometrado ni a una medición exacta de 28 días. | Comunicación primaria de campo con informante clave | `Academic_documents/registro_evidencia_experimental_primaria.md`; registro retrospectivo de operaciones; `DECISIONES_METODOLOGICAS_TFG.md` | Contextualiza A1; no escala factores IPCC o EMEP/EEA. | No directo |
| A2: aproximadamente 13 semanas | Operación regular desde el ingreso del material precompostado a las camas; excluye A1. No describe la edad de una muestra ni un producto final muestreado. | Dato operativo confirmado y respaldo bibliográfico del proceso en el mismo lombricario | Registro primario; Vargas Sarmiento (2023), sección 5.2.2.1, p. 14, y sección 6.1.3, p. 25 | Contextualiza A2; no escala factores IPCC, EMEP/EEA o Komakech. | No directo |
| `pump_washes_per_day` y `pump_wash_minutes` | Dos lavados diarios y 8,1 min por evento como referencia de mayo de 2022 a mayo de 2023. | Información secundaria publicada. El tiempo de lavado aproxima las horas de bomba como supuesto. | Sánchez-Romero y Brenes-Gamboa (2026), metodología, ecuación 1 y cuadros 1 y 3. `processed/acv_parametros_operativos.csv`. | Anualiza la electricidad de lavado con frecuencia diaria independiente del vaciado. | Sí, inventario eléctrico y cambio climático |
| Lavado comunicado en 2026 | Dos lavados cada tres días y aproximadamente siete minutos por lavado. | Comunicación primaria de campo | Registro retrospectivo de operación y registro primario experimental | Contexto de las campañas y perturbación de la energía de bombeo en M3-07B1, con volumen de agua y tractor fijos. | Comparación operativa en `outputs/sensibilidad_acv/sensibilidad_bombeo.csv` |
| Vaciado de la tanqueta cada ~3 días | Frecuencia operativa representativa para almacenamiento y aplicación. | Comunicación primaria de campo con Saúl Brenes Gamboa, basada en consulta al personal operativo | Registro retrospectivo respaldado por la visita del 25-08-2026. `processed/acv_parametros_operativos.csv`. | Anualiza el tractor y cañón en una operación independiente del lavado. | Sí, inventario de diésel |
| Jueves por la tarde–lunes por la mañana | Intervalo de acumulación previo a cada muestreo líquido, con entradas continuas y dos lavados; no fue una carga estática. | Condición específica de campaña | `Academic_documents/registro_evidencia_experimental_primaria.md` | Describe la procedencia de las muestras. El registro primario identifica el rebalse extraordinario de purines M2 y la limitación de representatividad del ciclo. | No |
| MCF de 38 % en A3/B1 | Proxy IPCC de un mes para almacenamiento líquido en clima tropical húmedo; no es un MCF medido a tres días. | Supuesto o proxy metodológico | `DECISIONES_METODOLOGICAS_TFG.md`; tabla de factores IPCC | Factor activo de CH₄ sin escalado temporal lineal. | Sí |
| Mineralización de 10 % en A3/B1 | Aproximación EMEP por defecto, no escalada por tres días. | Supuesto o proxy metodológico | `DECISIONES_METODOLOGICAS_TFG.md`; parámetros del ledger | Actualiza TAN antes de las pérdidas de almacenamiento. | Sí |
| B₀ de 0,24 m³ CH₄/kg SV | Default IPCC para ganado lechero de alta productividad en otras regiones, aprobado como proxy central; no es medición local. | Default o proxy metodológico | IPCC 2019, tabla 10.16A; `DECISIONES_METODOLOGICAS_TFG.md` | Capacidad máxima de producción de CH₄ en A1/A2/A3/B1; conserva incertidumbre de especie y dieta. | Sí |

## Variables de emisiones

| Variable en codigo | Nombre recomendado para la tesis | Definicion | Unidad | Fuente del dato | Formula usada | Script donde se calcula | Archivo de salida donde aparece | Seccion de tesis |
|---|---|---|---|---|---|---|---|---|
| `VS_T` | Sólidos volátiles en base húmeda | Fracción de sólidos volátiles convertida desde % base seca usando la fracción de materia seca integrada del material pertinente. | kg SV/kg masa húmeda | `processed/acv_parametros_escenario_etapa.csv` | `(vs_t_pct / 100) × fraccion_masa_seca` | `scripts/acv_masa_seca.py`; consumido para CH₄ de manejo en A1/A2/A3/B1 | No se exporta directamente; afecta `processed/ACV_resumen_emisiones.csv` | Conversión de unidades y parámetros IPCC |
| `N_total` / `TAN` | Pools secuenciales de nitrógeno | N total es el ledger físico principal y TAN su subpool amoniacal. A2, A4 y B2 reciben ambos pools de la etapa previa. | kg N/año | N total del estiércol fresco y TAN/N = 0,60 de EMEP/EEA 2023 | Balance por pérdidas explícitas EMEP e IPCC, con `0 ≤ TAN ≤ N_total` | `scripts/reactive_n_ledger.py` | `processed/reactive_n_ledger.csv` | Inventario físico de nitrógeno reactivo |
| `CH4_ec1` / `ch4_total_kg` | Emisiones de metano | Emisión estimada de CH₄ en A1/A2/A3/B1 mediante sólidos volátiles, B₀, MCF, AWMS y la masa de actividad de estiércol sin agua. | kg CH₄/año | Parámetros de laboratorio, factores IPCC, masa de actividad por etapa y parámetros canónicos del ledger | `VS_T × B₀ × densidad_CH₄ × (MCF/100) × AWMS × masa de actividad` | `scripts/reactive_n_ledger.py`; ecuación general en `scripts/ecuaciones_acv.py` | `processed/ACV_resumen_emisiones.csv`; `processed/acv_impacto_por_etapa_escenario.csv` | B₀=`dairy_b0_m3_ch4_per_kg_vs`; densidad=`ch4_density_kg_per_m3`; AWMS=`awms_assigned_stream_fraction` en `processed/reactive_n_ledger_parameters.csv` |
| `N2O_ec2` | N₂O directo por gestión de estiércol | Emisión IPCC calculada una sola vez sobre N total. | kg N₂O/año | EF3 IPCC y N total propagado | `N_total × EF3 × 44/28` | `scripts/reactive_n_ledger.py` | `processed/ACV_resumen_emisiones.csv` | N₂O directo de A1–B1 |
| `N2O_ec14` | N₂O directo por aplicación al suelo | Emisión IPCC sobre N total aplicado, sin sustituir la base por N remanente. | kg N₂O/año | EF1 = 0,006 y N aplicado propagado | `N_aplicado × EF1 × 44/28` | `scripts/reactive_n_ledger.py` | `processed/ACV_resumen_emisiones.csv` | N₂O directo de A4/B2 |
| `N2O_ec5` / `N2O_ec16` | N₂O indirecto por volatilización | Consecuencia de NH₃-N + NOx-N explícitos; FracGas solo es benchmark. | kg N₂O/año | EMEP/Komakech e IPCC EF4 | `(NH3-N + NOx-N) × EF4 × 44/28` | `scripts/reactive_n_ledger.py` | `processed/ACV_resumen_emisiones.csv` | N₂O indirecto por deposición atmosférica |
| `N2O_ec6` / `N2O_ec18` | N₂O indirecto por lixiviación/escorrentía | Consecuencia de la masa de N que abandona el suelo por ruta hídrica. | kg N₂O/año | FracLEACH y EF5 IPCC | `N_lixiviado × EF5 × 44/28` | `scripts/reactive_n_ledger.py` | `processed/ACV_resumen_emisiones.csv` | N₂O indirecto de rutas hídricas |
| `NH3_ec12` / `NH3_ec20` | Emisiones explícitas de amoniaco | NH₃-N calculado sobre TAN mediante EMEP, salvo A2 con Komakech, y convertido mediante 17/14. | kg NH₃/año | EMEP/EEA 2023; Komakech et al. (2016) | `NH3-N × 17/14` | `scripts/reactive_n_ledger.py` | `processed/ACV_resumen_emisiones.csv` | Inventario de NH₃ |
| Factor Komakech de A2 | Proxy experimental de NH₃ del lombricompostaje | Factor estimado en reactores pequeños de Kampala a partir de concentraciones medidas y flujo de aire aproximado mediante el índice respirométrico dinámico; el denominador se interpreta como masa húmeda de residuo orgánico de entrada a partir de la unidad funcional y el balance en base húmeda del artículo. | 12,8 g NH₃/Mg de entrada húmeda | Komakech et al. (2016), DOI 10.1016/j.jenvman.2016.06.028 | `masa_húmeda_A2 / 1000 × 12,8 / 1000`; para el ledger, `NH₃-N = NH₃ × 14/17` | `scripts/reactive_n_ledger.py` | `processed/reactive_n_ledger.csv`; `processed/ACV_resumen_emisiones.csv` | Proxy con diferencias de escala, alimentación, clima, duración y operación; no reinicializa N total ni TAN |
| Factores EMEP de NO y N₂ de A2 | Proxies metodológicos de almacenamiento sólido para lombricompostaje | Aplicación provisional aprobada por ausencia de una categoría EMEP/EEA específica de vermicompostaje. | 0,010 kg NO-N/kg TAN; 0,300 kg N₂-N/kg TAN | EMEP/EEA 2023, capítulo 3.B, tabla 3-10 | Cada factor se aplica una sola vez al pool residual de TAN que A2 recibe de A1; ambas pérdidas reducen TAN y N total | `scripts/reactive_n_ledger.py` | `processed/reactive_n_ledger.csv`; auditoría del ledger | El factor de N₂ es de alta influencia y constituye incertidumbre de representatividad; no es una decisión abierta ni se sustituye automáticamente por una relación IPCC N₂:N₂O |
| `NOx_as_NO2` | Óxidos de nitrógeno reportados como NO₂ | Convención de reporte EMEP; el ledger convierte a NOx-N con 14/46. | kg NO₂/año | EMEP/EEA 2023 capítulos 3.B y 3.D | Factor por TAN en manejo o 0,04 kg NO₂/kg N aplicado | `scripts/reactive_n_ledger.py` | `processed/ACV_resumen_emisiones.csv` | Inventario explícito de NOx |
| `NO3_ec13` / `NO3_ec21` | Nitrato procedente de rutas hídricas | Solo el N lixiviado o escurrido desde suelo se convierte a nitrato. | kg NO₃⁻/año | IPCC 2019 capítulo 11 | `N_lixiviado × 62/14`; no se descuenta N₂O indirecto | `scripts/reactive_n_ledger.py` | `processed/ACV_resumen_emisiones.csv` | Inventario de NO₃⁻ |
| `frac_leach_ms` efectivo en A2 | Fracción de N modelada como pérdida por lixiviación en lombricompostaje | Parámetro específico igual a cero por infraestructura bajo techo e impermeabilizada. | adimensional | Vargas Sarmiento (2023); observación directa | Sin pérdida hídrica productiva en A2 | `scripts/reactive_n_ledger.py` | `processed/reactive_n_ledger.csv` | Supuesto específico de A2 |
| Contraste Jjagwe de A2 | Indicadores IPCC y experimentales normalizados por materia seca de entrada | Benchmark bibliográfico, no inventario oficial | g CH₄/kg MS; mg N₂O/kg MS; kg N₂O-N/kg N; kg CO₂-eq/kg MS | Jjagwe et al. (2019), DOI 10.3390/su11195173; parámetros, masa, emisiones y factores activos | Masa seca = masa húmeda A2 × fracción MS; N₂O directo = `N2O_ec2`; caracterización armonizada con factores TFG | `scripts/generate_a2_jjagwe_benchmark.py` | `processed/a2_ipcc_jjagwe_benchmark.csv`; metodología y resultados generados | Contraste interpretativo; excluye N₂O indirecto, CO₂ experimental y eutrofización experimental |

## Variables de impacto ambiental

| Variable en codigo | Nombre recomendado para la tesis | Definicion | Unidad | Fuente del dato | Formula usada | Script donde se calcula | Archivo de salida donde aparece | Seccion de tesis |
|---|---|---|---|---|---|---|---|---|
| `factor` EF 3.1 | Factor por identidad de flujo elemental, compartimento y categoría | Convierte emisiones directas al indicador EF 3.1 correspondiente. | Según categoría | Comisión Europea/JRC, tabla oficial EF 3.1 | Valor tabulado por flujo elemental | `scripts/compute_acv_impact_equivalents.py` | `processed/acv_factores_equivalencia.csv` | Cambio climático y eutrofización |
| `impacto_calentamiento_global_kg_co2eq` | Cambio climático total del escenario | Total combinado IMN–EF; electricidad agregada y emisiones elementales caracterizadas. | kg CO₂-eq/año | Inventarios de manejo y recursos; factores IMN y EF separados | manejo + electricidad + diésel | `scripts/compute_acv_impact_equivalents.py` | Impactos por etapa y escenario, gráficos | Cambio climático total |
| `impacto_eutrofizacion_terrestre_mol_neq` | Eutrofización terrestre | NH₃ y NOx atmosféricos caracterizados mediante EF 3.1. | mol N-eq/año | Inventario explícito y factores EF 3.1 | NH₃×13,47 + NOx×4,26 | `scripts/compute_acv_impact_equivalents.py` | Impactos por etapa y escenario | Categoría independiente |
| `impacto_eutrofizacion_marina_kg_neq` | Eutrofización marina | NH₃, NOx y NO₃⁻ a agua dulce caracterizados mediante EF 3.1. | kg N-eq/año | Inventario explícito y factores EF 3.1 | NH₃×0,092 + NOx×0,389 + NO₃⁻×0,226 | `scripts/compute_acv_impact_equivalents.py` | Impactos por etapa y escenario | NO₃⁻ ya está en masa molecular |
| Inventario operativo | Electricidad y diésel foreground | Consumos físicos anualizados y normalizados. Los 30 min por vaciado son una estimación aproximada comunicada por Saúl Brenes Gamboa después de consultar al personal operativo, no una medición instrumentada; el consumo de 3 L/h es un supuesto del estudio. | kWh/año; L/año | Comunicación primaria de campo, placa, publicación y supuestos identificados | Ecuaciones parametrizadas | `scripts/compute_operational_inventory.py` | Inventario operativo y exportación foreground | Tratamiento climático IMN y EF 3.1 |
| `ch4_total_kg` | CH₄ total por etapa para impacto | CH₄ biogénico del manejo; excluye el CH₄ fósil de diésel. | kg CH₄/año | `processed/ACV_resumen_emisiones.csv` | `CH4_ec1` convertido a numérico | `scripts/compute_acv_impact_equivalents.py` | `processed/acv_impacto_por_etapa_escenario.csv` | Resultados de emisiones e impactos |
| `n2o_total_kg` | N₂O total por etapa para impacto | Suma de N₂O del manejo directo e indirecto; excluye combustión. | kg N₂O/año | `processed/ACV_resumen_emisiones.csv` | `N2O_ec14 + N2O_ec2 + N2O_ec5 + N2O_ec6 + N2O_ec16 + N2O_ec18` | `scripts/compute_acv_impact_equivalents.py` | `processed/acv_impacto_por_etapa_escenario.csv` | Resultados de emisiones e impactos |
| `nh3_total_kg` | NH₃ total por etapa para impacto | Suma de columnas de NH₃ desde manejo de estiércol y suelos gestionados. | kg NH₃/año | `processed/ACV_resumen_emisiones.csv` | `NH3_ec12 + NH3_ec20` | `scripts/compute_acv_impact_equivalents.py` | `processed/acv_impacto_por_etapa_escenario.csv` | Resultados de emisiones e impactos |
| `no3_total_kg` | NO₃⁻ total por etapa para impacto | Suma de columnas de NO₃⁻ desde manejo de estiércol y suelos gestionados. | kg NO₃⁻/año | `processed/ACV_resumen_emisiones.csv` | `NO3_ec13 + NO3_ec21` | `scripts/compute_acv_impact_equivalents.py` | `processed/acv_impacto_por_etapa_escenario.csv` | Resultados de emisiones e impactos |

## Controles de trazabilidad vigentes

- `VS_T` es una fracción interna de sólidos volátiles en base húmeda calculada
  desde parámetros activos. No se exporta como columna autónoma del inventario;
  puede reconstruirse con materia seca y sólidos volátiles de la misma corrida.
- El ledger vigente exporta N total y TAN de entrada y salida, NH₃-N, NOx-N,
  N₂-N, N₂O-N y pérdidas hídricas por etapa en `processed/reactive_n_ledger.csv`.
  Los nombres `N_volatilization_MMS`, `N_leaching_MMS`, `N_G_mm`, `N_L_mm`,
  `N_ATD_sm` y `N_L_sm` corresponden al esquema histórico de cuadernos, no
  identifican salidas faltantes del ledger actual ni autorizan reintroducir el
  reparto 50/50 o una segunda masa basada en FracGas.
- Los factores IPCC activos (`MCF`, `EF3`, `frac_leach_ms`, `EF1`, `EF4`, `EF5`)
  requieren trazabilidad bibliográfica en las tablas finales. `frac_gas_ms` se
  conserva solo como benchmark y no genera una emisión adicional.
- La caracterización productiva de emisiones elementales usa los factores EF
  3.1 de `processed/acv_factores_equivalencia.csv` por flujo, compartimento y
  categoría. Las constantes históricas `CH_4_eq = 21`, `N_2_O_eq = 310`,
  `NH_3_eq = 0.35`, `NO_3_eq = 0.095` de `scripts/ecuaciones_acv.py` y
  `gwp_ch4 = 21`, `gwp_n2o = 310` de los parámetros del ledger no sustituyen
  esos factores: las dos últimas se usan en un contraste diagnóstico. La
  electricidad usa el factor agregado IMN separado y el diésel usa masas
  físicas IMN caracterizadas con EF 3.1.
- `journey_source_status` clasifica la declaración de cada jornada como
  `no_disponible`, `declarada_incompleta` o `completa`. La distinción es un
  control previo a la ingestión: no crea observaciones y evita que una fracción
  de M3 llegue al resumen intrajornada o a la integración.

## Desglose climático operativo IMN–EF 3.1

| Variable | Significado y cálculo | Fuente responsable |
|---|---|---|
| `clima_manejo_ef31_kg_co2eq` | Subtotal previo del manejo: CH₄ biogénico × 27 + N₂O del manejo × 273 | LCIA; resumen de emisiones del manejo |
| `clima_electricidad_imn_kg_co2eq` | kWh × factor IMN consumo 2025; resultado agregado, no flujo elemental | Inventario operativo; tabla canónica IMN |
| `co2_fosil_diesel_kg` | L × 2,613 kg/L | Inventario operativo; IMN p. 3 |
| `ch4_fosil_diesel_kg` | L × 0,382 g/L ÷ 1000 | Inventario operativo; IMN p. 3, proxy agrícola |
| `n2o_combustion_diesel_kg` | L × 0,02442 g/L ÷ 1000; N₂O molecular | Inventario operativo; IMN p. 4, proxy agrícola |
| `clima_diesel_ef31_kg_co2eq` | CO₂ fósil × 1 + CH₄ fósil × 29,8 + N₂O combustión × 273 | LCIA; factores EF 3.1 por identidad elemental |
| `clima_recursos_operativos_kg_co2eq` | Electricidad + diésel, contribuciones disjuntas | LCIA |

Los cuatro subtotales se conservan por etapa y escenario y con sufijo
`_por_kg_estiercol_fresco` para normalización. La observación operativa de 2026
anualizada no equivale a un año instrumental; 2025 es proxy del factor eléctrico.
La selección, frontera y discrepancia editorial IMN se rigen por la sección 15
de `DECISIONES_METODOLOGICAS_TFG.md`.
