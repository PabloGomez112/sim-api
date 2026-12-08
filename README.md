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

Se abre la ventana de SimAPI. Al arrancar se levantan los servidores simulados
de los proyectos que tengan `serverActive: true`:

| Proyecto           | Puerto | Ejemplo                          |
|--------------------|--------|----------------------------------|
| Proyecto E-Commerce | 8080  | `http://127.0.0.1:8080/usuarios` |
| Portal Clientes     | 8090  | `http://127.0.0.1:8090/tickets`  |

Opciones:

```bash
./run.sh                         # lanzador equivalente
python3 app.py --no-welcome      # omite el asistente visual inicial
python3 app.py --reset-state     # respalda y restaura los proyectos de ejemplo
python3 app.py --data-dir ./data # carpeta alternativa para state.json
python3 app.py --host 127.0.0.1  # interfaz de red de los mocks
```

Prueba rápida desde otra terminal:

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
- Selector de proyecto, indicador de servidor y puerto en la cabecera.
- Diálogos propios para crear proyectos y cambiar puertos, con validación.

### Backend funcional

- Un servidor REST simulado **real** por proyecto, en su propio puerto.
- Enrutado con parámetros (`/usuarios/:id`), métodos GET/POST/PUT/DELETE,
  códigos de estado configurables y respuestas fijas o desde memoria.
- CORS, `Authorization: Bearer` y rol simulado por cookie.
- Memoria en vivo con CRUD y restauración de datos de ejemplo.
- Persistencia en `data/state.json` con escritura atómica.
- Importación/exportación de proyectos en `.simap` (JSON).
- Detección de puertos ocupados y reconciliación de servidores al cambiar la
  configuración.
- Todo el estado y los mocks se ejecutan en el mismo proceso Python.

---

## 3. Atajos de teclado

| Atajo | Acción |
|-------|--------|
| `Ctrl+N` | Nuevo proyecto |
| `Ctrl+O` | Importar proyecto `.simap` |
| `Ctrl+S` | Exportar espacio de trabajo |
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
├── app.py                    # lanzador de la ventana de escritorio
├── run.sh                    # lanzador de shell
├── README.md
├── data/
│   └── state.json            # estado persistido
├── docs/
│   └── captura.png           # captura de referencia
└── simapi/
    ├── desktop_app.py        # interfaz Tkinter, temas y simulador
    ├── store.py              # normalización y persistencia del estado
    ├── mock_server.py        # servidores REST reales y enrutador
    ├── defaults.json         # proyectos de ejemplo
    └── __init__.py
```

### Arquitectura

1. `Store` carga y normaliza el documento de estado, y lo guarda de forma
   atómica. Todas las lecturas devuelven copias profundas para que la UI y los
   hilos HTTP no compartan estructuras mutables.
2. `ServerManager` arranca, detiene y reconcilia un `ThreadingHTTPServer` por
   proyecto. Cada petición lee el estado actual del `Store`, por lo que los
   cambios de rutas, seguridad y memoria se aplican al instante.
3. `desktop_app.SimAPIWindow` construye la ventana, edita el estado a través del
   `Store`, llama a `ServerManager.reconcile()` y lanza peticiones HTTP con
   `urllib` desde el simulador.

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
- Parada/arranque del servidor y cambio de puerto con reconciliación real.
- Creación y eliminación de proyectos con sus servidores.
- Persistencia de tema y modo entre reinicios.
- Capturas de los tres temas en claro y oscuro revisadas con PIL/ImageGrab.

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
  y arranca con los datos de ejemplo. También puedes usar `--reset-state`.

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
