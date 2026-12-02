# Optimización de Cortes · SprintWindow

Sistema web de optimización de corte (*nesting* 2D) y planeación de producción para láminas de PVC. Resuelve el problema de corte bidimensional con inventario heterogéneo usando un **algoritmo genético**, y genera planos de corte en **PNG** para los operarios.

- Especificación: [`doc/proyecto.md`](doc/proyecto.md)
- Cómo se interpretaron los puntos abiertos de la ERS: [`doc/DECISIONES.md`](doc/DECISIONES.md)

Documentación completa (manual, matriz de trazabilidad, caso maestro, pruebas de demostración y plan del equipo): [`../doc/`](../doc/), empezando por [`../doc/MANUAL_USUARIO.md`](../doc/MANUAL_USUARIO.md).

## Requisitos

- Python 3.10 o superior
- Node.js 18 o superior (solo para recompilar la interfaz después de modificar React)

## Instalación y ejecución

Desde esta carpeta (`optimizacion_cortes/`):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt  # incluye pytest; no existe requirements-dev.txt
python app.py                    # http://localhost:5000, base real data/cortes.db
```

`frontend/dist` ya trae la interfaz compilada. Si falta o si se modificó `frontend/src`:

```bash
cd frontend
npm install
npm run build
```

Base de demostración separada (no toca `data/cortes.db`):

```bash
python demo/preparar_demo.py
python backend/app.py --db backend/data/demo.db
```

`backend/seed.py` BORRA la base indicada y exige `python seed.py RUTA.db --confirmar-borrado`.

Variables de entorno opcionales:

| Variable | Uso | Valor por defecto |
|---|---|---|
| `PORT` | Puerto del servidor | `5000` |
| `SPRINTWINDOW_DB` | Ruta de la base de datos SQLite | `backend/data/cortes.db` |
| `SPRINTWINDOW_ADMIN_PIN` | PIN para Parámetros y Despiece | `1234` |

## Pruebas

```bash
cd backend
python -m pytest                 # todas (105), incluidas las de rendimiento (~1 min)
python -m pytest -m "not slow"   # sin las de rendimiento
```

## Estructura

```
backend/
  app.py              API REST (Flask) y servidor del frontend
  seed.py             datos de ejemplo industriales (borra la base; pide confirmación)
  scripts/            rendimiento, comparación de políticas y referencia exacta
  cortes/
    packing.py        geometría, kerf/refilado y decodificadores (guillotina / BLF)
    ga.py             algoritmo genético (OX/PMX, swap/inversión/rotación, torneo + elitismo)
    optimizer.py      particionado por material, métricas, adherencia global y secuencia de corte
    baseline.py       acomodo de referencia por franjas para comparar la merma
    retazos.py        clasificación de retazos COMÚN al AG y al baseline (RN-06)
    muestra.py        datos y carga de la muestra del cuaderno (sólo base demo_cuaderno*.db)
    validate.py       validación geométrica (solapes, kerf, veta, retazos, guillotina)
    validacion.py     validación estricta de números (sin NaN, infinitos ni fracciones truncadas)
    render.py         planos PNG, plantilla 1:1 y ZIP
    despiece.py       reglas de despiece con fórmulas seguras
    importer.py       carga masiva .csv/.xlsx con validación
    db.py             esquema SQLite y parámetros por defecto
  tests/              pruebas automáticas (pytest)
frontend/
  src/                interfaz en React (Planeación, Inventario, Historial, Despiece, Parámetros)
  public/             index.html y estilos
demo/                 caso maestro, escenarios y verificador independiente
                      (la muestra del cuaderno se carga desde la interfaz: python app.py --demo)
doc/
  proyecto.md / .pdf  ERS v1.0
  DECISIONES.md       decisiones de diseño (pendientes de validar con el cliente)
```

## Trazabilidad de requerimientos

El estado de cada requisito está resumido en el reporte técnico ([`../doc/reporte_latex/reporte_tecnico.pdf`](../doc/reporte_latex/reporte_tecnico.pdf), sección 8).

> Las fórmulas de despiece precargadas son de referencia. Ingeniería de SprintWindow debe capturar las reales en la pestaña Despiece.
