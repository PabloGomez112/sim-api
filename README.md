# SimAPI — Entorno de escritorio para simular servidores REST

Aplicación **de escritorio** en Python que recrea el diseño de
`simapi_local_mock_server.html`: una herramienta local para definir endpoints,
entidades, seguridad y memoria, y probarlos contra servidores REST reales que
escuchan en `127.0.0.1`.

La interfaz ya **no se abre en el navegador**. Toda la aplicación vive en una
ventana nativa construida con **Tkinter** y la biblioteca estándar de Python.

![SimAPI en escritorio](docs/captura.png)

---

## 1. Arranque rápido

Requisitos:

- **Python 3.10 o superior**.
- **Tkinter** (suele venir con Python; en Debian/Ubuntu: `sudo apt install python3-tk`).
- Un servidor gráfico X11 o XWayland (entorno de escritorio habitual).

No hace falta `pip install`, Node ni Tailwind. El proyecto no tiene
dependencias externas.

```bash
cd ~/Documents/SIMAPI
./run.sh
```

o directamente:

```bash
python3 app.py
```

También se puede instalar como paquete de Python y ejecutar desde cualquier
carpeta:

```bash
python3 -m pip install .
simapi
```

El comando instalado guarda el estado en la carpeta de datos del usuario
(`~/.local/share/simapi` en Linux). En el repositorio se sigue usando
`data/state.json`; `SIMAPI_DATA_DIR` permite elegir otra carpeta.

Se abre la ventana de SimAPI. En el primer arranque el espacio de trabajo
contiene un único **proyecto vacío** (sin rutas ni entidades). A partir de ese
momento se guarda y restaura el último proyecto activo del usuario.

Solo se carga **un proyecto por sesión**. El desplegable **Abrir recientes** de
la barra de herramientas permite cambiar a otro proyecto guardado; el proyecto
actual pasa a la lista de recientes. Los botones **Correr servidor** y
**Detener servidor** controlan el mock del proyecto cargado, que por defecto
arranca **inactivo**.

Los proyectos de ejemplo ya no se crean automáticamente: viven como archivos
`.simap` en la carpeta `examples/` y se cargan cuando se elige
**Archivo → Cargar proyectos de ejemplo...**. Al cargarlos o importar un
espacio de trabajo no se agregan proyectos duplicados.

Opciones:

```bash
./run.sh                         # lanzador equivalente
python3 app.py --no-welcome      # omite el asistente visual inicial
python3 app.py --reset-state     # respalda el estado y arranca con un proyecto vacío
python3 app.py --data-dir ./data # carpeta alternativa para state.json
python3 app.py --host 127.0.0.1  # interfaz de red de los mocks
python3 app.py --export doc.json # exporta solo el proyecto activo y termina
```

Prueba rápida tras cargar los ejemplos desde el menú y pulsar **Correr servidor**:

```bash
curl http://127.0.0.1:8080/usuarios
curl http://127.0.0.1:8080/usuarios/1 \
     -H "Authorization: Bearer simapi_token_2026"
curl -X POST http://127.0.0.1:8080/usuarios \
     -H "Content-Type: application/json" \
     -d '{"nombre":"Ana Torres","correo":"ana@dominio.com","edad":28}'
curl http://127.0.0.1:8080/usuarios \
     -H "X-SimAPI-Cookie: simapi_role=invitado"   # 403 por rol invitado
```

---

## 2. Qué incluye

### Interfaz de escritorio

- Ventana nativa con barra de menús (**Archivo, Ver, Temas, Configuración,
  Ayuda**), barra de estado y paneles redimensionables.
- Asistente de configuración visual inicial con los tres estilos.
- Pestañas de trabajo: **Rutas**, **Entidades**, **Seguridad** y **Memoria**.
- Panel derecho **Simulador HTTP en vivo**, que se puede ocultar y restaurar.
- Desplegable **Abrir recientes** en la cabecera para abrir otro proyecto
  guardado; solo hay un proyecto cargado por sesión.
- Botones **Correr servidor** y **Detener servidor**, indicador de servidor y
  puerto en la cabecera. El servidor arranca inactivo por defecto.
- Diálogos propios para crear proyectos y cambiar puertos, con validación.
- Opción **Archivo → Nuevo proyecto vacío** (`Ctrl+Shift+N`) para crear un
  proyecto sin rutas ni entidades.
- El primer arranque abre un proyecto vacío; si se edita, al guardar se pide
  su nombre. Después se recuerda el último proyecto activo.
- **Archivo → Cargar proyectos de ejemplo...** lee los `.simap` de la carpeta
  `examples/` sin duplicar proyectos ya existentes.
- La importación de espacios de trabajo omite proyectos duplicados por
  identificador o nombre y reasigna puertos en conflicto.
- Interfaz en **español e inglés**, con selector `ES`/`EN` en la cabecera,
  submenú **Configuración → Idioma / Language** y opción en el asistente inicial.

### Guardado y versiones

- Los cambios se guardan automáticamente en `data/state.json`.
- **Archivo → Guardar proyecto ahora** (`Ctrl+G`) fuerza el guardado y avisa si
  el disco no permite escribir.
- Antes de sobrescribir, se conserva el estado previo en
  `data/state.anterior.json`.
- **Archivo → Guardar copia en historial...** crea una copia con fecha en
  `data/historial/`.
- **Archivo → Restaurar versión anterior...** vuelve al último estado guardado y
  conserva el actual en `data/historial/`.
- Si el guardado falla (permisos, disco lleno), la aplicación muestra el error
  en lugar de fallar en silencio.
- **Exportar proyecto actual** y **Exportar espacio de trabajo** abren el
  diálogo sobre la ventana principal y notifican cualquier error de escritura.
- **Archivo → Exportar documentacion del proyecto (JSON/Markdown)...**
  (`Ctrl+E`) genera un documento legible **solo del proyecto activo**, sin
  incluir el resto del espacio de trabajo:

- **Exportar documentacion del proyecto (JSON/Markdown)...**: genera la
  documentación legible del proyecto activo. Con extensión `.json` (formato
  estable para intercambio entre programas) o `.md`/`.markdown` (Markdown con
  tablas y bloques de respuesta para lectura humana). El documento incluye:
  datos del proyecto y URL base, resumen, seguridad, rutas agrupadas con sus
  métodos habilitados, códigos de estado, origen de la respuesta (fija o
  memoria), cuerpos de respuesta, entidades con sus campos y registros en
  memoria.

Ejemplo de documento JSON (recortado):

```json
{
  "format": "simapi.project.document",
  "format_version": "1.0",
  "generator": { "name": "SimAPI", "version": "2.0.0" },
  "project": {
    "id": "proj-ecommerce",
    "name": "Proyecto E-Commerce",
    "base_url": "http://127.0.0.1:8080",
    "groups": [
      {
        "name": "Autenticacion",
        "endpoints": [
          {
            "path": "/login",
            "url": "http://127.0.0.1:8080/login",
            "methods": [
              { "method": "POST", "status": 200, "response_source": "fixed",
                "response": { "autenticado": true } }
            ]
          }
        ]
      }
    ],
    "entities": [ { "name": "Usuario", "fields": [ { "name": "id", "type": "Int" } ] } ],
    "memory": [ { "entity": "Usuario", "count": 2, "records": [] } ]
  }
}
```

También se puede exportar desde la terminal sin abrir la ventana, siempre
tomando únicamente el proyecto activo:

```bash
python3 app.py --export proyecto.json   # documento JSON
python3 app.py --export proyecto.md     # documento Markdown
```

### Backend funcional

- Un servidor REST simulado **real** para el proyecto cargado, en su puerto
  (inactivo hasta pulsar **Correr servidor**).
- Enrutado con parámetros (`/usuarios/:id`), métodos GET/POST/PUT/DELETE,
  códigos de estado configurables y respuestas fijas o desde memoria.
- CORS, `Authorization: Bearer` y rol simulado por cookie.
- Memoria en vivo con CRUD y restauración de datos de ejemplo.
- Persistencia en `data/state.json` con escritura atómica.
- Copia automática del estado anterior y carpeta `data/historial/`.
- Importación/exportación de proyectos en `.simap` (JSON).
- Detección de puertos ocupados y reconciliación de servidores al cambiar la
  configuración.
- Todo el estado y los mocks se ejecutan en el mismo proceso Python.

---

## 3. Atajos de teclado

| Atajo | Acción |
|-------|--------|
| `Ctrl+N` | Nuevo proyecto |
| `Ctrl+Shift+N` | Nuevo proyecto vacío |
| `Ctrl+O` | Importar proyecto `.simap` |
| `Ctrl+G` | Guardar proyecto ahora |
| `Ctrl+S` | Exportar espacio de trabajo |
| `Ctrl+E` | Exportar documentación legible del proyecto activo |
| `Ctrl+1` | Rutas y endpoints |
| `Ctrl+2` | Entidades y esquemas |
| `Ctrl+3` | Seguridad y cookies |
| `Ctrl+4` | Memoria en vivo |
| `Ctrl+B` | Mostrar u ocultar simulador |
| `F5` | Enviar petición HTTP |
| `Ctrl+Q` | Salir |

---

## 4. Estructura del proyecto

```text
SIMAPI/
├── app.py                    # lanzador de desarrollo (equivale a `simapi`)
├── run.sh                    # lanzador de shell
├── pyproject.toml            # empaquetado e instalación con pip
├── README.md
├── examples/
│   ├── proyecto-ecommerce.simap # proyecto de ejemplo
│   └── portal-clientes.simap    # proyecto de ejemplo
├── data/
│   ├── state.json            # estado persistido (modo repositorio)
│   ├── state.anterior.json   # copia del estado previo
│   └── historial/            # copias con fecha (se crea al usarlas)
├── docs/
│   └── captura.png           # captura de referencia
├── src/
│   ├── run.py                # lanzador alternativo desde src/
│   ├── sim_api/              # BACKEND: servidores, rutas y seguridad
│   │   ├── server.py         # MockServer + ServerManager por proyecto
│   │   ├── http_handler.py   # enrutado, CORS, memoria y auth
│   │   ├── schema.py         # métodos, estados y datos de ejemplo
│   │   └── Subsystems/WebServer/
│   │       ├── web_server.py     # servidor manual (WebServer)
│   │       ├── EndpointRegistry.py
│   │       ├── endpoint_entity.py
│   │       └── response_entity.py
│   └── simapi/               # FRONTEND de escritorio
│       ├── cli.py            # comando `simapi`
│       ├── desktop_app.py    # interfaz Tkinter, temas y simulador
│       ├── export.py         # documento legible (JSON/Markdown) del proyecto
│       ├── store.py          # normalización y persistencia del estado
│       ├── defaults.json     # estado base vacío (package data)
│       └── mock_server.py    # alias compatible de sim_api.server
└── tests/
    ├── test_backend.py       # pruebas del backend con unittest
    ├── test_export.py        # pruebas de la exportación legible
    └── test_store.py         # proyecto vacío, ejemplos e importación
```

### Arquitectura

1. `simapi.Store` carga y normaliza el documento de estado, y lo guarda de
   forma atómica. Todas las lecturas devuelven copias profundas para que la UI
   y los hilos HTTP no compartan estructuras mutables.
2. `sim_api.ServerManager` arranca, detiene y reconcilia un
   `ThreadingHTTPServer` por proyecto. Cada petición lee el estado actual del
   `Store`, por lo que los cambios de rutas, seguridad y memoria se aplican al
   instante.
3. `simapi.desktop_app.SimAPIWindow` construye la ventana, edita el estado a
   través del `Store`, llama a `ServerManager.reconcile()` y lanza peticiones
   HTTP con `urllib` desde el simulador.
4. `sim_api.WebServer` y `EndpointRegistry` permiten levantar un servidor mock
   desde cualquier script Python sin usar la interfaz gráfica.

---

## 5. Temas visuales

Tres estilos, cada uno con modo claro y oscuro:

| Tema | Referencia | Acento |
|------|------------|--------|
| **Suizo** | Retícula editorial, líneas finas, tipografía limpia | Azul pizarra |
| **Industrial** | Superficies metálicas mate, bisel técnico | Naranja |
| **Clásico 95** | Ventanas grises, relieves biselados, barra azul marino | Azul marino |

Todos los temas evitan los tonos rojos. El tema y el modo se guardan en
`state.json` y se pueden cambiar desde el menú **Temas** o desde el asistente
inicial.

---

## 6. Verificación realizada

- Arranque de la ventana con Tkinter sin errores de consola.
- Simulador contra el mock real:
  - `GET /usuarios` → `200 OK`.
  - `POST /usuarios` configurado → `201 Created` con cuerpo fijo.
  - Sin token → `401`; token correcto → `200`.
  - Cookie de invitado → `403`.
- Alta de ruta, alta de grupo, edición de entidad y guardado de esquema.
- Memoria: añadir, editar y eliminar registros con efecto inmediato en el mock.
- Cambio de política de seguridad y de token global.
- Botones de correr/detener servidor, cambio de puerto y reconciliación real;
  el servidor parte inactivo por defecto.
- Un proyecto cargado por sesión, con proyectos recientes persistidos y
  apertura desde el desplegable **Abrir recientes**.
- Persistencia de tema, modo e idioma entre reinicios.
- Guardado manual, copia en historial y restauración de la versión anterior.
- Exportación e importación `.simap` verificadas con datos reales.
- Exportación legible del proyecto activo en JSON y Markdown (interfaz y CLI)
  verificada, comprobando que no incluye otros proyectos del espacio.
- Cambio de idioma español/inglés en todas las pestañas y en el simulador.
- Detección de error de escritura en disco mostrada al usuario.
- Capturas de los tres temas en claro y oscuro revisadas con PIL/ImageGrab.
- Backend probado con `unittest`: CRUD, parámetros de ruta, Bearer Token,
  cookie de rol, 404/405, CORS y servidor manual por registro.
- Construcción del wheel (`sim_api-2.0.0-py3-none-any.whl`) e instalación en un
  entorno virtual, incluyendo `defaults.json` y el comando `simapi`.

---

## 7. Límites conocidos

- La interfaz es de escritorio local; no hay autenticación de la propia
  aplicación ni cifrado TLS.
- Los mocks escuchan en `127.0.0.1` por defecto. Cambiar `--host` a `0.0.0.0`
  expone los puertos a la red sin protección.
- El rol por cookie se simula con la cabecera `X-SimAPI-Cookie`, porque un
  cliente HTTP no siempre puede fijar cookies de otro origen; también se acepta
  la cabecera `Cookie` real.
- El estado es un único JSON local: no hay base de datos, bloqueo multiusuario
  ni sincronización entre equipos.
- La memoria de los mocks vive en `state.json`; al detener un servidor no se
  pierde, pero se puede reiniciar desde la interfaz.
- Tkinter requiere un entorno gráfico. En servidores sin pantalla se puede usar
  `xvfb-run` únicamente para pruebas automatizadas.

---

## 8. Solución de problemas

- **`ModuleNotFoundError: No module named 'tkinter'`**: instala `python3-tk`.
- **No se abre ninguna ventana**: comprueba `echo $DISPLAY` y que exista un
  servidor X11/XWayland activo.
- **Puerto ocupado**: usa **Configuración → Cambiar puerto del proyecto** o
  detén el proceso que lo esté usando.
- **Estado corrupto**: la aplicación conserva una copia `state.corrupt-*.json`
  y arranca con un proyecto vacío. También puedes usar `--reset-state` o cargar
  los ejemplos desde **Archivo → Cargar proyectos de ejemplo...**.

---

## 9. Relación con la guía de diseño

- Se mantiene la estructura de aplicación de escritorio del diseño original:
  barra de menús, pestañas, paneles, editor central, simulador lateral y barra
  de estado.
- Se respetan los tres estilos y sus variantes clara/oscura, sin tonos rojos.
- La tipografía, los espaciados, los bordes de 1 px y los biseles del tema
  Clásico 95 se aplican de forma consistente en toda la ventana.
- El resultado evita el aspecto de «UI genérica de IA»: no hay degradados
  llamativos, tarjetas redondeadas ni acentos neón.

---

## 10. Backend como biblioteca y empaquetado

El motor HTTP vive en el paquete `sim_api` y no depende de Tkinter. Se puede
usar para levantar servidores locales en scripts, pruebas o herramientas
propias:

```python
from sim_api import EndpointRegistry, EndpointType, ResponseJson, WebServer

registry = EndpointRegistry()
registry.clear()
registry.add_endpoint(
    "hello",
    EndpointType.GET,
    ResponseJson('{"message": "Hello World!"}'),
)

server = WebServer(7777, registry=registry)
server.start_background()  # o start_server() para bloquear
print(server.url + "/hello")
# ...
server.stop_server()
```

Para el modelo completo de proyectos (rutas con parámetros, memoria, CORS,
Bearer Token y roles) se usa `ServerManager` con cualquier objeto que cumpla
`snapshot()`, `get_project(id)` y `mutate_project(id, callback)`; la clase
`simapi.Store` ya lo cumple y es la que emplea la ventana de escritorio.

Empaquetado:

```bash
python3 -m pip install build
python3 -m build          # genera dist/*.whl y dist/*.tar.gz
python3 -m pip install dist/sim_api-2.0.0-py3-none-any.whl
simapi                    # interfaz de escritorio instalada
```

Pruebas del backend (sin entorno gráfico):

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
