"""Traducciones de la interfaz de SimAPI (español / inglés).

La interfaz se escribe en español en el código y se traduce al inglés mediante
este diccionario. ``T`` acepta placeholders con ``str.format`` para los textos
dinámicos. El idioma se persiste en ``state.json``.
"""

from __future__ import annotations

from typing import Any

LANGUAGE = "es"

EN: dict[str, str] = {
    # -- ventana y estado -------------------------------------------------
    "SimAPI — Servidor Local Simulado (Escritorio)": "SimAPI — Local Mock Server (Desktop)",
    "Listo.": "Ready.",
    "En espera": "Waiting",
    "Tiempo: — ms | Origen: local": "Time: — ms | Origin: local",
    "Tiempo: {ms} ms | Origen: mock-python": "Time: {ms} ms | Origin: mock-python",
    "Sin conexion": "No connection",
    "// Error de conexion\n{error}": "// Connection error\n{error}",
    "(respuesta vacia)": "(empty response)",
    "error de conexion": "connection error",
    "{method} {url} → enviando...": "{method} {url} → sending...",
    "La respuesta no contiene JSON valido.": "The response does not contain valid JSON.",
    "Respuesta formateada.": "Response formatted.",
    "Respuesta copiada al portapapeles.": "Response copied to the clipboard.",
    "Escribe una URL antes de enviar la peticion.": "Enter a URL before sending the request.",
    "Simulador visible.": "Simulator shown.",
    "Simulador oculto.": "Simulator hidden.",

    # -- menus ------------------------------------------------------------
    "Archivo": "File",
    "Ver": "View",
    "Temas": "Themes",
    "Configuracion": "Settings",
    "Ayuda": "Help",
    "Nuevo proyecto...": "New project...",
    "Nuevo proyecto vacío": "New empty project",
    "Proyecto vacío": "Empty project",
    "Importar proyecto (.simap)...": "Import project (.simap)...",
    "Cargar proyectos de ejemplo...": "Load sample projects...",
    "Exportar proyecto actual...": "Export current project...",
    "Exportar espacio de trabajo...": "Export workspace...",
    "Eliminar proyecto actual...": "Delete current project...",
    "Salir": "Exit",
    "Rutas y endpoints": "Routes & endpoints",
    "Entidades y esquemas": "Entities & schemas",
    "Seguridad y cookies": "Security & cookies",
    "Memoria en vivo": "Live memory",
    "Mostrar u ocultar simulador": "Show/hide simulator",
    "Reiniciar memoria del proyecto": "Reset project memory",
    "Modo claro": "Light mode",
    "Modo oscuro": "Dark mode",
    "Configuracion visual inicial...": "Initial visual setup...",
    "Iniciar o detener servidor": "Start/stop server",
    "Cambiar puerto del proyecto...": "Change project port...",
    "Restaurar estado de fabrica...": "Restore factory state...",
    "Abrir carpeta de datos": "Open data folder",
    "Atajos de teclado": "Keyboard shortcuts",
    "Acerca de SimAPI": "About SimAPI",
    "Idioma / Language": "Language / Idioma",
    "Español": "Español",
    "English": "English",
    "Nuevo proyecto": "New project",
    "Guardar proyecto": "Save project",
    "El proyecto vacío necesita un nombre para guardarse:":
        "The empty project needs a name to be saved:",
    "Eliminar proyecto": "Delete project",
    "Guardar proyecto ahora": "Save project now",
    "Guardar copia en historial...": "Save copy to history...",
    "Restaurar version anterior...": "Restore previous version...",
    "No se pudo guardar el proyecto": "Could not save the project",
    "El cambio se aplico en memoria, pero no se pudo escribir en disco:\n{error}":
        "The change was applied in memory, but it could not be written to disk:\n{error}",
    "Error al guardar: {error}": "Error while saving: {error}",
    "Proyecto guardado en {path}": "Project saved to {path}",
    "Proyecto guardado": "Project saved",
    "El proyecto se guardo correctamente en:\n{path}\n\nTambien se conservo la version anterior.":
        "The project was saved successfully to:\n{path}\n\nThe previous version was also preserved.",
    "No se pudo guardar la copia": "Could not save the copy",
    "No se pudo crear la copia en el historial:\n{error}":
        "Could not create the copy in history:\n{error}",
    "Copia guardada en {path}": "Copy saved to {path}",
    "Copia guardada": "Copy saved",
    "Se creo una copia del proyecto en:\n{path}":
        "A copy of the project was created at:\n{path}",
    "Sin version anterior": "No previous version",
    "Todavia no hay una version anterior guardada.":
        "There is no previous version saved yet.",
    "Restaurar version anterior": "Restore previous version",
    "Se reemplazara el estado actual por la ultima version guardada.\nEl estado actual se conservara en la carpeta de historial.\n\n¿Continuar?":
        "The current state will be replaced by the last saved version.\nThe current state will be kept in the history folder.\n\nContinue?",
    "No se pudo restaurar": "Could not restore",
    "No se pudo leer la version anterior.": "Could not read the previous version.",
    "Version anterior restaurada.": "Previous version restored.",
    "No se pudo escribir en disco:\n{error}": "Could not write to disk:\n{error}",
    "Proyecto": "Project",
    "Eliminar ruta": "Delete route",
    "Eliminar entidad": "Delete entity",
    "Idioma de la interfaz: {name}.": "Interface language: {name}.",
    "IDIOMA": "LANGUAGE",
    "Puedes cambiar de estilo, idioma o alternar claro/oscuro en el menu Temas.":
        "You can change the style, language or switch light/dark from the Themes menu.",
    "{method} {url} → {outcome}": "{method} {url} → {outcome}",
    "Puerto del servidor simulado": "Mock server port",

    # -- cabecera ---------------------------------------------------------
    "Modo Oscuro": "Dark Mode",
    "Modo Claro": "Light Mode",
    "Ocultar simulador": "Hide simulator",
    "Mostrar simulador": "Show simulator",
    "Ocultar": "Hide",
    "Abrir recientes": "Open recent",
    "No hay proyectos recientes": "No recent projects",
    "Correr servidor": "Run server",
    "Detener servidor": "Stop server",
    "Project E-Commerce": "E-Commerce Project",
    "Portal Clientes": "Customer Portal",
    "● Error de puerto": "● Port error",
    "● Servidor detenido": "● Server stopped",
    "● Servidor:{port}": "● Server:{port}",

    # -- temas ------------------------------------------------------------
    "Suizo": "Swiss",
    "Industrial": "Industrial",
    "Clasico 95": "Classic 95",
    "SUIZO": "SWISS",
    "INDUSTRIAL": "INDUSTRIAL",
    "CLASICO 95": "CLASSIC 95",
    "Reticula editorial limpia, lineas de 1px y acento azul pizarra.":
        "Clean editorial grid, 1px rules and a slate-blue accent.",
    "Superficies metalicas mate con bisel tecnico y acento naranja.":
        "Matte metallic surfaces, technical bevels and an orange accent.",
    "Ventanas grises con relieves biselados, barras azul marino y tipografia compacta.":
        "Grey windows, beveled edges, navy title bars and compact typography.",
    "Tema {name} aplicado.": "Theme {name} applied.",
    "Modo oscuro activado.": "Dark mode enabled.",
    "Modo claro activado.": "Light mode enabled.",

    # -- barra lateral ----------------------------------------------------
    "ESPACIO DE TRABAJO": "WORKSPACE",
    "Rutas": "Routes",
    "Entidades": "Entities",
    "Seguridad": "Security",
    "Memoria": "Memory",
    "Rutas agrupadas del proyecto activo": "Routes grouped by the active project",
    "Entidades y esquemas de datos": "Entities and data schemas",
    "Tokens, cookies y roles": "Tokens, cookies and roles",
    "Registros en memoria del mock": "Records in mock memory",
    "FILTRAR RUTAS": "FILTER ROUTES",
    "+ Ruta": "+ Route",
    "+ Grupo": "+ Group",
    "+ Entidad": "+ Entity",
    "Eliminar": "Delete",
    "Selecciona una entidad para editar sus campos": "Select an entity to edit its fields",
    "La cookie se simula con X-SimAPI-Cookie para permitir pruebas desde el simulador.":
        "The cookie is simulated with X-SimAPI-Cookie so it can be tested from the simulator.",
    "Cambiar puerto...": "Change port...",
    "Token Bearer": "Bearer token",
    "Cookie de rol": "Role cookie",
    "Invitado": "Guest",
    "Token global": "Global token",
    "Servidor": "Server",
    "Obligatorio": "Required",
    "Opcional": "Optional",
    "Campos enmascarados": "Masked fields",
    "403 Forbidden": "403 Forbidden",
    "localhost:{port}": "localhost:{port}",
    "{n} registros en total": "{n} records in total",
    "{name}   ·   {n} campos": "{name}   ·   {n} fields",
    "{name}  ·  {n} campos": "{name}  ·  {n} fields",
    "{name}   ·   {n} registros": "{name}   ·   {n} records",

    # -- editor de endpoints ---------------------------------------------
    "{group}   //   RECURSO PRINCIPAL": "{group}   //   MAIN RESOURCE",
    "Guardar cambios": "Save changes",
    "1. Definicion de ruta y metodos": "1. Route definition and methods",
    "Ruta, agrupador logico, entidad vinculada y ruta padre.":
        "Path, logical group, linked entity and parent route.",
    "Sin entidad": "No entity",
    "Sin ruta padre": "No parent route",
    "Ruta URL": "URL path",
    "Agrupador logico": "Logical group",
    "Entidad vinculada": "Linked entity",
    "Ruta padre": "Parent route",
    "Descripcion": "Description",
    "2. Verbos y respuesta": "2. Methods and response",
    "Configura cada metodo por separado. Los cambios se aplican al guardar.":
        "Configure each method separately. Changes are applied when you save.",
    "3. Entidad y memoria": "3. Entity and memory",
    "Vista previa de los datos que devolvera la fuente «memoria».":
        "Preview of the data returned by the «memory» source.",
    "4. Seguridad de la ruta": "4. Route security",
    "Se combina con la configuracion global del proyecto.":
        "Combined with the project's global configuration.",
    "Exigir Bearer Token en esta ruta": "Require a Bearer token for this route",
    "Comprobar cookie de rol (cliente / editor / invitado)":
        "Check role cookie (client / editor / guest)",
    "El token global del proyecto se configura en la pestana Seguridad.":
        "The project's global token is configured on the Security tab.",
    "Esta ruta no tiene una entidad vinculada: la fuente de memoria no esta disponible.":
        "This route has no linked entity: the memory source is unavailable.",
    "Habilitar {verb}": "Enable {verb}",
    "ESTADO": "STATUS",
    "FUENTE": "SOURCE",
    "Memoria": "Memory",
    "Fijo (hardcoded)": "Fixed (hardcoded)",
    "Cuerpo de respuesta fijo. Si la fuente es «Memoria», el servidor devuelve los registros de la entidad.":
        "Fixed response body. If the source is «Memory», the server returns the entity records.",
    "Este proyecto no tiene rutas": "This project has no routes",
    "Crea una ruta con el boton + Ruta.": "Create a route with the + Route button.",
    "Ruta {path} guardada.": "Route {path} saved.",
    "Ruta {path} creada.": "Route {path} created.",
    "Ruta eliminada.": "Route deleted.",
    "¿Eliminar la ruta {path}?": "Delete the route {path}?",
    "Nuevo agrupador": "New group",
    "Nombre del agrupador logico:": "Logical group name:",
    "Agrupador «{name}» creado.": "Group «{name}» created.",
    "{n} campos": "{n} fields",

    # -- entidades --------------------------------------------------------
    "ENTIDADES Y ESQUEMAS   //   MODELO DE DATOS": "ENTITIES & SCHEMAS   //   DATA MODEL",
    "Guardar entidad": "Save entity",
    "1. Identidad de la entidad": "1. Entity identity",
    "El nombre se usa para agrupar los registros en memoria.":
        "The name is used to group records in memory.",
    "Nombre": "Name",
    "2. Campos del esquema": "2. Schema fields",
    "El orden define como se generan los registros de ejemplo.":
        "The order defines how sample records are generated.",
    "NOMBRE DEL CAMPO": "FIELD NAME",
    "TIPO": "TYPE",
    "Quitar": "Remove",
    "+ Añadir campo": "+ Add field",
    "3. Datos de ejemplo": "3. Sample data",
    "Vista previa generada a partir del esquema y de la memoria actual.":
        "Preview generated from the schema and current memory.",
    "Sin entidades": "No entities",
    "Crea una entidad con el boton + Entidad.": "Create an entity with the + Entity button.",
    "La entidad necesita al menos un campo.": "The entity needs at least one field.",
    "Entidad sin nombre": "Entity without a name",
    "Escribe un nombre para la entidad.": "Enter a name for the entity.",
    "Esquema vacio": "Empty schema",
    "Entidad {name} guardada.": "Entity {name} saved.",
    "Nueva entidad": "New entity",
    "Nombre de la entidad:": "Entity name:",
    "Entidad": "Entity",
    "Entidad eliminada.": "Entity deleted.",
    "Entidad {name} creada.": "Entity {name} created.",
    "¿Eliminar «{name}» y sus registros en memoria?\nLas rutas vinculadas quedaran sin entidad.":
        "Delete «{name}» and its memory records?\nLinked routes will be left without an entity.",

    # -- seguridad --------------------------------------------------------
    "SEGURIDAD Y COOKIES   //   POLITICA DEL PROYECTO": "SECURITY & COOKIES   //   PROJECT POLICY",
    "Seguridad del mock": "Mock security",
    "Guardar seguridad": "Save security",
    "1. Bearer Token": "1. Bearer token",
    "Token que el servidor acepta en la cabecera Authorization.":
        "Token accepted by the server in the Authorization header.",
    "Token": "Token",
    "Exigir este token en todas las rutas del proyecto":
        "Require this token on every route in the project",
    "2. Cookie de rol": "2. Role cookie",
    "Rol simulado para las rutas que activan la comprobacion de cookie.":
        "Simulated role for routes that enable cookie checking.",
    "Nombre de cookie": "Cookie name",
    "ROL DE INVITADO": "GUEST ROLE",
    "forbidden = 403 Forbidden   ·   masked = oculta los campos de correo":
        "forbidden = 403 Forbidden   ·   masked = hides email fields",
    "3. Como probarlo": "3. How to test it",
    "Comandos de ejemplo contra el servidor activo.": "Sample commands against the active server.",
    "4. Servidor del proyecto": "4. Project server",
    "El puerto se puede cambiar sin reiniciar la aplicacion.":
        "The port can be changed without restarting the application.",
    "Escucha en http://{host}:{port}": "Listening on http://{host}:{port}",
    "Iniciar / detener": "Start / stop",
    "Politica de seguridad guardada.": "Security policy saved.",
    "Token vacio": "Empty token",
    "El token Bearer no puede estar vacio.": "The Bearer token cannot be empty.",
    "403 Forbidden": "403 Forbidden",

    # -- memoria ----------------------------------------------------------
    "MEMORIA EN VIVO   //   DATOS DEL MOCK": "LIVE MEMORY   //   MOCK DATA",
    "Registros almacenados": "Stored records",
    "Los cambios se aplican al instante en el servidor simulado.":
        "Changes are applied instantly on the mock server.",
    "Esquema de la entidad": "Entity schema",
    "Referencia rapida de los campos disponibles.": "Quick reference of available fields.",
    "Reiniciar": "Reset",
    "Vaciar": "Clear",
    "+ Registro": "+ Record",
    "Guardar registro": "Save record",
    "Eliminar registro": "Delete record",
    "Sin entidades en memoria": "No entities in memory",
    "Crea una entidad para almacenar registros.": "Create an entity to store records.",
    "{n} registros": "{n} records",
    "Registro actualizado.": "Record updated.",
    "Registro añadido a la memoria.": "Record added to memory.",
    "Registro eliminado.": "Record deleted.",
    "Entidad vaciada.": "Entity cleared.",
    "Memoria restaurada a los valores de ejemplo.": "Memory restored to sample values.",
    "Selecciona un registro para guardarlo.": "Select a record to save it.",
    "Selecciona un registro para eliminarlo.": "Select a record to delete it.",
    "JSON invalido": "Invalid JSON",
    "No se pudo interpretar el registro:\n{exc}": "Could not parse the record:\n{exc}",
    "Registro invalido": "Invalid record",
    "El registro debe ser un objeto JSON.": "The record must be a JSON object.",
    "Vaciar entidad": "Clear entity",
    "Reiniciar memoria": "Reset memory",
    "¿Vaciar todos los registros de «{name}»?": "Clear all records in «{name}»?",
    "¿Restaurar los datos de ejemplo de «{name}»?": "Restore the sample data for «{name}»?",

    # -- simulador --------------------------------------------------------
    "SIMULADOR HTTP EN VIVO": "LIVE HTTP SIMULATOR",
    "Peticion de prueba": "Test request",
    "Enviar peticion HTTP": "Send HTTP request",
    "Cabeceras y cuerpo JSON  +": "Headers & JSON body  +",
    "Cabeceras y cuerpo JSON  −": "Headers & JSON body  −",
    "BEARER TOKEN": "BEARER TOKEN",
    "COOKIE DE ROL": "ROLE COOKIE",
    "CUERPO (POST / PUT)": "BODY (POST / PUT)",
    "Sin cookie": "No cookie",
    "cliente": "client",
    "editor": "editor",
    "invitado": "guest",
    "RESPUESTA DEL SERVIDOR": "SERVER RESPONSE",
    "// Pulsa «Enviar peticion HTTP» para probar el endpoint activo.":
        "// Press «Send HTTP request» to test the active endpoint.",
    "Formatear": "Format",
    "Copiar": "Copy",
    "Enviando...": "Sending...",
    "Consultando el servidor...": "Contacting the server...",
    "Sin conexion": "No connection",

    # -- proyectos, estado y dialogos -------------------------------------
    "Crea un espacio de trabajo con su propio puerto y servidor simulado.":
        "Create a workspace with its own port and mock server.",
    "Nombre del proyecto": "Project name",
    "Puerto del mock": "Mock port",
    "Valor": "Value",
    "Cancelar": "Cancel",
    "Aceptar": "OK",
    "Nombre vacio": "Empty name",
    "El proyecto necesita un nombre.": "The project needs a name.",
    "Puerto invalido": "Invalid port",
    "Usa un puerto entre 1024 y 65535.": "Use a port between 1024 and 65535.",
    "El puerto debe ser un numero entero.": "The port must be an integer.",
    "Puerto ocupado": "Port in use",
    "El puerto {port} ya lo usa otro proyecto.": "Port {port} is already used by another project.",
    "El puerto {port} no esta libre en {host}.": "Port {port} is not free on {host}.",
    "El puerto {port} no esta libre.": "Port {port} is not free.",
    "Proyecto «{name}» creado en el puerto {port}.": "Project «{name}» created on port {port}.",
    "Proyecto vacío creado en el puerto {port}.": "Empty project created on port {port}.",
    "Nombre duplicado": "Duplicate name",
    "Ya existe un proyecto con ese nombre.": "A project with that name already exists.",
    "Proyecto unico": "Only project",
    "No se puede eliminar el unico proyecto del espacio.":
        "The only project in the workspace cannot be deleted.",
    "¿Eliminar «{name}» y todas sus rutas?": "Delete «{name}» and all its routes?",
    "Proyecto eliminado.": "Project deleted.",
    "Proyecto abierto: {name}.": "Project opened: {name}.",
    "El servidor ya esta detenido.": "The server is already stopped.",
    "Importar proyecto SimAPI": "Import SimAPI project",
    "Proyecto SimAPI": "SimAPI project",
    "Todos": "All files",
    "No se pudo importar": "Could not import",
    "Formato invalido": "Invalid format",
    "El archivo no contiene un proyecto SimAPI.": "The file does not contain a SimAPI project.",
    "Sin proyectos": "No projects",
    "El archivo no contiene proyectos.": "The file does not contain projects.",
    "Proyecto importado: {name}.": "Project imported: {name}.",
    "Proyectos importados: {n}.": "Projects imported: {n}.",
    "Proyectos importados: {n}. Duplicados omitidos: {m}.":
        "Projects imported: {n}. Duplicates skipped: {m}.",
    "Sin cambios": "No changes",
    "Los proyectos importados ya existen en el espacio de trabajo.":
        "The imported projects already exist in the workspace.",
    "Sin ejemplos": "No examples",
    "No se encontraron proyectos de ejemplo en {path}.":
        "No sample projects were found in {path}.",
    "Los proyectos de ejemplo ya estan cargados en el espacio de trabajo.":
        "The sample projects are already loaded in the workspace.",
    "Ejemplos cargados: {n}.": "Sample projects loaded: {n}.",
    "Ejemplos cargados: {n}. Duplicados omitidos: {m}.":
        "Sample projects loaded: {n}. Duplicates skipped: {m}.",
    "Exportar proyecto SimAPI": "Export SimAPI project",
    "Exportar documentacion del proyecto (JSON/Markdown)...":
        "Export project documentation (JSON/Markdown)...",
    "Exportar documentacion del proyecto": "Export project documentation",
    "Documento JSON": "JSON document",
    "Documento Markdown": "Markdown document",
    "Documentacion exportada en {path}": "Documentation exported to {path}",
    "No se pudo exportar": "Could not export",
    "Exportado en {path}": "Exported to {path}",
    "No se pudo iniciar el servidor": "Could not start the server",
    "No se pudo abrir el puerto": "Could not open the port",
    "Puerto actualizado a {port}.": "Port updated to {port}.",
    "Servidor {state} en el puerto {port}.": "Server {state} on port {port}.",
    "iniciado": "started",
    "detenido": "stopped",
    "Restaurar estado de fabrica": "Restore factory state",
    "Se reemplazaran todos los proyectos actuales por un proyecto vacio.\nEsta accion no se puede deshacer.":
        "All current projects will be replaced by an empty project.\nThis action cannot be undone.",
    "Estado de fabrica restaurado.": "Factory state restored.",
    "Carpeta de datos": "Data folder",
    "Carpeta de datos: {path}": "Data folder: {path}",
    "El mock de «{name}» escucha en {host}. Elige un puerto libre.":
        "The mock for «{name}» listens on {host}. Choose a free port.",
    "Nuevo puerto": "New port",
    "Escribe un numero entero.": "Enter an integer.",
    "Ese puerto ya lo usa otro proyecto.": "That port is already used by another project.",
    "Ese puerto no esta libre en este equipo.": "That port is not free on this machine.",

    # -- asistente inicial ------------------------------------------------
    "Configuracion visual inicial": "Initial visual setup",
    "SIMAPI — CONFIGURACION VISUAL INICIAL": "SIMAPI — INITIAL VISUAL SETUP",
    "PASO 1 DE 1": "STEP 1 OF 1",
    "Elige el estilo de interfaz para trabajar": "Choose the interface style to work with",
    "Puedes cambiar de estilo o alternar claro/oscuro en el menu Temas.":
        "You can change the style or switch light/dark from the Themes menu.",
    "ILUMINACION": "LIGHTING",
    "Claro": "Light",
    "Oscuro": "Dark",
    "Seleccionado": "Selected",
    "Seleccionar": "Select",
    "Puedes cambiar esto en: Menu > Temas": "You can change this in: Menu > Themes",
    "Iniciar espacio de trabajo": "Start workspace",
    "Los proyectos de ejemplo se cargan automaticamente.":
        "The sample projects are loaded automatically.",
    "El espacio de trabajo comienza con un proyecto vacio.":
        "The workspace starts with an empty project.",
    "Tema {name} · modo {mode}.": "Theme {name} · {mode} mode.",
    "oscuro": "dark",
    "claro": "light",

    # -- ayuda ------------------------------------------------------------
    "Ctrl+N   Nuevo proyecto\nCtrl+Shift+N   Nuevo proyecto vacío\nCtrl+O   Importar proyecto\nCtrl+S   Exportar espacio de trabajo\nCtrl+E   Exportar documentacion del proyecto\nCtrl+1   Rutas y endpoints\nCtrl+2   Entidades y esquemas\nCtrl+3   Seguridad y cookies\nCtrl+4   Memoria en vivo\nCtrl+B   Mostrar u ocultar simulador\nF5       Enviar peticion HTTP\nCtrl+Q   Salir":
        "Ctrl+N   New project\nCtrl+Shift+N   New empty project\nCtrl+O   Import project\nCtrl+S   Export workspace\nCtrl+E   Export project documentation\nCtrl+1   Routes & endpoints\nCtrl+2   Entities & schemas\nCtrl+3   Security & cookies\nCtrl+4   Live memory\nCtrl+B   Show/hide simulator\nF5       Send HTTP request\nCtrl+Q   Exit",
    "SimAPI {version}\nEntorno local de simulacion REST para escritorio.\n\nInterfaz nativa con Tkinter y backend Python de biblioteca estandar.\nTemas: Suizo, Industrial y Clasico 95, en claro y oscuro.\n\nEstado: {path}":
        "SimAPI {version}\nLocal REST simulation environment for the desktop.\n\nNative Tkinter interface with a standard-library Python backend.\nThemes: Swiss, Industrial and Classic 95, in light and dark.\n\nState: {path}",
}


def set_language(language: str) -> None:
    global LANGUAGE
    LANGUAGE = language if language in ("es", "en") else "es"


def get_language() -> str:
    return LANGUAGE


def T(text: str, **kwargs: Any) -> str:
    """Traduce un texto de la interfaz al idioma activo."""
    result = EN.get(text, text) if LANGUAGE == "en" else text
    if kwargs:
        try:
            result = result.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return result
