# Guía de los 3 nodos

```
 PC de Eric              PC de Daniel             PC de Ricardo
┌──────────────────┐    ┌──────────────────┐     ┌──────────────────┐
│ nodo_presentacion│───▶│ nodo_negocio     │────▶│ nodo_datos       │
│ views, forms,    │HTTP│ services         │HTTP │ models, repos,   │
│ templates        │    │ (reglas)         │     │ API + PostgreSQL │
│ :8000            │    │ :8001            │     │ :8002            │
└──────────────────┘    └──────────────────┘     └──────────────────┘
```

Cada carpeta `nodo_*` es un proyecto Django independiente (app `eventos`, proyecto `eventos_deportivos`), con su propio `Dockerfile`, `requirements.txt`, `docker-compose.yml` y `.env.example`. Solo `nodo_datos` tiene base de datos; los otros dos hablan por HTTP con el nodo siguiente.

## 1. Levantar todo en una sola PC

```bash
docker compose up --build
```

Abrir http://localhost:8000. En http://localhost:8000/nodos/ se ve el estado de las tres capas.

## 2. Levantar en 3 PCs (misma red Wi-Fi)

Orden: **datos → negocio → presentación**. En cada PC:

1. Averiguar la IP con `ipconfig` (Dirección IPv4, por ejemplo `192.168.1.30`).
2. Abrir el puerto del nodo en el firewall (PowerShell como administrador):
   ```powershell
   netsh advfirewall firewall add rule name="NCapas nodo" dir=in action=allow protocol=TCP localport=8002
   ```
   Usar `8002` en la PC de datos, `8001` en la de negocio y `8000` en la de presentación.
3. Entrar a la carpeta del nodo, copiar `.env.example` a `.env` y completar los valores:
   - `nodo_datos/.env`: `RESPONSABLE_NODO` y `DB_PASSWORD`.
   - `nodo_negocio/.env`: `URL_NODO_DATOS=http://IP-DE-RICARDO:8002`.
   - `nodo_presentacion/.env`: `URL_NODO_NEGOCIO=http://IP-DE-DANIEL:8001`.
4. `docker compose up --build -d`
5. Comprobar: `http://IP:8002/api/salud/` (datos), `http://IP:8001/api/salud/` (negocio, también muestra si ve a datos) y `http://IP-DE-ERIC:8000/nodos/`.

Si las PCs no están en la misma red, instalar Tailscale en las tres y usar las IP `100.x.x.x` que da Tailscale.

## 3. Agregar una funcionalidad (ejemplo: Equipo)

Es el mismo orden de la `GuiaEstudiante.md`, repartido en los tres nodos. Copiar lo que ya existe para Deporte.

### Nodo 3 — `nodo_datos/eventos/`
1. `models.py`: crear el modelo `Equipo`.
2. `python manage.py makemigrations eventos`
3. `repositories.py`:
   ```python
   class EquipoRepository(RepositorioBase):
       modelo = Equipo
   ```
4. `serializers.py`: `serializar_equipo(equipo)` devuelve un `dict` con los campos (las fechas como objetos `date`/`datetime`, el JSON se encarga).
5. `urls.py`: agregar
   ```python
   *rutas_recurso("equipos", EquipoRepository, serializar_equipo,
                  ("nombre", "deporte_id", "ciudad", "fecha_fundacion"),
                  {"nombre": "nombre__iexact", "deporte": "deporte_id"}),
   ```
   Eso crea `GET/POST /api/equipos/` y `GET/PATCH/DELETE /api/equipos/<id>/`.

### Nodo 2 — `nodo_negocio/eventos/`
1. `repositorios_remotos.py`:
   ```python
   class EquipoRepository(RepositorioRemoto):
       recurso = "equipos"
   ```
2. `services.py`: `EquipoService` con `obtener_todos`, `obtener_por_id`, `crear`, `actualizar`, `eliminar`. Las reglas van aquí y se rechazan con `raise ValidationError("mensaje")`; el mensaje le llega tal cual al usuario en el nodo 1.
3. `urls.py`: `*rutas_servicio("equipos", EquipoService, ("nombre", "deporte_id", "ciudad", "fecha_fundacion"), ("deporte",)),`

### Nodo 1 — `nodo_presentacion/eventos/`
1. `servicios_remotos.py`:
   ```python
   class EquipoService(ServicioRemoto):
       recurso = "equipos"
   ```
2. `forms.py`: `EquipoForm(forms.Form)` (no `ModelForm`: este nodo no tiene base de datos). Para el deporte usar un `TypedChoiceField` como en `EventoForm`.
3. `views.py`: cinco clases cortas heredando de `ListaView`, `CrearView`, `DetalleView`, `EditarView` y `EliminarView` (ver las de Deporte).
4. `urls.py` y los templates `lista_equipos.html`, `crear_equipo.html`, `detalle_equipo.html`, `eliminar_equipo.html`. Agregar el enlace en `base.html`.

### Diferencias con la guía original
- Los datos llegan como diccionarios: en templates usar `equipo.id` (no `.pk`) y `lista|length` (no `.count`).
- Los campos de fecha deben empezar con `fecha` para que se conviertan solos de texto a fecha entre nodos.
- Eliminar siempre pasa por el servicio (`EliminarView`), así se respetan las reglas de negocio.

### Pruebas
En cada nodo: `python manage.py test`. Hay ejemplos en `tests.py` de los tres nodos (en los nodos 1 y 2 se simula el nodo siguiente con `unittest.mock`).

## 4. Guion del video

**Parte 1 — 3 min, una PC:** `docker compose up --build`, mostrar los 4 contenedores (`docker compose ps`), recorrer deportes, eventos, participantes e inscripciones, y mostrar una regla (cupo lleno o inscripción duplicada).

**Parte 2 — 2 min, 3 PCs:** cada integrante muestra su terminal con su nodo corriendo y su IP; en `/nodos/` se ven las tres capas en línea con su responsable. Se apaga un nodo (`docker compose stop`) y se muestra que la presentación avisa qué capa cayó; se vuelve a levantar y todo sigue funcionando.
