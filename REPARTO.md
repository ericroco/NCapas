# Reparto del trabajo — Eventos Deportivos N-Capas

## Integrantes

| Integrante | GitHub | Nodo en la demo | Funcionalidades |
|---|---|---|---|
| Eric | `ericroco` | Nodo 1 — Presentación | Base de 3 nodos + Inscripciones |
| Daniel | `Dacampoverde11` | Nodo 2 — Lógica de Negocio | Sedes / Escenarios + Categorías por evento |
| Ricardo | `ricardofel` | Nodo 3 — Datos | Equipos / Clubes (módulo de la guía) + Árbitros / Jueces |

La asignación de nodos se puede intercambiar. Lo único fijo es que cada PC levanta solo su capa.

## Cómo se reparte: funcionalidad por persona, capa por PC

- **Código (vertical):** cada uno desarrolla sus funcionalidades completas en las tres capas siguiendo el orden de la guía: Model → Repository → Service → Form → View → URLs → Templates.
- **Ejecución (horizontal):** en la demo, todos tienen el repo completo, pero cada PC levanta solo su nodo:

```
 PC de Eric              PC de Daniel             PC de Ricardo
┌──────────────────┐    ┌──────────────────┐     ┌──────────────────┐
│ Nodo 1           │    │ Nodo 2           │     │ Nodo 3           │
│ PRESENTACIÓN     │───▶│ LÓGICA NEGOCIO   │────▶│ DATOS            │
│ views, forms,    │HTTP│ services         │HTTP │ models,          │
│ templates        │    │ (reglas)         │     │ repositories,    │
│ :8000            │    │ :8001            │     │ API :8002        │
└──────────────────┘    └──────────────────┘     └──────────────────┘
```

Cada nodo corre en Docker; PostgreSQL vive solo dentro del nodo de datos. Cómo levantarlos y cómo agregar una funcionalidad en cada nodo: [GUIA_NODOS.md](./GUIA_NODOS.md). Para la primera parte del video (3 min) también se podrán levantar los tres nodos en una sola PC con un único `docker compose up`.

## Funcionalidades

### Base de 3 nodos — Eric ✅ hecha
- Separar el proyecto en tres nodos que se comunican por HTTP.
- Migrar Deporte, Evento y Participante a esa estructura: sirven de molde para los demás.
- Configurar Docker por nodo, las variables de entorno (IP de cada nodo) y PostgreSQL.
- Corregir los errores listados abajo.

### Equipos / Clubes — Ricardo
Es el módulo que pide la guía (sección "Ejemplo Práctico: Agregar Equipo"). Campos: nombre único, deporte, ciudad y fecha de fundación. CRUD completo.

### Árbitros / Jueces — Ricardo
CRUD de árbitro (nombre, apellido, documento único, deporte, nivel o certificación) y asignación de árbitros a eventos. Reglas: un árbitro no puede tener dos eventos a la misma hora, y solo arbitra eventos de su deporte.

### Sedes / Escenarios — Daniel ✅ hecha (rama `feature/sedes`)
- ✅ CRUD de sede (nombre, dirección, ciudad, capacidad) en los tres nodos.
- ✅ El campo de texto `Evento.lugar` se reemplazó por una relación con Sede; la migración `0004_evento_sede_datos` crea una sede por cada lugar existente.
- ✅ Regla: no puede haber dos eventos en la misma sede a la misma hora (mismo día y misma hora de reloj en America/Guayaquil: 10:00 y 10:45 chocan, 10:00 y 11:00 no).
- ✅ Reglas extra: el cupo máximo del evento no puede superar la capacidad de la sede, y no se elimina una sede con eventos.

### Categorías por evento — Daniel ✅ hecha (en rama `feature/categorias`)
CRUD de categorías dentro de un evento (por ejemplo Sub-17, Femenino, Libre), con cupo máximo opcional. Regla: no se repite el nombre de una categoría dentro del mismo evento.
- ✅ Modelo `Categoria` con restricción única (evento, nombre) y API `/api/categorias/` en el nodo de datos.
- ✅ Reglas en el nodo de negocio: nombre único en el evento sin distinguir mayúsculas, espacios ni tildes en mayúscula; el cupo no supera el del evento; no se crean categorías en eventos pasados; una categoría no cambia de evento.
- ✅ Pantallas anidadas en el detalle del evento (agregar, editar, eliminar).

### Inscripciones — Eric (va al final, depende de Equipos y Categorías)
- ✅ Inscribir y anular inscripciones de participantes (desde el evento, desde el participante o desde el menú Inscripciones), con número de inscripción automático.
- ✅ Reglas: sin duplicados, nada de inscribir en eventos pasados, respetar el cupo del evento (`cupo_maximo`).
- Pendiente: inscripción de equipos en un evento o categoría, cuando estén Equipos y Categorías.

## Orden de trabajo

1. ✅ Eric termina la base de 3 nodos y la sube a `main`.
2. Cada uno trabaja en su propia rama (`feature/equipos`, `feature/arbitros`, `feature/sedes`, `feature/categorias`, `feature/inscripciones`) y abre un Pull Request a `main`.
3. Otro integrante revisa el Pull Request antes de unirlo.
4. Prueba integrada en las tres PCs y grabación del video.

## Errores encontrados en el proyecto original (no copiarlos)

Todos quedaron corregidos en la base de 3 nodos.

1. **Eliminar se salta la capa de negocio.** En Django 4.2, sobrescribir `delete()` en un `DeleteView` ya no se ejecuta al enviar el formulario. Hoy, al borrar un deporte con eventos, se borra junto con todos sus eventos, aunque `DeporteService.eliminar` lo prohíbe. El ejemplo de Equipo de la guía tiene el mismo error. La lógica va en `form_valid()`.
2. **`ALLOWED_HOSTS = []`:** desde otra PC de la red la app responde 400. Hay que leerlo de una variable de entorno.
3. **PostgreSQL no se usa:** `docker-compose.yml` levanta PostgreSQL, pero `settings.py` sigue en SQLite y falta `psycopg2` en `requirements.txt`.
4. **`venv/` está subido al repo** (40 MB de un entorno Linux, inútil en Windows) y no existe `.dockerignore`, así que se copia dentro de la imagen.
5. **`.gitignore` ignora `/static`:** cualquier CSS o JS nuevo no se sube.
6. **No se pueden editar eventos ya pasados:** el formulario rechaza cualquier fecha pasada, incluso al editar solo la descripción.
7. **`SECRET_KEY` fija en el código** y `tests.py` vacío.

## Pendiente de confirmar

- Con el profesor: ¿el grupo hace las cinco funcionalidades, o se reparte una por grupo y la obligatoria es Equipo?
- Para la demo: ¿las tres PCs van a estar en la misma red (mismo Wi-Fi)? Si no, hay que usar Tailscale para simular la red local.
- Cada integrante necesita Docker Desktop instalado y debe abrir en el firewall de Windows el puerto de su nodo.
