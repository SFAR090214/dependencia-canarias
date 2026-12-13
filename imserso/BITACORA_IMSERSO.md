# Bitácora de la actualización automática de datos del IMSERSO

Registro de la GitHub Action «Datos IMSERSO por CCAA» (`.github/workflows/imserso.yml`): una línea por cada informe mensual nuevo incorporado.

- 2026-12-12 — Carga inicial: 46 informes `estsisaad_AAAAMMDD.xlsx` de enero de 2023 a noviembre de 2026 (marzo de 2023 no se publica en Excel), descargados desde imserso.es y copiados de la carpeta de la tarea 38. Series recalculadas con los scripts de `scripts/imserso/`.
- 2026-12-13 — Inicialización sin Excel en el repositorio: 47 informes procesados (31-ene-23 a 30-nov-26) y series recalculadas. Desde ahora solo se procesan los informes nuevos o corregidos.
