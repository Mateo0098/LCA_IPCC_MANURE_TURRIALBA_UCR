# Plan operativo de cierre del TFG

## Estado

La integración experimental definitiva de M3 está completada técnicamente en
M3-05, con revisión supervisora pendiente. Sus fuentes, exclusiones y
limitaciones están documentadas en el registro primario. El ACV y el
documento integral conservan el estado **PROVISIONAL M1–M2**. La siguiente
dependencia es promover los estimadores y regenerar el ACV como una corrida
coherente. La actualización del manuscrito y la repetición Python–SimaPro
dependen de la corrida nueva validada.

La primera evaluación determinística de sensibilidad del MCF del almacenamiento
líquido y de B₀ quedó implementada sobre la corrida **PROVISIONAL M1–M2**. Esta
fase comprueba reproducibilidad, respuesta paramétrica y posibles inversiones
de clasificación, pero no sustituye su repetición después de integrar M3 ni
convierte el dominio exploratorio del MCF en incertidumbre empírica.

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
nitrógeno líquido y transformación de masa. La promoción al ACV está
bloqueada hasta adecuar sus consumidores en M3-06.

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

M3-06 debe adecuar y verificar la promoción conjunta de parámetros y masas, la
trazabilidad de fuentes y la validación transversal. La regeneración del ACV
debe usar los estimadores definitivos validados para ambas fronteras.

## Dependencias y bloqueos

- Dependencia principal: promoción y regeneración coherente del ACV desde M3.
- La discusión completa y las conclusiones finales requieren la nueva corrida y su revisión.
- La trazabilidad final objetivos–resultados–conclusiones se realizará después de M3 sobre la corrida definitiva.
- La verificación bibliográfica restante se limita a las fuentes activas aún
  marcadas de forma específica en `docs/REFERENCIAS_TFG.md`; no reabre las
  referencias ya cotejadas ni impide el cierre académico provisional pre-M3.
- La repetición definitiva de la verificación EF 3.1 requiere primero regenerar
  y validar el ACV con M3 y después acceder nuevamente a la instalación UCR de SimaPro.

## Próximos hitos

1. Obtener la revisión supervisora de la integración experimental M3-05.
2. Adecuar, regenerar y validar la corrida del ACV desde M3 en M3-06.
3. Completar la trazabilidad final entre objetivos, resultados y conclusiones.
4. Completar, antes de la versión definitiva, los pendientes bibliográficos
   específicos conservados en `docs/REFERENCIAS_TFG.md`.
5. Efectuar después de M3 la revisión editorial e institucional final del
   documento integral definitivo.
6. Repetir después de M3 la sensibilidad determinística de MCF y B₀ mediante la
   interfaz canónica ya implementada y decidir, con rangos documentados, si se
   amplía a otros supuestos dominantes.
7. Repetir la comprobación agregada EF 3.1 en SimaPro después de integrar M3 y
   actualizar la sección académica antes de tratarla como verificación definitiva.

## Paso de provisional a definitivo

Con la integración estadística final completada, la secuencia continúa con ACV → tablas y gráficos → metodología, resultados y conclusiones definitivos → actualización del documento integral → evaluación acotada de sensibilidad y consistencia → revisión académica → PDF.

La etiqueta **PROVISIONAL M1–M2** solo podrá retirarse cuando la corrida final incluya M3, las validaciones cruzadas hayan superado sus controles y la revisión académica confirme el cierre de resultados, discusión, conclusiones y referencias.
