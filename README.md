# dependencia-canarias

Fichero maestro de **«Dependencia en medios»** (bloque IX · Difusión) del dashboard de Dependencia en Canarias (ISTAC).

- `medios.csv` es la **fuente única**: lo actualizan directamente Claude (tarea diaria de vigilancia de medios y sesiones de trabajo) y, si hace falta, se edita a mano desde la web de GitHub (lápiz).
- El dashboard lo lee en vivo desde `https://raw.githubusercontent.com/SFAR090214/dependencia-canarias/main/medios.csv` (CORS abierto, funciona también al abrir el HTML en local).
- Desde el 24-oct-2026 ya no se usa la hoja de Google ni la sincronización automática (`sync-medios.yml`, retirada).

## Columnas (13, en este orden)
`per, ind, tit, val, unit, med, url, src, ds, sel, selCat, draftCat, terr`

- `per`: mes del dato (`AAAA-Mmm`, p. ej. `2026-M09`).
- `med`: «Medio (d-mmm-aa)», con la **fecha de la noticia** entre paréntesis (el dashboard ordena por ella).
- `ds`: cubo ISTAC (`E64055A_0000NN`). `sel`: selección `DIM=cat;DIM2=cat2`. `terr`: vacío = Canarias (ES70) o código de isla (ES703…ES709).

## Prensa en papel (`prensa/`)
Fotos de páginas y portadas de prensa impresa sin versión web localizable (El Día, La Provincia, etc.). Nombre: `AAAA-MM-DD_Medio_pNN.jpg` o `_portada.jpg`. Las filas de `medios.csv` de esas piezas enlazan a la foto por `https://raw.githubusercontent.com/SFAR090214/dependencia-canarias/main/prensa/<fichero>`.

## Cuantías por CCAA del IMSERSO (`imserso_cuantias_CCAA.csv`)
Serie mensual de la **cuantía media de las prestaciones económicas** por comunidad autónoma, tipo de prestación y grado, con la media nacional, extraída de las hojas `8Cuantía…_CCAA` del informe mensual del IMSERSO (`estsisaad_AAAAMMDD.xlsx`, imserso.es › Estadísticas › SAAD › Estadísticas mensual). Desde ene-2023.

- Columnas: `mes` (`AAAA-MM`), `tipo_prestacion`, `ambito` (CCAA o `Total Nacional`), `grado`, `cuantia_media_eur`, `coef_variacion`. Celda vacía = sin beneficiarios de esa prestación («-» en el IMSERSO).
- Ceuta y Melilla figuran juntas hasta abr-2026 y por separado desde may-2026, como en la fuente.
- La lee en vivo el bloque VIII del dashboard. La mantiene al día la GitHub Action (ver abajo).

## imserso_indicadores_CCAA.csv

Indicadores comparables por comunidad y ciudad autónoma calculados a partir del informe mensual del IMSERSO (`estsisaad_AAAAMMDD.xlsx`, desde enero de 2023). Columnas: `mes;indicador;categoria;ambito;valor`. Lo lee el bloque VIII del dashboard. Indicadores: `cuid_edad`, `cuid_parent` (personas cuidadoras por edad y parentesco, %), `sol_pob`, `sol_ppd` (solicitudes sobre población y población potencialmente dependiente, %), `resol_sol` y `grado_dist` (resoluciones de grado, %), `pia_pob`, `pia_ppd`, `efectiva`, `prest_tipo` (%), `ratio_prest` (prestaciones por persona con PIA), `intensidad` (horas al mes de ayuda a domicilio por grado), `tiempo` (días, media de 12 meses) y `pendientes` (personas pendientes 6 meses o más sin motivo de exclusión, por 1.000 solicitudes). Se genera con `scripts/imserso/` (iguales a `work/imserso/` de la carpeta de la tarea 38).

## Actualización automática de los datos del IMSERSO

El repositorio guarda solo los datos trabajados. Los informes originales del IMSERSO (`estsisaad_AAAAMMDD.xlsx`) son públicos: la Action los descarga en una carpeta temporal, los procesa y los descarta. El archivo completo de los Excel está en `inputs/IMSERSO/estsisaad_mensual/` de la carpeta de la tarea 38.

- `scripts/imserso/actualiza.py`: localiza los informes en imserso.es (estadística mensual, histórico y páginas de cada año; acepta los nombres de 7 cifras como `estsisaad_2023331.xlsx`) y decide qué meses procesar comparando con `imserso/ESTADO.json`: informe que no está → nuevo; informe con otra URL → corregido; los tres más recientes se descargan siempre y, si cambia su contenido (sha256), también → corregido. Procesa solo esos meses con `extrae_hojas.py`, `indicadores_ccaa.py` y `cuantias_ccaa.py` y sustituye sus filas en `imserso_indicadores_CCAA.csv` e `imserso_cuantias_CCAA.csv`.
- `imserso/ESTADO.json`: para cada informe procesado, su URL, tamaño, sha256 y fecha de proceso.
- `imserso/BITACORA_IMSERSO.md`: una línea por cada informe nuevo o corregido. La tarea diaria de vigilancia en la nube la lee y avisa por correo.
- `.github/workflows/imserso.yml`: GitHub Action diaria (06:30 UTC), a mano con «Run workflow» y cada vez que cambian sus scripts. Si no hay novedades no toca nada.

## Publicaciones del Observatorio (`observatorio/PUBLICACIONES.json`)

La tarea diaria en la nube no tiene salida a directoressociales.com, así que `.github/workflows/observatorio.yml` (03:23 y 15:23 UTC, a mano y al cambiar su script) ejecuta `scripts/observatorio/actualiza.py`, que revisa el RSS y los PDF subidos y anota lo nuevo: `entradas` (fecha, título, enlace, PDF enlazados) y `pdf` (fecha, título, URL, páginas y `citas_canarias`, las frases que citan Canarias con su página). No se guardan los PDF. Si no hay novedades no toca nada, y si una fuente falla la ejecución sale en rojo.
