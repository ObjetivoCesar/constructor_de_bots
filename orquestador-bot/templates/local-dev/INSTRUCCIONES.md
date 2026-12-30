# Plantillas del entorno local

Estas plantillas son referencias para el Hito 2; no constituyen una aplicación terminada.

## Antes de copiarlas

1. Completar el Hito 1: inspeccionar el repositorio real, archivos Compose existentes, puertos y stack.
2. Aprobar PostgreSQL y la versión de imagen con base en compatibilidad.
3. Confirmar que no existe un volumen/base local con datos que deban conservarse.
4. Copiar `compose.yaml` a la raíz como `compose.local.yaml` solo si no entra en conflicto con la infraestructura actual.
5. Copiar `.env.example` a `.env` en la raíz y reemplazar `POSTGRES_PASSWORD` por una clave local larga. Completar proveedor/modelo/API key después de elegirlos.
6. Agregar las reglas de `gitignore.fragment` al `.gitignore` raíz, conservando las reglas existentes.

## Inicio de referencia

Desde la raíz del proyecto, una vez aprobada la plantilla:

```bash
docker compose --env-file .env -f compose.local.yaml config
docker compose --env-file .env -f compose.local.yaml up -d
docker compose --env-file .env -f compose.local.yaml ps
```

El primer comando valida la configuración sin iniciar contenedores. Revisar su salida y comprobar que no muestra secretos antes de compartirla.

## Seguridad

- No subir `.env` a Git.
- No enviar capturas que muestren claves.
- La API key se utilizará desde el backend local, nunca desde Javascript del navegador.
- La plantilla expone PostgreSQL únicamente en `127.0.0.1:55432`.
- No conectarla a bases existentes ni cambiar la URL a producción.
- No ejecutar `docker compose down -v` sin comprender que elimina el volumen y los datos locales.
