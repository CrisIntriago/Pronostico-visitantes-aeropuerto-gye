# Pronóstico de entradas de extranjeros no residentes por el aeropuerto de Guayaquil

Proyecto de Inteligencia Artificial (CCPG1044, ESPOL). Pronostica las entradas mensuales de abril a diciembre del año siguiente con los datos del INEC publicados hasta diciembre, para el total (S0), cuatro nacionalidades (S1 Estados Unidos, S2 España, S3 Colombia, S4 Chile) y el resto (S5 = S0 menos S1 a S4).

## Modelos

| Modelo | Herramienta | Hiperparámetros que se prueban |
|---|---|---|
| Regresión lineal | Keras | L2 o L1 con 0,0001 y 0,01 |
| kNN | scikit-learn | k = 5, 10, 20 |
| Random forest | scikit-learn | 300 árboles, profundidad 4 u 8, mínimo 5 filas por hoja |
| Gradient boosting | scikit-learn | 100 o 300 árboles, profundidad 2 o 3, tasa 0,05 |
| MLP | Keras | capas (16) o (32, 16), L2 0,0001 o 0,01 |

Líneas base: ingenua estacional (mismo mes del año anterior) y promedio del mismo mes.

## Regla de selección

Se fijó antes de correr esta comparación.

1. En cada corte, los hiperparámetros se eligen por el menor MAE en años anteriores al corte.
2. En cada serie se elige el modelo con menor MAE en los 18 meses de prueba de los cortes 2022 y 2023.
3. El corte 2024, que se prueba en 2025, solo evalúa el modelo ya elegido.
4. Las líneas base no compiten. Si el elegido no supera a la ingenua, el pronóstico se publica con un aviso.
5. S5 no tiene modelo. Si S1 a S4 suman más que S0 en algún mes, el pronóstico no se publica.

Una versión anterior del proyecto ya había mostrado resultados de 2025 y de algunos de estos modelos, así que 2025 no es una prueba totalmente independiente.

Las redes buscan el número de épocas con el 15 % más reciente del entrenamiento (parada temprana, paciencia 30, máximo 1000) y luego se entrenan con el 100 % durante esas épocas.

## Resultados

Error (MAE) del modelo elegido dividido para el de la ingenua. Menor que 1 significa que le gana.

| Serie | Elegido | Selección, 18 meses | Prueba 2025, 9 meses |
|---|---|---|---|
| S0 Total | Random forest | 1,33 | 1,82 |
| S1 Estados Unidos | MLP | 1,81 | 0,86 |
| S2 España | Random forest | 1,08 | 2,17 |
| S3 Colombia | Gradient boosting | 0,71 | 2,21 |
| S4 Chile | Regresión lineal | 0,82 | 1,17 |
| S5 Resto | Resta | 2,36 | 3,03 |

Ningún modelo supera a la ingenua en S0, S1 y S2 en la selección. Colombia y Chile sí la superan, pero no lo sostienen en 2025.

## Prueba de más peso a los años recientes

Regla escrita antes de correrla. Es una sola prueba.

- **Motivo:** en S0 el modelo elegido sobrestima 2023 y 2024. La causa probable es que aprende sobre todo de años anteriores a la pandemia.
- **Cambio:** cada fila pesa la mitad por cada 3 años de antigüedad de su mes objetivo. El valor de 3 años se fija de antemano y no se ajusta.
- **Lo demás no cambia:** mismos cinco modelos, opciones de hiperparámetros, cortes y forma de elegir.
- **Criterio:** se compara el promedio, en S0 a S4, del MAE relativo a la ingenua del modelo elegido en los 18 meses de selección. Los pesos se recomiendan solo si ese promedio baja, y para todas las series a la vez.
- **2025 se reporta en las dos versiones, pero no decide.** Ya se conocía al diseñar esta prueba.

```
python evaluar.py --vida-media 3 --salida resultados_peso_reciente
```

### Resultado: no se recomiendan los pesos

MAE relativo a la ingenua del modelo elegido en cada versión.

| Serie | Selección, sin pesos | Selección, con pesos | 2025, sin pesos | 2025, con pesos |
|---|---|---|---|---|
| S0 Total | 1,33 (random forest) | 1,43 (random forest) | 1,82 | 2,09 |
| S1 Estados Unidos | 1,81 (MLP) | 2,07 (gradient boosting) | 0,86 | 1,10 |
| S2 España | 1,08 (random forest) | 1,37 (random forest) | 2,17 | 2,19 |
| S3 Colombia | 0,71 (gradient boosting) | 0,68 (gradient boosting) | 2,21 | 2,55 |
| S4 Chile | 0,82 (regresión lineal) | 0,76 (regresión lineal) | 1,17 | 1,39 |
| **Promedio** | **1,15** | **1,26** | **1,65** | **1,87** |

El promedio de selección sube de 1,15 a 1,26, así que se mantiene la versión sin pesos. En el corte 2022 todo el entrenamiento es anterior a marzo de 2020: los pesos no agregan datos posteriores a la pandemia, solo dan más importancia a los años de crecimiento de 2017 a 2019. Con los pesos, además, S5 sale negativo en junio de 2023 (-479), un caso que el control de publicación debe bloquear.

## Cómo ejecutarlo

Python 3.13, solo CPU.

```
pip install -r requirements.txt
pytest -q
python evaluar.py
python pronosticar.py
python figuras.py
```

`evaluar.py --reusar` recalcula las tablas sin volver a entrenar.

## Archivos

| Archivo | Función |
|---|---|
| `datos.py` | Lee la serie mensual y arma la tabla de variables |
| `modelos.py` | Los cinco modelos, las líneas base y cómo se guardan |
| `evaluar.py` | Compara los modelos en los tres cortes y elige uno por serie |
| `pronosticar.py` | Entrena y guarda los elegidos, valida y publica el pronóstico de 2026 |
| `figuras.py` | Gráficos de resultados |
| `experimento.ipynb` | Recorrido del experimento con tablas y gráficos |
| `test_proyecto.py` | Pruebas: sin fuga de información, S5 negativo, guardar y abrir modelos |
| `preparacion_inec/` | Scripts que construyeron la serie desde los archivos anuales del INEC |
| `resultados/` | Predicciones, métricas, hiperparámetros y pronóstico |
| `modelos_guardados/` | Modelo y ficha de cada serie |

## Datos

INEC, Registro Estadístico de Entradas y Salidas Internacionales 2012–2025, licencia CC BY 4.0. Se usan solo conteos mensuales. Cuentan movimientos de entrada, no personas.
