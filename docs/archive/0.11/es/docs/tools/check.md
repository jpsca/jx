---
title: Línea de comandos
description: Herramientas de línea de comandos para validar e inspeccionar componentes Jx
id: 0.11-es-tools-check
url: /0.11/es/docs/tools/check/
---

Jx incluye una herramienta de línea de comandos para validar tus componentes. Esto ayuda a detectar errores temprano y puede ser especialmente útil en pipelines de CI.

Apunta el verificador a tu instancia de catálogo usando su ruta de importación de Python. El formato es `module.path:attribute` — el módulo se importa y el atributo se usa como la instancia de `Catalog`.

```sh
$ jx check myapp.setup:catalog
```

También puedes usar `path/to/file.py:attribute` — el archivo se importa y el atributo se usa como la instancia de `Catalog`.

```sh
$ jx check docs/docs.py:catalog
```


## Qué verifica

El comando `check` va más allá de la validación que hace el catálogo al cargar componentes:

1. **Validación entre componentes** — verifica que las rutas de importación (por ejemplo `{#import "buton.jx" ...}`) realmente resuelvan a componentes del catálogo. El catálogo solo verifica que las importaciones existan en el momento del renderizado.
2. **Detección de etiquetas no importadas** — encuentra etiquetas en PascalCase como `<Button />` que no están importadas pero existen en el catálogo ("usado pero no importado").
3. **Sugerencias** — "¿quisiste decir 'button.jx'?" / "¿quisiste decir 'Button'?" para errores tipográficos.
4. **Recolecta todos los errores** — check reporta cada problema en cada componente.
5. **Salida JSON estructurada** — para integración con IDE (la extensión de VS Code la usa).


## Formatos de salida

### Texto (por defecto)

```sh
$ jx check myapp.setup:catalog
```

```sh
✓ button.jx - OK
✓ card.jx - OK
✗ page.jx:12 - Component 'Buton' used but not imported (did you mean 'Button'?)
✗ modal.jx - Unknown import 'dialog.jx' (did you mean 'dialogs/dialog.jx'?)

4 components checked, 2 errors
```

### JSON

```sh
$ jx check --format json myapp.setup:catalog
```

```json
{
  "checked": 4,
  "errors": [
    {
      "file": "page.jx",
      "abs_path": "/path/to/components/page.jx",
      "line": 12,
      "message": "Component 'Buton' used but not imported",
      "suggestion": "Button"
    },
    {
      "file": "modal.jx",
      "abs_path": "/path/to/components/modal.jx",
      "line": null,
      "message": "Unknown import 'dialog.jx'",
      "suggestion": "dialogs/dialog.jx"
    }
  ]
}
```

La salida JSON es útil para integrar con editores, linters o herramientas personalizadas.

## Uso programático

También puedes usar el verificador desde código Python:

```python
from jx import Catalog
from jx.tools import check, check_all

catalog = Catalog("components/")

# Obtén errores estructurados
errors, checked = check_all(catalog)
for error in errors:
    print(f"{error.file}:{error.line} - {error.message}")

# O ejecutar la verificación completa con salida formateada (devuelve el código de salida)
exit_code = check(catalog, format="text")
```


## Inspeccionar un catálogo

`jx info` informa cómo está configurado un catálogo: dónde están sus carpetas
de componentes, qué prefijos tienen y qué extensión de archivo usa.

```sh
$ jx info miapp.setup:catalog --format json
```

```json
{
  "file_ext": ".jx",
  "folders": [
    {"path": "/srv/miapp/components", "prefix": "", "assets": null},
    {"path": "/srv/miapp/ui", "prefix": "ui", "assets": "/srv/miapp/ui/static"}
  ],
  "components": ["@ui/modal.jx", "button.jx", "page.jx"]
}
```

Existe para que una herramienta no tenga que leer tu código Python para
averiguar dónde viven los componentes: responde el catálogo que realmente los
cargó, sin importar cómo se registraron las carpetas.


## Inspeccionar un componente

`jx parse` informa la estructura de un componente: los imports de su cabecera y
las etiquetas de componente que usa, con las posiciones que ocupan en el
archivo.

```sh
$ jx parse components/page.jx --format text
```

```sh
import button.jx as Button
4: <Button>
```

No involucra un catálogo, así que funciona con cualquier archivo. Usa `--stdin`
para analizar un búfer del editor que aún no se ha guardado, usando la ruta
solo como nombre:

```sh
$ jx parse components/page.jx --stdin < buffer.txt
```

Las etiquetas vienen del parser, así que un `<Button />` escrito dentro de un
comentario o de un bloque `{% raw %}` no se informa. Y un archivo cuyo cuerpo
no analiza igual informa los imports de su cabecera, junto con el error.
