# Pipeline del ACV

## Caracterización e inventario operativo vigentes

El pipeline Python caracteriza las emisiones elementales del manejo y de
combustión de diésel mediante Environmental Footprint 3.1. La electricidad usa
el factor agregado IMN de consumo 2025 sobre el bombeo estimado con el régimen
publicado de mayo de 2022 a mayo de 2023. El total climático combina
el manejo, la electricidad y el diésel; no es un resultado exclusivamente EF 3.1.

`processed/acv_factores_imn_recursos_operativos.csv` contiene factores nacionales
por actividad; `processed/acv_factores_equivalencia.csv` conserva exclusivamente
factores EF 3.1, identificados por flujo elemental, compartimento y categoría.
El inventario operativo conserva las masas de CO₂ fósil, CH₄ fósil y N₂O de
combustión. Los resultados por etapa y escenario mantienen subtotales separados
de manejo, electricidad, diésel y recursos energéticos, además del total.

No se modelan cadenas completas de fondo mediante ecoinvent. SimaPro se utiliza
como herramienta externa de verificación independiente de la caracterización de
emisiones elementales; no es dependencia del pipeline ni proveedor de un total
a reimportar. La electricidad agregada IMN no se caracteriza de nuevo. El
protocolo, los casos reproducibles y el estado de la verificación se documentan
en `docs/PROTOCOLO_QA_QC_SIMAPRO_EF31.md`. La sesión presencial
PROVISIONAL M1–M2 se ejecutó el 2026-10-07; su evidencia permanece separada de
los resultados canónicos. El manuscrito M3 documenta ese contraste histórico
y el control interno de los subtotales EF 3.1 con los factores de la sesión.
La selección temporal y sectorial se documenta en la sección 15 de
`DECISIONES_METODOLOGICAS_TFG.md`. El inventario anualiza el agua publicada en
base diaria y calcula el bombeo con la frecuencia diaria de lavado. El periodo
de vaciado se usa para la aplicación con tractor y cañón. Los productores
mantienen fuentes y parámetros explícitos para cada actividad.

## Objetivo

Este proyecto calcula emisiones e impactos de análisis de ciclo de vida (ACV)
por etapa y escenario para el manejo de estiércol bovino en una lechería
especializada de Turrialba, Costa Rica. También genera tablas, gráficos y
documentos académicos para el TFG.

## Estado actual

La integración experimental definitiva de M3 está completada en M3-05. Los
sólidos y la transformación de masa integran M1, M2 y M3, mientras que el
nitrógeno total de aguas verdes y purines integra M2 y M3 por Kjeldahl. Cada
jornada elegible recibe igual peso.

M3-06 promovió los estimadores definitivos y regeneró el inventario y los
impactos. M3-07A3 consolidó la referencia publicada para el bombeo y actualizó
su aporte climático. M3-07B1 regeneró la sensibilidad climática con M3,
incluidos los umbrales de inversión y la alternativa energética de bombeo.
M3-07B2 evalúa la sensibilidad de la eutrofización a la concentración de N
fresco, la generación de estiércol y las cargas líquidas de aplicación.
Las tablas y figuras de tesis incorporan la corrida definitiva M3 y las
sensibilidades aprobadas y cuentan con revisión supervisora. M3-08B actualiza
el capítulo de metodología y su generación. M3-08C y M3-08C1 actualizan
resultados, discusión y conclusiones. M3-08D reúne los capítulos aprobados
en el manuscrito integral con M3 para revisión académica.
El estado de revisión y dependencias se mantiene en `docs/PLAN_CIERRE_TFG.md`.

En M1, cada sólido tuvo dos muestras compuestas de Bioenergía y otras dos
muestras independientes del laboratorio externo. En M2, tres muestras por
sólido fueron compartidas físicamente entre Bioenergía y LASA o CIA, con tres
réplicas gravimétricas por muestra en Bioenergía. El N del precompostado fue
determinado por Dumas sobre muestra seca/acondicionada por CIA a 80 °C durante
48 h; su conversión con la materia seca de Bioenergía a 105 °C durante 16 h
construye un benchmark húmedo de A2, no una reinicialización del ledger. C y C/N
permanecen exclusivamente como caracterización descriptiva.

Las decisiones metodológicas aprobadas se registran en
`DECISIONES_METODOLOGICAS_TFG.md`. No deben reinterpretarse ni modificarse al
regenerar el proyecto sin autorización del investigador.

La coordinación entre Mateo, ChatGPT y Codex, incluido el uso de reportes
temporales no versionados en `.codex_reports/`, se describe en
`CHATGPT_CODEX_WORKFLOW.md`.

## Documento maestro protegido

El documento maestro de referencia de formato es
`MASTER_escrito/TFG_ACV_Estiercol_MASTER.docx`. Es una fuente inmutable: los
generadores solo pueden consultarlo como referencia de formato y deben verificar
su hash antes y después de generar documentos. Nunca debe modificarse,
sobrescribirse, regenerarse ni usarse como destino. Todos los documentos
generados se guardan en `outputs/documentos_tfg/`.

## Crear el entorno virtual

Desde la raíz del proyecto:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Pipeline canónico

La capa experimental activa se reproduce con estos comandos:

```powershell
.venv\Scripts\python.exe scripts\build_sampling_ingestion.py
.venv\Scripts\python.exe scripts\validate_sampling_ingestion.py
.venv\Scripts\python.exe scripts\build_sampling_integration.py
.venv\Scripts\python.exe scripts\validate_sampling_integration.py
```

Para reproducir y comprobar la corrida científica sin regenerar figuras:

```powershell
.venv\Scripts\python.exe ACV_orquestador.py --sin-graficos
.venv\Scripts\python.exe scripts\validate_acv_outputs.py
```

La promoción exige la declaración completa de las jornadas y comprueba el
contenido de las fuentes mediante extracción canónica de solo lectura. Los
estimadores publicados deben corresponder a los resúmenes intrajornada vigentes.
El validador transversal comprueba parámetros, masas, N/TAN, emisiones, EF 3.1,
inventario operativo, inventario elemental y el contraste bibliográfico de A2.
Las pruebas académicas conservan controles de texto y gráficos sobre productos
de una misma corrida. La plantilla Word provisional rechaza los insumos M3
hasta su adecuación académica.

La presentación numérica de prosa, tablas y figuras se centraliza en
`scripts/scientific_numeric_presentation.py`. Los cálculos y archivos canónicos
conservan su precisión completa; la utilidad aplica únicamente el redondeo
editorial contextual definido en `docs/REGLAS_FORMATO_WORD.md`, incluida la
notación científica para impedir que una magnitud no nula aparezca como cero.

`ACV_orquestador.py` parte de la integración experimental vigente. En orden,
genera `processed/acv_parametros_escenario_etapa.csv`, calcula las masas,
anualiza recursos y genera masas de combustión con IMN, construye `processed/reactive_n_ledger.csv`, inicializa el resumen de emisiones,
ejecuta A1–B2, valida la presencia de las
seis etapas, calcula impactos, genera el contraste bibliográfico derivado de A2
y, cuando se ejecuta sin `--sin-graficos`, genera gráficos exploratorios en
`graphics_results/`. El contraste bibliográfico se deriva del inventario
oficial. El orquestador no escribe productos de ingestión o integración y no
ejecuta la sensibilidad, los generadores académicos ni la verificación externa.

Para regenerar la sensibilidad sobre la corrida M3 validada, ejecutar
`python scripts/generate_acv_sensitivity.py` para clima y el mismo comando
con `--nitrogeno` para eutrofización. Ambas ejecuciones reproducen primero los
impactos centrales, evalúan las perturbaciones en memoria y verifican la
vigencia de sus productos en `outputs/sensibilidad_acv/`. El alcance se detalla
en `README_METODOLOGIA.md`.

Con el ACV y las sensibilidades vigentes, regenerar y comprobar los productos
académicos intermedios:

```powershell
.venv\Scripts\python.exe scripts\generate_thesis_tables.py
.venv\Scripts\python.exe scripts\generate_thesis_graphics.py
.venv\Scripts\python.exe scripts\validate_academic_consistency.py
```

El resumen para redacción y el manifiesto gráfico enlazan las figuras y
tablas aprobadas de sensibilidad en su ubicación original. Los CSV de tesis
conservan la precisión de cálculo. El resumen presenta las cifras según la
política editorial y distingue los diagnósticos condicionados de los casos
con balance cerrado.

Con los insumos M3 ya publicados, genere el capítulo de metodología y sus
manifiestos con \`python scripts/generate_methodology_docx.py\`. El productor
verifica la promoción y la vigencia de tablas, gráficos y sensibilidades. Los
otros generadores Word mantienen el bloqueo de plantillas M1–M2 ante M3.

## Fronteras activas

- `processed/muestreos_integracion_interjornada.csv` contiene los estimadores experimentales definitivos y los resúmenes descriptivos.
- `processed/acv_parametros_escenario_etapa.csv` promueve N total, sólidos volátiles y materia seca hacia el ACV según las necesidades de cada etapa.
- `processed/muestreos_transformacion_masa_interjornada.csv` contiene los factores por jornada y el factor integrado fresco→precompostado.
- `processed/masa_total_escenario_etapa.csv` contiene las masas activas por etapa.

No todos los parámetros experimentales pasan por una sola tabla. La
caracterización química y la transformación de masa siguen fronteras separadas
que convergen en la corrida del ACV.

### Modelo activo de A2

A2 utiliza una arquitectura híbrida explícita: IPCC y la categoría de manejo
`composting_pasive` como aproximación para CH₄ y N₂O directo; Komakech et al.
(2016) como proxy experimental aprobado para NH₃; y EMEP/EEA de almacenamiento
sólido como proxy metodológico aprobado provisionalmente para NO y N₂. Mantiene
`FracLeachMS = 0` como parámetro específico de A2 en
`processed/ipcc_factores_manejo_overrides_etapa.csv`. La masa de A2 depende del
factor integrado de transformación fresco→precompostado.
Su N total y TAN de entrada proceden exclusivamente de la salida de A1; la
medición del precompostado se conserva como benchmark y no reinicializa el
balance.

### Ledger productivo de N total y TAN

`scripts/reactive_n_ledger.py` es la única implementación de las ecuaciones de
N reactivo para las cadenas independientes A1→A2, A3→A4 y B1→B2. Inicializa TAN
como 0,60 del N total únicamente en las fronteras de estiércol fresco y propaga
ambos pools entre etapas. Las pérdidas EMEP de NH₃-N, NOx-N y N₂-N reducen TAN
y N total; las pérdidas IPCC reducen N total sin asignarse automáticamente a
TAN. EF4 utiliza las especies volatilizadas explícitas y el NO₃⁻ procede solo de
rutas hídricas justificadas. Las mediciones intermedias son benchmarks.

`scripts/reactive_n_ledger_audit.py` genera productos de QA/QC consumiendo ese
mismo módulo; no contiene una implementación alternativa.

## Configuración manual vigente

Estas tablas se mantienen manualmente y no sustituyen las capas experimentales:

- `processed/modelo_etapa_overrides.csv`: selecciona el modelo de cada etapa.
- `processed/ipcc_sistemas_manejo_estiercol_factores.csv`: factores por sistema de manejo IPCC.
- `processed/ipcc_sistema_manejo_por_etapa.csv`: asignación de sistemas IPCC por etapa.
- `processed/ipcc_factores_manejo_overrides_etapa.csv`: excepciones específicas por escenario y etapa sin alterar factores genéricos.
- `processed/masa_total_factor_overrides.csv`: ajustes controlados de masa por etapa.

Los factores energéticos se verifican con `scripts/validate_ef31_operational_inventory.py`
y `tests/test_ef31_operational_inventory.py`; la validación integral los incluye.

El control interno de M3 y la integridad de la evidencia histórica se
comprueban sin exportar insumos:

```powershell
.venv\Scripts\python.exe -m unittest tests.test_simapro_ef31_qa.SimaProEF31QATests.test_m3_subtotals_with_observed_m1_m2_factors
.venv\Scripts\python.exe scripts\validate_simapro_session_evidence.py outputs\qa_qc_simapro_ef31\evidencia_sesion_2026-10-07
```

Para una eventual sesión futura, el generador `scripts/generate_simapro_ef31_qa.py`
deriva casos unitarios y cantidades de la corrida M3 desde las
fuentes activas, comprueba sus subtotales contra los impactos canónicos y excluye
la electricidad IMN agregada. No ejecuta SimaPro, no inspecciona evidencia
histórica ni reimporta resultados de la visita presencial. La evidencia fechada
y el registro observado se conservan por separado en
`outputs/qa_qc_simapro_ef31/`; su integridad se comprueba explícitamente con
`scripts/validate_simapro_session_evidence.py` sin modificar la fuente de verdad
Python.

El registro agregado histórico conserva seis observaciones de M1–M2 respaldadas
por los PDF de la sesión. Para M3, la prueba usa los factores registrados en
octubre y coteja los seis subtotales canónicos, con diésel elemental y sin
electricidad IMN agregada. Este control sustituye la repetición agregada que
estaba prevista. Ante cambios materiales del método, algoritmo, factores,
unidades o correspondencias, corresponde reevaluar el contraste externo.

## Incorporación experimental de M3

El diseño y los criterios de completitud se conservan en
`docs/CONTRATO_EXPERIMENTAL_M3.md`. Las cinco fuentes declaradas mediante
`scripts/sampling_ingestion_config.py` están completas. El registro primario
contiene las confirmaciones y limitaciones experimentales. La auditoría
generada se consulta en `auditoria_integracion_estadistica_interjornada.md`.

## Salidas principales

- `processed/ACV_resumen_emisiones.csv`
- `processed/reactive_n_ledger.csv`
- `processed/acv_impacto_por_etapa_escenario.csv`
- `processed/acv_impacto_total_por_escenario.csv`
- `outputs/tablas_tesis/`: tablas académicas y versiones para Word.
- `outputs/graficos_tesis/`: figuras académicas en PNG y SVG.
- `outputs/documentos_tfg/metodologia_desarrollada_tfg.docx`
- `outputs/documentos_tfg/resultados_desarrollados_tfg.docx`
- `outputs/documentos_tfg/conclusiones_desarrolladas_tfg.docx`
- `outputs/documentos_tfg/TFG_ACV_Estiercol_INTEGRAL_M3.docx`
- `outputs/documentos_tfg/reporte_validacion_documento_integral.md`
- `outputs/documentos_tfg/reporte_validacion_provisional_m1_m2.md` (registro histórico del manuscrito provisional)

Los archivos generados son productos regenerables del pipeline vigente. Las
tablas históricas `CIA_samples_table*` y `volatile_solids_*` pueden conservarse
por trazabilidad o usos auxiliares, pero no constituyen la ruta canónica actual
hacia el ACV.
