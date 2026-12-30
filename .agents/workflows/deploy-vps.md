---
description: Despliega constructor_de_bots a GitHub y al VPS Contabo (stack aislado, backup previo, migraciones dbmate y smoke tests)
---

# Deploy aislado a GitHub y VPS (`constructor_de_bots`)

1. Verifica que `.env.vps` exista localmente (nunca leer ni mostrar sus valores).
2. Ejecuta `.\scripts\deploy.ps1` desde la raíz del proyecto:
   ```powershell
   .\scripts\deploy.ps1
   ```
   - Opcional con mensaje de commit personalizado:
     ```powershell
     .\scripts\deploy.ps1 -Message "feat: descripcion breve"
     ```
   - Opcional sin volver a subir `.env.vps`:
     ```powershell
     .\scripts\deploy.ps1 -SkipEnvUpload
     ```
3. Confirma que el script reporte:
   - `REMOTE_SHA` igual al `SHA local`
   - `constructor_bots_db` y `constructor_bots_api` en estado `healthy`
   - `WIDGET_HTTP=200`
   - Prueba RLS con `0` filas sin `app.company_id`
4. Si algo falla, **no** borres volúmenes ni `/root/constructor-de-bots`; revisa el mensaje exacto del paso fallido.
