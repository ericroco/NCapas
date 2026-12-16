# Pasos para la demo en 3 PCs (casas distintas)

Cada integrante levanta solo su nodo. Orden de arranque: **datos, negocio, presentación**.

| Integrante | Nodo | Puerto | Carpeta |
|---|---|---|---|
| Ricardo | Datos | 8002 | `nodo_datos` |
| Daniel | Negocio | 8001 | `nodo_negocio` |
| Eric | Presentación | 8000 | `nodo_presentacion` |

Flujo: Presentación (Eric) → Negocio (Daniel) → Datos (Ricardo).

## Pasos para todos

1. Instalar Tailscale, iniciar sesión y estar en la misma red de Tailscale que los otros dos.
2. Ver su propia IP de Tailscale (empieza con `100.`): `tailscale ip -4`. Pasársela al integrante que la necesita (ver abajo).
3. Abrir Docker Desktop y esperar a que diga "Engine running".
4. Tener el repo actualizado: `git clone https://github.com/ericroco/NCapas.git` o, si ya lo tienen, `git pull`.
5. Si antes levantaron todo junto desde la carpeta raíz, apagarlo (`docker compose down` en esa carpeta). Si no, los puertos chocan.

## Ricardo — nodo de datos (8002)

1. Abrir el puerto en el firewall (PowerShell como administrador):
   ```
   netsh advfirewall firewall add rule name="NCapas 8002" dir=in action=allow protocol=TCP localport=8002
   ```
2. Entrar a la carpeta y crear el `.env`:
   ```
   cd nodo_datos
   copy .env.example .env
   ```
3. Editar el `.env`:
   ```
   RESPONSABLE_NODO=Ricardo
   DB_PASSWORD=<clave que elija Ricardo>
   ```
4. Levantar: `docker compose up --build -d`
5. Comprobar en el navegador: `http://localhost:8002/api/salud/`
6. Pasarle su IP de Tailscale a Daniel.

## Daniel — nodo de negocio (8001)

1. Abrir el puerto en el firewall (PowerShell como administrador):
   ```
   netsh advfirewall firewall add rule name="NCapas 8001" dir=in action=allow protocol=TCP localport=8001
   ```
2. Entrar a la carpeta y crear el `.env`:
   ```
   cd nodo_negocio
   copy .env.example .env
   ```
3. Editar el `.env`:
   ```
   RESPONSABLE_NODO=Daniel
   URL_NODO_DATOS=http://<IP de Tailscale de Ricardo>:8002
   ```
4. Esperar a que Ricardo tenga su nodo arriba. Comprobarlo abriendo `http://<IP de Ricardo>:8002/api/salud/`.
5. Levantar: `docker compose up --build -d`
6. Comprobar: `http://localhost:8001/api/salud/`
7. Pasarle su IP de Tailscale a Eric.

## Eric — nodo de presentación (8000)

1. Abrir el puerto en el firewall (PowerShell como administrador):
   ```
   netsh advfirewall firewall add rule name="NCapas 8000" dir=in action=allow protocol=TCP localport=8000
   ```
2. Entrar a la carpeta y crear el `.env`:
   ```
   cd nodo_presentacion
   copy .env.example .env
   ```
3. Editar el `.env`:
   ```
   RESPONSABLE_NODO=Eric
   URL_NODO_NEGOCIO=http://<IP de Tailscale de Daniel>:8001
   ```
4. Esperar a que Daniel tenga su nodo arriba.
5. Levantar: `docker compose up --build -d`
6. Comprobar el estado de las tres capas en `http://localhost:8000/nodos/`.

## Para el video

Ver el guion en [GUIA_NODOS.md](./GUIA_NODOS.md): parte 1 en una sola PC y parte 2 con las tres PCs. Lo más práctico para la parte 2 es una videollamada donde cada uno comparte pantalla y uno graba.

## Apagar al terminar

`docker compose down` dentro de la carpeta de cada nodo.
