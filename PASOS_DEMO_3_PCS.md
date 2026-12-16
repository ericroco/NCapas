# Pasos para la demo en 3 PCs (casas distintas)

Cada integrante levanta solo su nodo en su PC. Las tres PCs se ven por **Tailscale**, usando **la red de Eric como red central**: Eric es el dueño y Daniel y Ricardo entran a esa red como miembros.

```
              Red de Tailscale de Eric (tail5c34a9.ts.net)
 ┌──────────────────────────────────────────────────────────────────┐
 │  PC de Eric            PC de Daniel             PC de Ricardo    │
 │  Presentación :8000 ─▶ Negocio :8001      ─▶   Datos :8002       │
 │  (dueño de la red)                              (PostgreSQL)     │
 └──────────────────────────────────────────────────────────────────┘
```

| Integrante | Nodo | Puerto | Carpeta | IP de Tailscale (red de Eric) |
|---|---|---|---|---|
| Eric | Presentación | 8000 | `nodo_presentacion` | `100.120.214.108` |
| Daniel | Negocio | 8001 | `nodo_negocio` | (anotar al entrar a la red de Eric) |
| Ricardo | Datos | 8002 | `nodo_datos` | (anotar al entrar a la red de Eric) |

## Orden de trabajo

1. Daniel y Ricardo entran a la red de Eric y cada uno anota su IP en la tabla.
2. Ricardo levanta **datos** y le pasa su IP a Daniel.
3. Daniel pone la IP de Ricardo, levanta **negocio** y le pasa su IP a Eric.
4. Eric pone la IP de Daniel, levanta **presentación** y revisa `http://localhost:8000/nodos/`.

## Entrar a la red de Eric (Daniel y Ricardo)

No sirve tener una red de Tailscale propia y compartir la máquina: así Eric ve a Daniel, pero Daniel no ve a Ricardo y la capa de datos sale caída. La PC tiene que estar **dentro** de la red de Eric.

1. Aceptar la invitación que mandó Eric, con la misma cuenta de Google a la que llegó.
2. Instalar Tailscale (https://tailscale.com/download) si no lo tienen.
3. En PowerShell:
   ```
   tailscale login
   ```
   Se abre el navegador: entrar con **la cuenta con la que aceptaron la invitación** (puede no ser su correo personal) y, si pregunta a qué red entrar, elegir **la red de Eric** (aparece con el Gmail de Eric). Con otra cuenta la PC queda fuera de la red.
4. Si ya tenían Tailscale con su propia red, quedarse en la de Eric:
   ```
   tailscale switch --list
   tailscale switch <ID de la red de Eric>
   ```
5. Comprobar con `tailscale status`: su PC y la de Eric tienen que salir con nombres que terminan en `tail5c34a9.ts.net`. Si su PC termina en otro dominio, sigue en otra red.
6. Ver su IP con `tailscale ip -4` (empieza con `100.`) y anotarla en la tabla. Al cambiarse de red la IP cambia: la de antes ya no sirve.
7. Probar que ven a Eric: `tailscale ping 100.120.214.108`. Debe responder `pong`.

## Antes de levantar cualquier nodo (los tres)

1. Abrir Docker Desktop y esperar a que diga "Engine running".
2. Tener el repo actualizado: `git clone https://github.com/ericroco/NCapas.git` o, si ya lo tienen, `git pull`.
3. Si antes levantaron todo junto desde la carpeta raíz, apagarlo (`docker compose down` en esa carpeta). Si no, los puertos chocan.

## PC de Ricardo — nodo de datos (8002)

- [ ] Entrar a la red de Eric (sección de arriba) y anotar su IP.
- [ ] Abrir el puerto en el firewall (PowerShell como administrador):
  ```
  netsh advfirewall firewall add rule name="NCapas 8002" dir=in action=allow protocol=TCP localport=8002
  ```
- [ ] Crear el `.env`:
  ```
  cd nodo_datos
  copy .env.example .env
  ```
  y dejarlo así:
  ```
  RESPONSABLE_NODO=Ricardo
  DB_PASSWORD=<clave que elija Ricardo>
  ```
- [ ] Levantar: `docker compose up --build -d`
- [ ] Comprobar en el navegador: `http://localhost:8002/api/salud/`
- [ ] Pasarle su IP de Tailscale a Daniel.

## PC de Daniel — nodo de negocio (8001)

- [ ] Cambiar su PC a la red de Eric (sección de arriba) y anotar su IP nueva.
- [ ] Pasarle su IP nueva a Eric.
- [ ] Abrir el puerto en el firewall, si no lo hizo antes (PowerShell como administrador):
  ```
  netsh advfirewall firewall add rule name="NCapas 8001" dir=in action=allow protocol=TCP localport=8001
  ```
- [ ] Comprobar que ve el nodo de Ricardo: `http://<IP de Ricardo>:8002/api/salud/`
- [ ] Poner la IP de Ricardo en `nodo_negocio/.env` (si no existe: `copy .env.example .env`):
  ```
  RESPONSABLE_NODO=Daniel
  URL_NODO_DATOS=http://<IP de Ricardo>:8002
  ```
- [ ] Levantar o reiniciar con el `.env` nuevo: `docker compose up --build -d`
- [ ] Comprobar `http://localhost:8001/api/salud/`: debe decir `"estado": "ok"` también en `capa_datos`.

## PC de Eric — nodo de presentación (8000) y red central

- [x] Crear la red de Tailscale (Eric es el dueño). MagicDNS activado.
- [x] Invitar a Daniel y a Ricardo (los dos ya aceptaron).
- [ ] En la consola de Tailscale → Machines: tienen que aparecer las 3 PCs. Si alguna dice "Needs approval", aprobarla.
- [x] Abrir el puerto 8000 en el firewall.
- [x] Crear `nodo_presentacion/.env` y levantar el nodo.
- [ ] Cuando Daniel pase su IP nueva, ponerla en `nodo_presentacion/.env`:
  ```
  RESPONSABLE_NODO=Eric
  URL_NODO_NEGOCIO=http://<IP de Daniel>:8001
  ```
  y reiniciar: `docker compose up --build -d`
- [ ] Abrir `http://localhost:8000/nodos/`: las tres capas tienen que salir "En línea" con su responsable.

## Si algo falla

| Qué se ve | Qué revisar |
|---|---|
| En `/nodos/` la capa de **negocio** sale caída | La PC de Daniel está apagada, en otra red o con el nodo abajo. Eric prueba `tailscale ping <IP de Daniel>`. |
| Negocio en línea pero **datos** caído | Lo mismo con la PC de Ricardo, probado desde la PC de Daniel. Revisar también que `URL_NODO_DATOS` tenga la IP nueva de Ricardo. |
| `tailscale ping` responde pero el navegador no abre la página | Falta la regla del firewall de ese puerto o el contenedor no está corriendo (`docker compose ps`). |
| En `tailscale status` una PC termina en otro dominio | Esa PC sigue en su red propia: hacer `tailscale switch` a la red de Eric. |
| Cambié el `.env` y no pasa nada | Hay que reiniciar el nodo: `docker compose up -d`. |

La capa de presentación espera hasta 10 segundos al nodo de negocio y negocio espera 5 al de datos. Así, si datos se cae, negocio alcanza a responder y en `/nodos/` se ve exactamente qué capa falló.

## Para el video

Ver el guion en [GUIA_NODOS.md](./GUIA_NODOS.md): parte 1 en una sola PC y parte 2 con las tres PCs. Lo más práctico para la parte 2 es una videollamada donde cada uno comparte pantalla y uno graba.

## Apagar al terminar

`docker compose down` dentro de la carpeta de cada nodo.
