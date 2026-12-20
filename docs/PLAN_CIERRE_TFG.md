# Plan operativo de cierre del TFG

## Estado

La integración experimental definitiva quedó aprobada hasta M3-05. Sus
fuentes, exclusiones y limitaciones están documentadas en el registro primario.
M3-06 regeneró el ACV con M3 y su revisión supervisora fue aprobada. M3-07A
cerró el diagnóstico de N y M3-07A2 documentó el régimen de lavado y el
rebalse extraordinario de purines M2. M3-07A3 actualizó el aporte climático
del bombeo según la referencia publicada y recibió aprobación supervisora.
M3-07B1 actualizó la sensibilidad climática con M3 y documentó la exploración
conjunta MCF–B₀ y la alternativa energética del bombeo. Su revisión supervisora
fue aprobada. M3-07B2 evaluó la sensibilidad del nitrógeno y la clasificación
de la eutrofización y recibió aprobación supervisora. M3-08A incorporó la
corrida definitiva y las sensibilidades aprobadas a las tablas, figuras y
resúmenes intermedios y recibió aprobación supervisora. M3-08B actualiza la
metodología y prepara su generación controlada con insumos M3. Su revisión
supervisora está pendiente. Resultados, conclusiones e integral conservan
sus versiones **PROVISIONAL M1–M2**.
La consulta al CIA sobre la comparabilidad analítica de M1 y la verificación
Python–SimaPro con M3 siguen pendientes.

## Preparación académica del manuscrito previa a M3

La auditoría integral de la Unidad 0 confirmó la arquitectura reproducible e
identificó correcciones académicas y científicas que deben resolverse antes de la
integración final. Las unidades de preparación no retiran la etiqueta
PROVISIONAL M1–M2 ni anticipan resultados de M3 o de la repetición de SimaPro.

### Seguimiento compacto de observaciones

| ID | Unidad responsable | Estado actual | Fuente documental responsable |
|---|---|---|---|
| OBS-01 | Unidad 1 | Cerrada tras revisión supervisora | Generador integral y reglas de redacción académica |
| OBS-02 | Unidad 1 | Cerrada tras revisión supervisora | Generador integral y registro bibliográfico |
| OBS-03 | Unidad 1 | Cerrada tras revisión supervisora | Generador integral y documentación de gobierno |
| OBS-04 | Unidad 2 | Cerrada tras revisión supervisora | Generadores académicos, diccionario de trazabilidad y fuente operativa publicada |
| OBS-05 | Unidad 2 | Cerrada tras revisión supervisora | Registro primario, parámetros operativos y decisiones metodológicas |
| OBS-06 | Unidad 2 | Cerrada tras revisión supervisora | Registro primario, matriz de procedencia y generadores académicos |
| OBS-07 | Unidad 3A | Cerrada tras revisión supervisora | Registro primario y generador integral |
| OBS-08 | Unidad 4B | Cerrada tras revisión supervisora en la Unidad 6 | Generador integral y reglas de formato Word |
| OBS-09 | Unidad 4B | Cerrada tras revisión supervisora en la Unidad 6 | Generador integral y reglas de formato Word |
| OBS-10 | Unidad 3B | Cerrada tras revisión supervisora | Catálogo fotográfico y generador de figuras integrales |
| OBS-11 | Unidad 3A | Cerrada tras revisión supervisora | Registro primario y generadores académicos |
| OBS-12 | Unidad 3A | Cerrada tras revisión supervisora | Registro primario y generadores académicos |
| OBS-13 | Unidad 3B | Cerrada tras revisión supervisora; se conserva el límite de identificación del horno | Catálogo fotográfico, registro primario y generador de figuras integrales |
| OBS-14 | Unidad 4A | Cerrada tras revisión supervisora | Generador integral, utilidad OMML y reglas de formato Word |
| OBS-15 | Unidad 4B | Cerrada tras revisión supervisora en la Unidad 6 | Registro bibliográfico, factores IMN y generadores académicos |
| OBS-16 | Unidades 5A–5B y unidad de incorporación académica | Contraste provisional M1–M2 incorporado y validado técnicamente en metodología, resultados, discusión y conclusiones; revisión supervisora pendiente. La actualización científica definitiva permanece pendiente después de M3 | Generador integral, decisiones metodológicas, ledger de N, salidas auxiliares QA/QC y fuentes experimentales |

## Integración experimental de M3

El contrato conserva el diseño y las comprobaciones de completitud. El
registro primario contiene la evidencia de ejecución. M3-05 declaró las cinco
fuentes, validó la ingestión y completó la integración experimental de sólidos,
nitrógeno líquido y transformación de masa. M3-06 promovió conjuntamente
los parámetros experimentales y las masas mediante el orquestador canónico.

## Incorporación académica Python–SimaPro de EF 3.1

La metodología y los insumos reproducibles para verificar externamente la
caracterización EF 3.1 se encuentran en
`docs/PROTOCOLO_QA_QC_SIMAPRO_EF31.md` y
`outputs/qa_qc_simapro_ef31/`. La sesión PROVISIONAL M1–M2 fue ejecutada el
2026-10-07 y su evidencia quedó integrada. Sus métodos, resultados, interpretación
y limitaciones se incorporaron al documento integral PROVISIONAL M1–M2 para la
revisión del comité asesor. Esta unidad no altera el inventario, los factores, la
arquitectura IMN ni los resultados científicos canónicos. La comprobación
agregada deberá repetirse después de incorporar y validar M3.

## Siguiente transición científica prevista

Someter M3-08B a revisión supervisora. M3-08C actualizará la narrativa de
resultados, discusión y conclusiones y sus controles de consistencia contra
los productos M3. M3-08D ensamblará y validará el documento integral con los
componentes revisados.

## Dependencias y bloqueos

- M3-08C parte de las tablas y figuras M3-08A aprobadas y del capítulo M3-08B revisado. M3-08D requiere además la validación de la narrativa de M3-08C.
- La discusión completa y las conclusiones finales requieren la nueva corrida y su revisión.
- La trazabilidad final objetivos–resultados–conclusiones se realizará después de M3 sobre la corrida definitiva.
- La verificación bibliográfica restante se limita a las fuentes activas aún
  marcadas de forma específica en `docs/REFERENCIAS_TFG.md`; no reabre las
  referencias ya cotejadas ni impide el cierre académico provisional pre-M3.
- La repetición definitiva de la verificación EF 3.1 requiere primero regenerar
  y validar el ACV con M3 y después acceder nuevamente a la instalación UCR de SimaPro.

## Próximos hitos

1. Revisar el capítulo y la generación de M3-08B.
2. Actualizar resultados, discusión, conclusiones y recomendaciones en M3-08C y ensamblar el integral en M3-08D.
3. Completar la trazabilidad final entre objetivos, resultados y conclusiones.
4. Completar, antes de la versión definitiva, los pendientes bibliográficos
   específicos conservados en `docs/REFERENCIAS_TFG.md`.
5. Efectuar después de M3 la revisión editorial e institucional final del
   documento integral definitivo.
6. Repetir la comprobación agregada EF 3.1 en SimaPro con la corrida M3 y
   actualizar la sección académica antes de tratarla como verificación definitiva.

## Paso de provisional a definitivo

Después de la revisión de la corrida M3 se actualizan la sensibilidad y las tablas y gráficos, luego los documentos por capítulo y el integral. La validación académica precede a la versión PDF.

La etiqueta del manuscrito integral **PROVISIONAL M1–M2** podrá retirarse cuando las validaciones cruzadas y la revisión académica confirmen la coherencia del conjunto definitivo de capítulos, referencias y productos M3.
