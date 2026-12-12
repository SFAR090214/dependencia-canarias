# medios-dependencia

Fichero maestro de **«Dependencia en medios»** (bloque IX · Difusión) del dashboard de Dependencia en Canarias (ISTAC).

- `medios.csv` es la **fuente única**: lo actualizan directamente Claude (tarea diaria de vigilancia de medios y sesiones de trabajo) y, si hace falta, se edita a mano desde la web de GitHub (lápiz).
- El dashboard lo lee en vivo desde `https://raw.githubusercontent.com/SFAR090214/medios-dependencia/main/medios.csv` (CORS abierto, funciona también al abrir el HTML en local).
- Desde el 24-oct-2026 ya no se usa la hoja de Google ni la sincronización automática (`sync-medios.yml`, retirada).

## Columnas (13, en este orden)
`per, ind, tit, val, unit, med, url, src, ds, sel, selCat, draftCat, terr`

- `per`: mes del dato (`AAAA-Mmm`, p. ej. `2026-M09`).
- `med`: «Medio (d-mmm-aa)», con la **fecha de la noticia** entre paréntesis (el dashboard ordena por ella).
- `ds`: cubo ISTAC (`E64055A_0000NN`). `sel`: selección `DIM=cat;DIM2=cat2`. `terr`: vacío = Canarias (ES70) o código de isla (ES703…ES709).

## Prensa en papel (`prensa/`)
Fotos de páginas y portadas de prensa impresa sin versión web localizable (El Día, La Provincia, etc.). Nombre: `AAAA-MM-DD_Medio_pNN.jpg` o `_portada.jpg`. Las filas de `medios.csv` de esas piezas enlazan a la foto por `https://raw.githubusercontent.com/SFAR090214/medios-dependencia/main/prensa/<fichero>`.

## Cuantías por CCAA del IMSERSO (`imserso_cuantias_CCAA.csv`)
Serie mensual de la **cuantía media de las prestaciones económicas** por comunidad autónoma, tipo de prestación y grado, con la media nacional, extraída de las hojas `8Cuantía…_CCAA` del informe mensual del IMSERSO (`estsisaad_AAAAMMDD.xlsx`, imserso.es › Estadísticas › SAAD › Estadísticas mensual). Desde ene-2023 (falta mar-2023: el IMSERSO no lo publica en xlsx).

- Columnas: `mes` (`AAAA-MM`), `tipo_prestacion`, `ambito` (CCAA o `Total Nacional`), `grado`, `cuantia_media_eur`, `coef_variacion`. Celda vacía = sin beneficiarios de esa prestación («-» en el IMSERSO).
- Ceuta y Melilla figuran juntas hasta abr-2026 y por separado desde may-2026, como en la fuente.
- La lee en vivo el bloque VIII del dashboard. Para añadir un mes: extraer las 7 hojas del nuevo `estsisaad` y añadir sus filas al final.

## imserso_indicadores_CCAA.csv

Indicadores comparables por comunidad y ciudad autónoma calculados a partir del informe mensual del IMSERSO (`estsisaad_AAAAMMDD.xlsx`, enero de 2023 a noviembre de 2026, falta marzo de 2023). Columnas: `mes;indicador;categoria;ambito;valor`. Lo lee el bloque VIII del dashboard (v6.1). Indicadores: `cuid_edad`, `cuid_parent` (personas cuidadoras por edad y parentesco, %), `sol_pob`, `sol_ppd` (solicitudes sobre población y población potencialmente dependiente, %), `resol_sol` y `grado_dist` (resoluciones de grado, %), `pia_pob`, `pia_ppd`, `efectiva`, `prest_tipo` (%), `ratio_prest` (prestaciones por persona con PIA), `intensidad` (horas al mes de ayuda a domicilio por grado), `tiempo` (días, media de 12 meses) y `pendientes` (personas pendientes 6 meses o más sin motivo de exclusión, por 1.000 solicitudes). Se genera con `work/imserso/extrae_hojas.py` e `indicadores_ccaa.py` de la carpeta de la tarea 38.

## Actualización automática de los datos del IMSERSO

- `imserso/xlsx/`: informes mensuales originales del IMSERSO (`estsisaad_AAAAMMDD.xlsx`), desde enero de 2023.
- `scripts/imserso/`: `descarga.py` (busca en imserso.es los informes que falten y los descarga), `extrae_hojas.py` (pasa a formato largo las hojas por CCAA), `indicadores_ccaa.py` y `cuantias_ccaa.py` (generan `imserso_indicadores_CCAA.csv` e `imserso_cuantias_CCAA.csv` en la raíz). Son los mismos scripts que los de `work/imserso/` de la carpeta de la tarea 38. Las rutas se fijan con las variables `IMSERSO_XLSX`, `IMSERSO_LARGO` e `IMSERSO_SALIDA`.
- `.github/workflows/imserso.yml`: GitHub Action diaria (06:30 UTC, y a mano con «Run workflow»). Si hay un informe nuevo, lo guarda, recalcula las dos series, deja una línea en `imserso/BITACORA_IMSERSO.md` y publica el cambio. Si no hay novedades no toca nada.
