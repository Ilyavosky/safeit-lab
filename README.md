# SafeIT Lab

<p align="center">
  <img src="logo.png" alt="Logo de SafeIT" width="120">
</p>

![Interfaz de SafeIT funcionando](preview.png)

![Flujo de safeit-lab](flujo.png)

| Recurso | Ruta en el repositorio | URL |
|---|---|---|
| Logo | `/logo.png` | https://raw.githubusercontent.com/Ilyavosky/safeit-lab/main/logo.png |
| Vista previa (interfaz funcionando) | `/preview.png` | https://raw.githubusercontent.com/Ilyavosky/safeit-lab/main/preview.png |
| Flujo | `/flujo.png` | https://raw.githubusercontent.com/Ilyavosky/safeit-lab/main/flujo.png |

Tres objetivos de laboratorio con fallos de seguridad deliberados para probar SafeIT. Es una sola app sin dependencias (solo Python 3.13) que cambia de comportamiento según la variable `LAB_PROFILE`. Se despliega como tres servicios de Railway desde el mismo repo.

Todo es ficticio: no ejecuta comandos, no lee archivos del servidor, no hace peticiones salientes y no guarda estado. Las respuestas "vulnerables" son texto fijo en memoria. Cada servicio dice en su raíz que es un laboratorio y publica `/.well-known/security.txt`.

## Servicios

| Servicio | `LAB_PROFILE` | Subdominio sugerido | Tema |
|---|---|---|---|
| Tienda legada | `tienda` | `tienda.ilyacori.com` | Tecnología vieja, sin cabeceras, cookies inseguras |
| API de pedidos | `pedidos` | `pedidos.ilyacori.com` | Configuración y archivos expuestos |
| API de socios | `socios` | `socios.ilyacori.com` | CORS, HSTS débil, control de acceso roto |

### tienda

- `Server: Apache/2.4.49 (Unix)` y `X-Powered-By: PHP/7.4.3`.
- Ninguna cabecera de seguridad. Dos cookies sin `Secure` ni `HttpOnly` (`PHPSESSID`, `cart`).
- Simulación de CVE-2021-41773: `/icons/.%2e/%2e%2e/.../etc/passwd` devuelve un `passwd` ficticio. La variante de ejecución de comandos (`POST .../bin/sh`) no existe y responde 404.
- `/backup.sql` expone un volcado ficticio.

Hallazgos esperados en SafeIT: 9 de cabeceras y cookies (5 de cabeceras, 4 de cookies cuando se prueba por https); nuclei debería marcar CVE-2021-41773 y el volcado SQL.

### pedidos

- `Server: nginx/1.14.0`, solo `X-Content-Type-Options`, `Access-Control-Allow-Origin: *` y `X-Application-Context`.
- `/.env` y `/.env.bak` con credenciales ficticias, `/.git/config` y `/.git/HEAD`.
- Swagger en `/v2/api-docs`, `/swagger.json`, `/openapi.json` y `/docs`.
- Actuator estilo Spring Boot: `/actuator`, `/actuator/env` (con una contraseña ficticia sin enmascarar), `/actuator/health`.
- `/admin` sin autenticación y `/api/pedidos/abc` que responde 500 con traza y consulta SQL.

Hallazgos esperados en SafeIT: 4 de cabeceras (HSTS, CSP, X-Frame-Options, Referrer-Policy); nuclei debería marcar `.env`, `.git/config`, Swagger y Actuator.

### socios

- `Server: Microsoft-IIS/7.5`, `X-AspNet-Version: 2.0.50727`, `X-Powered-By: ASP.NET`.
- HSTS con `max-age=300`, sin CSP ni Referrer-Policy.
- CORS que refleja cualquier `Origin` con `Access-Control-Allow-Credentials: true`.
- Cookies: `auth` con `Secure` pero sin `HttpOnly`, y `prefs` sin ninguno de los dos.
- `/crossdomain.xml` permisivo.
- Para pruebas manuales: `/api/v1/users` y `/api/v1/users/{id}` sin autenticación (IDOR), `POST /api/v1/login` que distingue usuario inexistente de contraseña incorrecta y acepta `admin`/`admin`, `/api/v1/me` que no verifica la firma del token, y listado de directorio en `/files/`.

Hallazgos esperados en SafeIT: 6 de cabeceras y cookies; nuclei debería marcar la configuración de CORS.

## Lo que SafeIT no va a ver aquí

- TLS: Railway termina el HTTPS con su propia configuración, así que `testssl` no encontrará problemas de protocolos o cifrados.
- Puertos: `nmap` solo verá 80 y 443 del borde de Railway, no el servicio real ni sus banners.
- Los fallos de control de acceso de `socios` (IDOR, enumeración, token sin firma) se prueban a mano con `curl` o Postman; ninguna plantilla de las etiquetas permitidas los cubre.

## Despliegue en Railway

1. Sube esta carpeta a un repo de GitHub (por ejemplo `safeit-lab`).
2. En Railway crea un proyecto con tres servicios desde ese repo. En cada uno, en Variables, define `LAB_PROFILE` con `tienda`, `pedidos` o `socios`. Railway inyecta `PORT` por su cuenta.
3. En cada servicio, Settings, Networking, Custom Domain: escribe el subdominio. Railway muestra un CNAME y un TXT `_railway-verify`.
4. En Cloudflare crea esos registros con la nube gris (solo DNS). Si queda en naranja, las cabeceras que ve SafeIT serían las de Cloudflare.
5. Espera a que Railway marque el dominio como activo y emita el certificado.

## Probar con SafeIT

El dominio `ilyacori.com` ya debe estar verificado en SafeIT. Los subdominios se descubren en el reconocimiento (Certificate Transparency puede tardar unos minutos tras emitirse el certificado). Para saltarte esa espera, registra el endpoint directamente:

```
python -m scripts.seed_lab_target --domain-id <uuid> --url https://tienda.ilyacori.com
```

Ese script está en `SafeIT/back/scripts`. Después lanza el escaneo de pruebas desde el front.

## Pruebas locales

```
python -m unittest discover -s tests -t .
LAB_PROFILE=socios PORT=8080 python -m lab
```

Cuando termines de probar, pausa o elimina los tres servicios en Railway: son objetivos públicos con fallos a propósito.
