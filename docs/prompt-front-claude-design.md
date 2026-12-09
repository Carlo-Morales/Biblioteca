<!-- Prompts del front, en el orden en que se usan:
     Paso 1 (Claude Design): copia desde "Diseña el front…" hasta el final del contrato,
     justo antes de "Paso 2".
     Paso 2 (Claude Code): cuando Claude Design te dé su comando para Claude Code, ponlo
     en lugar de "[aquí va el comando copiado de Claude Design]" y pega todo el paso 2
     en Claude Code.
     El contrato es una copia de docs/contrato-api.md: si cambia, vuelve a pegarlo aquí. -->

# Paso 1 · Prompt para Claude Design

Diseña el front de "Biblioteca Inadaptados", una app web en español conectada a la API cuyo contrato te pego abajo. No inventes campos ni endpoints: usa solo los del contrato.

### Dos tipos de persona:
- **El lector:** entra sin cuenta y consulta el catálogo.
- **La bibliotecaria:** inicia sesión con correo y contraseña y administra los libros.

### Pantallas:
1. **Catálogo:** libros con nombre, autor y editorial (los nombres salen de `/autores` y `/editoriales`), filtro por autor y paginación de 10 en 10 con "Anterior" y "Siguiente". La API no devuelve el total: "Siguiente" se desactiva cuando llegan menos de 10.
2. **Detalle de un libro.**
3. **Iniciar sesión.**
4. **Panel de la bibliotecaria:** tabla de libros con editar y dar de baja, y un formulario para dar de alta o editar (nombre, y autor y editorial como listas). Antes de dar de baja, pide confirmación.

### Estados que tienen que estar dibujados:
- Cargando
- Catálogo vacío
- Página sin resultados
- Libro que no existe (`404`)
- Datos inválidos (`422`, con el mensaje junto al campo)
- Autor o editorial que no existe (`400`)
- Libro con préstamos que no se puede borrar (`409`, explicado en palabras de persona)
- Sesión vencida (`401`: regresa a iniciar sesión con un aviso)

### Precisiones para que el diseño encaje con la API real:
- **Tres mensajes de `401`:** "Correo o contraseña incorrectos" sale al iniciar sesión y va dentro del formulario. "Falta el token: inicia sesión" y "Token inválido o vencido" salen en las rutas que escriben: ahí se regresa a iniciar sesión, y el aviso puede distinguir si nunca inició sesión o si la sesión venció.
- **El `422` trae `loc`:** dice en qué campo está el error, para poner el mensaje junto a él. Si `loc` es solo `["body"]` o trae una posición numérica, el error es del formulario entero y el aviso va arriba de él.
- **Cómo se va a construir:** el front real será HTML, CSS y JavaScript sin build y sin frameworks (nada de React, Node ni npm), servido por FastAPI en `/`. Diseña algo que se pueda implementar así, tal cual.

### Estilo y Estética:
- Limpio y legible, para usarse en el mostrador de una biblioteca, en computadora y en celular.
- **Colores:** azul marino `#26336c`, celeste `#3eb7ea`, amarillo `#e7e000` solo como acento, fondo hueso `#f4f1ea`.
- **Tipografías:** Raleway para textos y Source Code Pro para datos.

El prototipo tiene que ser navegable entre pantallas, con datos de ejemplo del contrato (*Pedro Páramo*, *Juan Rulfo*, *Fondo de Cultura Económica*).

---

# Contrato de la API · Biblioteca Inadaptados

Base: `http://127.0.0.1:8000` · Todo en JSON UTF-8, salvo `POST /login` · Referencia viva: `/docs` y `/openapi.json` · La dirección `/` queda reservada para el front.

**Sesión.** `POST /login` recibe un formulario (`application/x-www-form-urlencoded`, no JSON) con `username` (el correo) y `password`. Las rutas marcadas con 🔒 piden el encabezado `Authorization: Bearer <access_token>`. El token vence a los `MINUTOS_VIGENCIA` minutos (30 por omisión); después responde `401`.

## Endpoints

| Método y ruta | Token | Recibe | Devuelve (ejemplo real) |
| --- | --- | --- | --- |
| `GET /salud` | no | — | `200` `{"mensaje": "biblioteca Inadaptados, en línea"}` |
| `POST /login` | no | formulario: `username`, `password` | `200` `{"access_token": "eyJhbGciOiJI...", "token_type": "bearer"}` |
| `GET /autores` | no | — | `200` `[{"id": 1, "nombre": "Juan Rulfo"}, {"id": 2, "nombre": "Elena Garro"}]` |
| `GET /editoriales` | no | — | `200` `[{"id": 1, "nombre": "Fondo de Cultura Económica"}, {"id": 2, "nombre": "Joaquín Mortiz"}]` |
| `GET /libros` | no | query: `autor_id` (opcional), `skip` (≥ 0, por omisión 0), `limit` (1 a 100, por omisión 10) | `200` con `?autor_id=1&skip=1&limit=1`: `[{"id": 2, "nombre": "El llano en llamas", "autor_id": 1, "editorial_id": 1}]` |
| `GET /libros/{libro_id}` | no | — | `200` `{"id": 1, "nombre": "Pedro Páramo", "autor_id": 1, "editorial_id": 1}` |
| `POST /libros` | 🔒 | JSON `{"nombre": "El gallo de oro", "autor_id": 1, "editorial_id": 1}` | `201` `{"id": 4, "nombre": "El gallo de oro", "autor_id": 1, "editorial_id": 1}` |
| `PUT /libros/{libro_id}` | 🔒 | JSON completo, igual que `POST` | `200` el libro actualizado, igual que `GET /libros/{libro_id}` |
| `DELETE /libros/{libro_id}` | 🔒 | — | `204` sin cuerpo |

- **Libro que se manda:** `nombre` texto de 1 a 200 caracteres y no solo espacios; `autor_id` y `editorial_id` enteros ≥ 1 que existan.
- **Libros:** siempre ordenados por `id`; el filtro `autor_id` se aplica antes de recortar la tanda. Los libros traen solo `autor_id` y `editorial_id`: los nombres salen de `/autores` y `/editoriales`.
- **Paginación:** la API no devuelve el total. Si llegan menos libros que `limit`, es la última tanda; una tanda fuera de rango devuelve `200` con `[]`.

## Errores

Todos responden `{"detail": "<mensaje>"}`, salvo el `422`. Si aplican varios, gana el primero de este orden: `401`, `422`, `404`, `400`, `409`.

| Código | Cuándo | Rutas | Mensaje exacto |
| --- | --- | --- | --- |
| `400` | `autor_id` no existe (se revisa primero) | `POST`, `PUT` libros | `No existe un autor con ese id: 99` |
| `400` | `editorial_id` no existe | `POST`, `PUT` libros | `No existe una editorial con ese id: 99` |
| `401` | correo o contraseña equivocados | `POST /login` | `Correo o contraseña incorrectos` |
| `401` | falta el encabezado `Authorization` | 🔒 | `Falta el token: inicia sesión` |
| `401` | token falso, vencido o de una cuenta que ya no existe | 🔒 | `Token inválido o vencido` |
| `404` | el libro no existe | `GET`, `PUT`, `DELETE` `/libros/{libro_id}` | `No existe un libro con id 9999` |
| `409` | el libro tiene préstamos | `DELETE /libros/{libro_id}` | `El libro 1 tiene 1 préstamos` |
| `422` | datos inválidos | cualquiera que reciba datos | ver abajo |

**`422`** trae una lista con un error por campo. `loc` dice dónde está (`body`, `query` o `path`) y en qué campo, para poner `msg` junto a él; `type` identifica el caso. Si `loc` es solo `["body"]` o trae una posición numérica, el error es del cuerpo entero.

```json
{"detail": [{"type": "string_too_short", "loc": ["body", "nombre"], "msg": "No puede quedar vacío"}]}
```

| Caso | `type` | `msg` exacto |
| --- | --- | --- |
| `nombre` vacío | `string_too_short` | `No puede quedar vacío` |
| `nombre` solo con espacios | `value_error` | `El nombre no puede ser solo espacios` |
| `nombre` de más de 200 caracteres | `string_too_long` | `Debe tener como máximo 200 caracteres` |
| `nombre` que no es texto | `string_type` | `Debe ser texto` |
| `autor_id` o `editorial_id` < 1, `limit` < 1 | `greater_than_equal` | `Debe ser mayor o igual a 1` |
| `skip` < 0 | `greater_than_equal` | `Debe ser mayor o igual a 0` |
| `limit` > 100 | `less_than_equal` | `Debe ser menor o igual a 100` |
| texto o `null` donde va un entero (`autor_id`, `libro_id`…) | `int_parsing` / `int_type` | `Debe ser un número entero` |
| número con decimales donde va un entero | `int_from_float` | `Debe ser un número entero, sin decimales` |
| falta un campo (también `username` o `password` del login) o el cuerpo | `missing` | `Este campo es obligatorio` |
| el cuerpo no es un objeto (por ejemplo, una lista) | `model_attributes_type` | `Debe ser un objeto JSON` |
| JSON mal escrito | `json_invalid` | `El cuerpo no es un JSON válido` |

---

# Paso 2 · Integrar Claude Design con Claude Code

[aquí va el comando copiado de Claude Design]

Implementa ese diseño así:
- HTML, CSS y JavaScript sin build, sin Node, sin npm y sin frameworks: backend/app/web/index.html,
  app.js y estilos.css.
- FastAPI los sirve con StaticFiles en http://127.0.0.1:8000/. Monta el front después de declarar
  todas las rutas de la API, para que /libros, /login, /autores y /editoriales sigan contestando
  JSON.
- El JavaScript llama a la API con rutas relativas (/libros, no http://...), usando solo lo que dice
  docs/contrato-api.md.
- El login manda username y password como formulario a /login, guarda el token en sessionStorage y
  lo manda como Authorization: Bearer en las rutas que escriben. Si la API responde 401, regresa a
  iniciar sesión con un aviso.
- Cada error de la API se muestra con su mensaje, en el lugar donde ocurrió.
- Pinta los datos de la API con textContent, nunca con innerHTML: así un nombre de libro con
  HTML no puede ejecutar código ni robar el token.
- No cambies el comportamiento de ningún endpoint. Si el diseño pide algo que la API no tiene,
  dímelo en lugar de inventarlo.
- Corre pytest al final: las 52 pruebas de antes tienen que seguir pasando. Agrega una que
  compruebe que / devuelve el HTML y /libros sigue devolviendo JSON.
