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
| `POST /recomendaciones` | 🔒 | JSON `{"gusto": "le gustó Pedro Páramo, quiere algo corto y mexicano"}` | `200` `[{"libro_id": 1, "nombre": "Pedro Páramo", "motivo": "Es la novela corta de Rulfo."}]` |

- **Libro que se manda:** `nombre` texto de 1 a 200 caracteres y no solo espacios; `autor_id` y `editorial_id` enteros ≥ 1 que existan.
- **Libros:** siempre ordenados por `id`; el filtro `autor_id` se aplica antes de recortar la tanda. Los libros traen solo `autor_id` y `editorial_id`: los nombres salen de `/autores` y `/editoriales`.
- **Paginación:** la API no devuelve el total. Si llegan menos libros que `limit`, es la última tanda; una tanda fuera de rango devuelve `200` con `[]`.
- **Recomendaciones:** `gusto` es texto de 3 a 300 caracteres y no solo espacios. Devuelve de 0 a 3 libros, todos del catálogo y sin repetir; `[]` si ninguno encaja. El `motivo` lo escribe Gemini y cambia en cada llamada. Puede tardar varios segundos (hasta 20). El `gusto` se envía a Google: no lleva el nombre ni datos personales del lector.

## Errores

Todos responden `{"detail": "<mensaje>"}`, salvo el `422`. Si aplican varios, gana el primero de este orden: `401`, `422`, `404`, `400`, `409`; en `/recomendaciones`, los de Gemini (`502`, `503`, `504`) van al final.

| Código | Cuándo | Rutas | Mensaje exacto |
| --- | --- | --- | --- |
| `400` | `autor_id` no existe (se revisa primero) | `POST`, `PUT` libros | `No existe un autor con ese id: 99` |
| `400` | `editorial_id` no existe | `POST`, `PUT` libros | `No existe una editorial con ese id: 99` |
| `401` | correo o contraseña equivocados | `POST /login` | `Correo o contraseña incorrectos` |
| `401` | falta el encabezado `Authorization` | 🔒 | `Falta el token: inicia sesión` |
| `401` | token falso, vencido o de una cuenta que ya no existe | 🔒 | `Token inválido o vencido` |
| `404` | el libro no existe | `GET`, `PUT`, `DELETE` `/libros/{libro_id}` | `No existe un libro con id 9999` |
| `404` | el catálogo no tiene libros (no se llama a Gemini) | `POST /recomendaciones` | `El catálogo está vacío: no hay libros que recomendar` |
| `409` | el libro tiene préstamos | `DELETE /libros/{libro_id}` | `El libro 1 tiene 1 préstamos` |
| `422` | datos inválidos | cualquiera que reciba datos | ver abajo |
| `502` | Gemini falló o contestó algo que no se entiende | `POST /recomendaciones` | `Gemini no pudo dar una recomendación; intenta de nuevo` |
| `503` | el servidor no tiene `GEMINI_API_KEY` | `POST /recomendaciones` | `El recomendador no está configurado: falta la API key de Gemini` |
| `504` | Gemini tardó más de 20 segundos | `POST /recomendaciones` | `Gemini tardó demasiado en responder; intenta de nuevo` |

**`422`** trae una lista con un error por campo. `loc` dice dónde está (`body`, `query` o `path`) y en qué campo, para poner `msg` junto a él; `type` identifica el caso. Si `loc` es solo `["body"]` o trae una posición numérica, el error es del cuerpo entero.

```json
{"detail": [{"type": "string_too_short", "loc": ["body", "nombre"], "msg": "No puede quedar vacío"}]}
```

| Caso | `type` | `msg` exacto |
| --- | --- | --- |
| `nombre` vacío | `string_too_short` | `No puede quedar vacío` |
| `nombre` solo con espacios | `value_error` | `El nombre no puede ser solo espacios` |
| `nombre` de más de 200 caracteres | `string_too_long` | `Debe tener como máximo 200 caracteres` |
| `nombre` o `gusto` que no es texto | `string_type` | `Debe ser texto` |
| `gusto` de menos de 3 caracteres | `string_too_short` | `Debe tener al menos 3 caracteres` |
| `gusto` de más de 300 caracteres | `string_too_long` | `Debe tener como máximo 300 caracteres` |
| `gusto` solo con espacios | `value_error` | `El gusto no puede ser solo espacios` |
| `autor_id` o `editorial_id` < 1, `limit` < 1 | `greater_than_equal` | `Debe ser mayor o igual a 1` |
| `skip` < 0 | `greater_than_equal` | `Debe ser mayor o igual a 0` |
| `limit` > 100 | `less_than_equal` | `Debe ser menor o igual a 100` |
| texto o `null` donde va un entero (`autor_id`, `libro_id`…) | `int_parsing` / `int_type` | `Debe ser un número entero` |
| número con decimales donde va un entero | `int_from_float` | `Debe ser un número entero, sin decimales` |
| falta un campo (también `username` o `password` del login) o el cuerpo | `missing` | `Este campo es obligatorio` |
| el cuerpo no es un objeto (por ejemplo, una lista) | `model_attributes_type` | `Debe ser un objeto JSON` |
| JSON mal escrito | `json_invalid` | `El cuerpo no es un JSON válido` |
