# Analizador jerarquico

El paquete analiza letras crudas con la secuencia:

`frase -> estrofa -> cancion`

No lematiza la letra y no modifica `main.py` ni `moodtracker.db`.

## Prueba aislada

```powershell
.\venv\Scripts\python.exe goemotions_jerarquico_prueba.py
```

La prueba conserva las salidas comparables en
`prueba_transformers_jerarquico_txt/`.

## Procesamiento por lotes

Ventana de las ultimas 24 horas:

```powershell
.\venv\Scripts\python.exe -m analizador_jerarquico.lotes
```

Todo el historial elegible:

```powershell
.\venv\Scripts\python.exe -m analizador_jerarquico.lotes --todas
```

Prueba limitada:

```powershell
.\venv\Scripts\python.exe -m analizador_jerarquico.lotes --limite 3
```

## Salidas

- `canciones_resumen.csv`: resumen del lote o ventana actual.
- `emociones_canciones.csv`: vector emocional desglosado por cancion.
- `estrofas_resumen.csv`: trazabilidad por estrofa.
- `frases_clasificadas.csv`: trazabilidad por frase.
- `frases_impactantes.csv`: hasta tres frases diversas que mejor justifican
  el perfil emocional y narrativo de cada cancion.
- `catalogo_frases_impactantes.csv`: acumulado compacto con solo tres frases
  por cancion. No se genera un catalogo con las letras completas.
- `catalogo_*.csv`: acumulado de canciones ya analizadas en la cache.
- `categorias/*.txt`: canciones con clasificacion emocional suficientemente clara.
- `categorias/mixto_baja_confianza.txt`: canciones sin dominante; conserva el
  vector completo en CSV, pero evita convertir su emocion mas alta en etiqueta.
- `narrativas/*.txt`: funciones narrativas detectadas, como advertencia o alarde.
- `cache/*.json`: resultado completo reutilizable por cancion.

La cache usa `spotify_track_id`, hash de la letra, modelo, parametros y version
del analizador. Repetir una cancion no vuelve a ejecutar el transformer; solo
actualiza sus metadatos y el contador de reproducciones.
