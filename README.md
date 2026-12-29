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

## Cómo ejecutarlo

Python 3.13, solo CPU.

```
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python evaluar.py
python pronosticar.py
python figuras.py
```

`evaluar.py --reusar` recalcula las tablas sin volver a entrenar.

## Interfaz

Está hecha con Next.js 14 y React 18. Necesita Node 22 y el entorno `.venv` del paso anterior.

```
cd interfaz
npm install
npm run build
npm start
```

Se abre en http://localhost:3000. Empieza con los datos hasta diciembre de 2025 y el pronóstico de 2026 de este repositorio.

1. **Cargar datos (CU1).** Se sube el ZIP `Datos_abiertos_ESI_AAAA.zip` tal como lo publica el [INEC](https://www.ecuadorencifras.gob.ec/entradas-y-salidas-internacionales/), o el CSV que trae adentro. Se puede reemplazar el último año cargado o agregar el siguiente. `datos/ejemplos/` tiene dos archivos ficticios con errores para probar el rechazo.
2. **Pronosticar (CU2).** Vuelve a entrenar el modelo elegido de cada serie con los datos cargados.
3. **Ver y exportar (CU3).** Muestra S0 a S5 con intervalos del 80 % y 95 % y exporta a PDF o CSV.

Hay un solo actor, el analista de sistema, y la pantalla tiene solo estas tres actividades. Para volver a los datos del repositorio, borra la carpeta `estado/`.

### Cómo se comunican las partes

El navegador solo habla con la API de Next.js. Los modelos son de Keras y scikit-learn, que no corren en Node, así que cada ruta que los necesita ejecuta `servicio.py` y recibe un JSON.

| Ruta | Qué hace | Si no se puede |
|---|---|---|
| `GET /api/estado` | Datos cargados y versión del pronóstico | |
| `POST /api/archivos` | Lee el archivo del INEC y actualiza las series | 422 si el archivo no sirve, 409 si hay otro proceso |
| `POST /api/pronosticos` | Entrena los elegidos, valida y publica | 409 si el pronóstico no es válido o hay otro proceso |
| `GET /api/resultados/{serie}` | Historia, pronóstico y comparación de modelos | 404 si no hay pronóstico |
| `GET /api/reportes/{serie}?formato=pdf` | Reporte en `pdf` o `csv` | 404 si no hay pronóstico |

- La interfaz no repite la comparación de los cinco modelos: usa los que ya eligió `evaluar.py`.
- El archivo del INEC se borra al terminar la lectura. En `estado/` solo quedan conteos mensuales, el pronóstico y los modelos.
- Node y Python deben estar en el mismo equipo. Con la variable `PYTHON` se indica otro intérprete.

## Archivos

| Archivo | Función |
|---|---|
| `datos.py` | Lee la serie mensual y arma la tabla de variables |
| `modelos.py` | Los cinco modelos, las líneas base y cómo se guardan |
| `evaluar.py` | Compara los modelos en los tres cortes y elige uno por serie |
| `pronosticar.py` | Entrena y guarda los elegidos, valida y publica el pronóstico de 2026 |
| `cargar_inec.py` | Lee el archivo anual del INEC, lo filtra y actualiza la serie mensual |
| `servicio.py` | Lo que la API de Next.js le pide a Python |
| `reporte.py` | Reportes en PDF y CSV |
| `interfaz/` | Aplicación Next.js: `app/api` es la API, `componentes` la pantalla |
| `figuras.py` | Gráficos de resultados |
| `experimento.ipynb` | Recorrido del experimento con tablas y gráficos |
| `test_cargar.py`, `test_servicio.py` | Pruebas de la carga y de lo que usa la interfaz |
| `test_proyecto.py` | Pruebas: sin fuga de información, S5 negativo, guardar y abrir modelos |
| `preparacion_inec/` | Scripts que construyeron la serie desde los archivos anuales del INEC |
| `resultados/` | Predicciones, métricas, hiperparámetros y pronóstico |
| `modelos_guardados/` | Modelo y ficha de cada serie |

## Datos

INEC, Registro Estadístico de Entradas y Salidas Internacionales 2012–2025, licencia CC BY 4.0. Se usan solo conteos mensuales. Cuentan movimientos de entrada, no personas.
