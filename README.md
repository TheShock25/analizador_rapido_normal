# Analizador Jerárquico de Emociones en Letras de Canciones

Versión de control y entorno de pruebas aisladas para el análisis emocional y narrativo de letras musicales en español, desarrollado como parte del proyecto de tesis.

Este repositorio permite ejecutar pruebas independientes sobre archivos de texto (`.txt`), comparar el rendimiento entre el modo de análisis exhaustivo (normal) y el modo optimizado (rápido), y verificar la estabilidad del pipeline sin modificar la base de datos principal ni los módulos de producción.

---

## Estructura del Proyecto

```text
analizador_rapido_normal/
├── README.md                                  # Documentación técnica del repositorio
├── requirements.txt                           # Dependencias de Python requeridas
├── .gitignore                                 # Exclusiones de Git (entornos, temporales y salidas)
├── canciones_descartadas_meta.txt             # Registro de pistas excluidas por ruido o paratexto
├── prueba_cancion_24h.txt                     # Letra de prueba 1 (referencia predeterminada)
├── prueba_ya_no_vivo_por_vivir.txt            # Letra de prueba 2 (letra con repeticiones y coros)
├── prueba_comparacion_rapido_normal.py        # Benchmark unitario: modo rápido vs normal
├── prueba_comparacion_cinco_canciones.py      # Benchmark masivo con exportación a Excel
│
└── analizador_jerarquico/                     # Paquete principal del motor de análisis
    ├── __init__.py                            # Inicialización y exportación de funciones públicas
    ├── __main__.py                            # Punto de entrada CLI: python -m analizador_jerarquico
    ├── config.py                              # Parámetros por defecto, pesos y constantes
    ├── core.py                                # Lógica central del procesamiento jerárquico
    ├── pipeline.py                            # Orquestación del flujo y procesamiento de argumentos CLI
    ├── rapido.py                              # Implementación del modo rápido heurístico
    ├── modelo_emocional.py                    # Taxonomía de 28 emociones y carga de modelo
    ├── clasificacion_contextual.py            # Reglas contextuales, marcadores y polaridades
    ├── seleccion_impacto.py                   # Algoritmo de selección de frases representativas
    ├── segmentacion.py                        # Segmentación de estrofas, coros y tarareos
    ├── agregacion.py                          # Agregación vectorial y consenso jerárquico
    ├── contexto.py                            # Ponderación por conflicto, resiliencia y daño
    ├── narrativa.py                           # Detección de funciones narrativas
    ├── lotes.py                               # Procesamiento por lotes con caché SHA-256
    ├── io.py                                  # Entrada/salida y corrección de codificación
    ├── transformer.py                         # Enlace al pipeline zero-shot de Hugging Face
    ├── reportes.py                            # Generación de reportes formateados
    └── README.md                              # Documentación interna del submódulo
```

---

## Principio de Funcionamiento

El motor de análisis procesa la letra cruda de una canción mediante una arquitectura jerárquica de tres niveles:

$$\text{Frase} \longrightarrow \text{Estrofa} \longrightarrow \text{Canción}$$

A diferencia de los enfoques tradicionales basados en conteo de palabras o lematización, el sistema evalúa la semántica contextual y la estructura discursiva a través de los siguientes pasos:

### 1. Limpieza y Normalización
- Eliminación de encabezados paratextuales típicos de plataformas de letras (como etiquetas de Genius: `Contributors`, `Lyrics`, `Embed`).
- Corrección de problemas de codificación (*mojibake*).
- Normalización de saltos de línea preservando la separación estructural de estrofas.

### 2. Segmentación y Calidad Textual
- **Estrofas:** Se identifican mediante saltos de línea dobles. Si el texto no cuenta con separación de estrofas, se aplica una división alternativa cada $N$ frases (por defecto, $N = 4$).
- **Frases:** Se evalúa la densidad semántica de cada línea, asignando un peso menor a coros repetitivos mecánicos, vocalizaciones (`uh-uh`, `na-na`) y fragmentos incompletos para que no sesguen la clasificación global.

### 3. Clasificación Zero-Shot
- Emplea el modelo multilingüe `MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli` mediante la interfaz zero-shot de Hugging Face Transformers.
- Clasifica cada segmento dentro de una taxonomía de 28 categorías emocionales adaptada a la lírica musical en español.

### 4. Agregación y Ajuste Contextual
- El vector emocional de cada estrofa se calcula combinando la estrofa completa, el promedio de sus frases y la influencia de las estrofas adyacentes:
  $$\mathbf{V}_{\text{estrofa}} = 0.40 \cdot \mathbf{V}_{\text{estrofa\_completa}} + 0.40 \cdot \overline{\mathbf{V}}_{\text{frases}} + 0.20 \cdot \mathbf{V}_{\text{contexto\_vecino}}$$
- Se evalúan marcadores de discurso para identificar la función narrativa predominante (*advertencia afectiva*, *confesión vulnerable*, *autoconciencia problemática*, *transformación positiva*, *alarde*, *no compromiso*, entre otras).

### 5. Selección de Frases de Impacto
- El algoritmo selecciona hasta tres frases clave de la letra que mejor justifiquen y respalden el perfil emocional global y el modo narrativo obtenido.

### 6. Modos de Ejecución
- **Modo Normal (`pipeline.py` / `core.py`):** Realiza inferencias exhaustivas en todas las frases y estrofas. Proporciona el máximo nivel de detalle y trazabilidad.
- **Modo Rápido (`rapido.py`):** Selecciona heurísticamente los bloques de mayor relevancia y tensión semántica antes de invocar el modelo, reduciendo significativamente el número de inferencias y acelerando el tiempo de cómputo manteniendo una alta concordancia en las emociones principales.

---

## Archivos de Texto de Referencia

El repositorio incluye archivos de prueba para validar el sistema de forma inmediata:

- **`prueba_cancion_24h.txt`**: Letra de referencia predeterminada (*"Si alguna vez jugué al amor..."*). Letra estructurada con estrofas bien definidas que permite evaluar remordimiento, culpa y advertencia afectiva.
- **`prueba_ya_no_vivo_por_vivir.txt`**: Letra de prueba extendida (*"Poco a poco a poquito, me fui enamorando..."*). Permite evaluar el filtrado de coros repetitivos y la detección de transformación positiva.
- **`canciones_descartadas_meta.txt`**: Archivo de texto delimitado por barras verticales (`|`) con metadatos de pistas descartadas por exceso de ruido o texto paratextual.

---

## Instalación y Configuración

### Requisitos
- Python 3.10 o superior.
- Conexión a Internet durante la primera ejecución para la descarga automática de los pesos del modelo Transformer (~400 MB).

### Configuración del Entorno

1. Crear y activar el entorno virtual:

   En Windows (PowerShell):
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

   En Linux / macOS:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Instalar las dependencias del proyecto:
   ```bash
   pip install -r requirements.txt
   ```

---

## Instrucciones de Ejecución

### 1. Ejecución de Prueba Aislada (Predeterminada)
Ejecuta el análisis jerárquico sobre la letra de referencia por defecto (`prueba_cancion_24h.txt`):

```bash
python -m analizador_jerarquico
```

### 2. Ejecución con un Archivo de Letra Específico
Para analizar cualquier archivo `.txt` externo o la segunda letra de prueba:

```bash
python -m analizador_jerarquico --archivo-txt prueba_ya_no_vivo_por_vivir.txt
```

Para especificar un directorio de salida personalizado:

```bash
python -m analizador_jerarquico --archivo-txt prueba_ya_no_vivo_por_vivir.txt --out-dir resultados_analisis
```

Opciones disponibles en la interfaz de línea de comandos:
- `--archivo-txt`: Ruta al archivo `.txt` con la letra a procesar (por defecto: `prueba_cancion_24h.txt`).
- `--out-dir`: Directorio donde se escribirán los resultados (por defecto: `prueba_transformers_jerarquico_txt`).
- `--frases-por-estrofa`: Número de frases por bloque en caso de letras sin separación de líneas vacías (por defecto: `4`).
- `--top-k-frase`: Número de emociones principales a almacenar por frase (por defecto: `5`).
- `--top-k-estrofa`: Número de emociones principales a almacenar por estrofa (por defecto: `7`).

### 3. Comparación entre Modo Rápido y Modo Normal
Evalúa la diferencia en tiempo de procesamiento, inferencias ejecutadas y concordancia emocional sobre una canción registrada en una base de datos `moodtracker.db`:

```bash
python prueba_comparacion_rapido_normal.py --nombre "La Media Vuelta" --artista "Luis Miguel"
```

### 4. Evaluación de Lote hacia Excel
Ejecuta la comparación entre el modo rápido y normal sobre un conjunto de hasta 50 pistas y exporta las métricas detalladas a hojas de cálculo `.xlsx`:

```bash
python prueba_comparacion_cinco_canciones.py
```

### 5. Procesamiento por Lotes desde Base de Datos
Si se dispone del archivo `moodtracker.db` en el directorio de trabajo:

```bash
# Procesar las canciones reproducidas en las últimas 24 horas
python -m analizador_jerarquico.lotes

# Procesar todo el historial elegible
python -m analizador_jerarquico.lotes --todas

# Procesar un número límite de pistas
python -m analizador_jerarquico.lotes --limite 10
```

---

## Estructura de Salidas Generadas

Al ejecutar una prueba aislada sobre un archivo `.txt`, se generan los siguientes archivos en la carpeta de destino (`prueba_transformers_jerarquico_txt/` por defecto):

- **`reporte_jerarquico.txt`**: Informe textual estructurado con el resumen emocional global, lectura narrativa, desglose de estrofas y clasificación de cada frase con su respectivo peso y tipología.
- **`frases_impactantes.csv`**: Tabla con las tres frases más determinantes del resultado global, incluyendo nivel de impacto y justificación semántica.
- **`cancion_resumen.csv`**: Registro con el vector emocional consolidado a nivel canción, modo de escucha y modo narrativo.
- **`estrofas_resumen.csv`**: Registro detallado por estrofa con dominante emocional, función narrativa y texto analizado.
- **`frases_clasificadas.csv`**: Clasificación individual de cada frase de la canción.
- **`parametros.txt`**: Registro de la configuración y parámetros utilizados en la ejecución.
