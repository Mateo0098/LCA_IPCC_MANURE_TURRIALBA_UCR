# Sensibilidad del análisis de ciclo de vida

## Sensibilidad climática

Corrida definitiva con M3 y régimen de lavado publicado. El flujo de referencia
es 26 278,73 kg de estiércol fresco por año. La unidad funcional
corresponde a 1 kg de estiércol fresco depositado. El caso central reprodujo
los impactos oficiales por etapa con una diferencia absoluta máxima de
9,09 × 10⁻¹³ en las respectivas unidades internas.

## Sensibilidad de un factor

El factor de conversión de metano (MCF, por sus siglas en inglés) se varió
conjuntamente para A3 y B1, con referencia de 38 %. Este valor corresponde a
un mes de almacenamiento líquido en clima tropical húmedo, según la tabla
10.17 del Refinamiento 2019 del IPCC. La residencia local aproximada es de
tres días. El valor mensual se usa como aproximación conservadora y se
conserva sin escalamiento temporal. El dominio 0–100 % permite localizar
inversiones matemáticas. La incertidumbre empírica local sigue sin cuantificarse.

El potencial máximo de producción de metano (B₀) se aplicó conjuntamente a
A1, A2, A3 y B1 en 0,204, 0,240 y 0,276 m³ CH₄/kg SV. La tabla 10.16A
del IPCC indica ±15 % para sus valores por defecto. Con el MCF de referencia,
A conserva el menor impacto climático para los tres valores de B₀.

## Exploración conjunta

El umbral se obtiene de la diferencia climática afín B menos A y se comprueba
con una pendiente derivada independientemente del metano líquido caracterizado.
La tabla de umbrales incluye los cálculos a ambos lados del cruce.

| B₀ (m³ CH₄/kg SV) | MCF crítico (%) | Inversión dentro del dominio |
|---:|---:|:---:|
| 0,240 | 2,638 | Sí |
| 0,204 | 2,374 | Sí |
| 0,276 | 2,833 | Sí |

Para los tres B₀ evaluados, B presenta menor impacto por debajo de su umbral y
A por encima. Cerca de los umbrales, la clasificación también depende de B₀.
La validez física de alcanzar un MCF de esa magnitud en Turrialba requiere
evidencia local sobre temperatura, historial de almacenamiento e inóculo.
La evaluación emplea combinaciones determinísticas con las demás entradas fijas.
Van Boxmeer et al. (2026) observaron en cámaras emisiones inferiores al 0,3 %
del potencial metanogénico durante los primeros tres días, con purín recién
preparado y temperaturas de 15 y 20 °C para los tratamientos bovinos. La edad
del material, el inóculo residual, la temperatura y la configuración de la
tanqueta condicionan la transferencia de ese resultado a Turrialba.
[Van Boxmeer et al. (2026)](https://doi.org/10.1002/jeq2.70186).

## Alternativa energética del bombeo

La frecuencia y la duración comunicadas en campo reducen la electricidad de
184,8 a 53,23 kWh/año por escenario.
El ejercicio aísla el componente energético del lavado y conserva el volumen
anual de agua, la masa de referencia y el ciclo de tractor. La reducción
climática de A respecto de B aumenta en
0,0397 puntos porcentuales.
La diferencia absoluta B menos A, la eutrofización y el balance de nitrógeno
total y nitrógeno amoniacal total permanecen invariantes.

## Productos y reproducción

- Las tablas por etapa y escenario conservan precisión interna e incluyen valores
  anuales, por unidad funcional y cambios frente al caso central. La tabla por
  etapa incluye las emisiones de metano.
- La comparación principal contiene el barrido de referencia de MCF y los tres
  casos de B₀ con MCF al 38 %. La comparación ampliada contiene la resolución
  cercana al cruce, la exploración conjunta y la alternativa de bombeo.
- Las tablas de umbrales y bombeo presentan los resultados específicos de cada
  ejercicio. La figura climática en PNG y SVG muestra el dominio del MCF, su
  ampliación cerca de los cruces y el efecto de B₀ con el MCF de referencia.
- Regeneración y control de vigencia mediante `python scripts/generate_acv_sensitivity.py`.
  El registro de huellas cubre entradas productivas, código de cálculo y productos.
  Los valores relativos B respecto de A y A respecto de B usan, respectivamente,
  A y B en el denominador.

## Sensibilidad de nitrógeno y eutrofización

- `sensibilidad_n_comparacion.csv` presenta impactos anuales y por unidad
  funcional, diferencias B − A y la clasificación por categoría.
- `sensibilidad_n_por_etapa.csv` contiene masas, flujos de nitrógeno y emisiones.
  Las diferencias de transferencia del diagnóstico de aplicación quedan explícitas.
- `sensibilidad_n_aportes_centrales.csv` descompone la diferencia por etapa y sustancia.
- `sensibilidad_n_contraste_liquidos.csv` compara las referencias Kjeldahl con
  el nitrógeno propagado. `sensibilidad_n_umbral_aplicacion.csv` y
  `figura_umbral_eutrofizacion.png` muestran las condiciones de inversión al
  variar conjuntamente el nitrógeno total y amoniacal en la aplicación.
  La línea de la figura indica igual impacto. El diagnóstico mantiene las
  etapas previas fijas y carece de cierre del escenario completo.
- Regeneración con `python scripts/generate_acv_sensitivity.py --nitrogeno`.
  La opción `--verificar-nitrogeno` comprueba las huellas del bloque.
