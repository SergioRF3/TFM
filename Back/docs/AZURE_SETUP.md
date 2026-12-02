# Configuración de Azure para el armario virtual

Guía para crear los recursos que necesita el backend (`armario.py`) para guardar las prendas:

| Qué | Servicio | Nombre |
|---|---|---|
| Imágenes de las prendas | Azure Blob Storage (cuenta existente `tfmstorage2026`) | contenedor privado `prendas` (nuevo; `tfm-container` se queda solo para los modelos) |
| Metadatos y predicción del modelo | Azure Cosmos DB for NoSQL | base de datos `armario-virtual`, contenedor `prendas`, partición `/userId` |

Cada prenda se guarda como un blob `{userId}/{id}.jpg` y un documento en Cosmos:

```json
{
  "id": "9b1c…", "userId": "demo", "blobName": "demo/9b1c….jpg", "contentType": "image/jpeg",
  "categoryId": 17, "categoryName": "Tee", "categoryType": "superior", "confidence": 87.3,
  "top3": [ … ], "createdAt": "2026-12-02T16:00:00+00:00"
}
```

> Los comandos están en **PowerShell**. Si usas Git Bash, antepón `MSYS_NO_PATHCONV=1` a los
> comandos con `--scope /subscriptions/...`, porque si no Git Bash reescribe esas rutas y fallan.

---

## 0. Antes de empezar (Azure for Students)

```powershell
az login
az account show --query "{suscripcion:name, id:id}" -o table   # debe ser "Azure for Students"

$RG  = "TFM"
$LOC = az group show -n $RG --query location -o tsv               # usa la misma región que el resto
$STORAGE = "tfmstorage2026"
$COSMOS  = "tfmcosmos2026"      # nombre único global: minúsculas, números y guiones
$APP     = "tfmapp2026"
```

- **Regiones permitidas:** la suscripción de estudiante tiene una directiva que limita las regiones
  (Portal → *Policy* → *Assignments* → "Allowed resource deployment regions"). Si `az cosmosdb create`
  falla con `RequestDisallowedByPolicy`, elige otra región de esa lista. Lo ideal es la misma que el
  Container App, para que la latencia sea mínima.
- **Coste:** tienes 100 USD de crédito y no hay cargos automáticos. Aun así, crea un presupuesto con
  alerta (Portal → *Cost Management* → *Budgets* → ámbito: grupo de recursos `TFM`, p. ej. 10 USD/mes).

---

## 1. Cosmos DB (nivel gratuito)

El **nivel gratuito** incluye 1000 RU/s y 25 GB sin coste, pero **solo se puede activar en una
cuenta por suscripción**. Para mantenerse dentro, el rendimiento se asigna a la base de datos
(400 RU/s compartidas) y no a cada contenedor.

```powershell
az cosmosdb create -n $COSMOS -g $RG `
  --locations regionName=$LOC failoverPriority=0 isZoneRedundant=False `
  --enable-free-tier true `
  --default-consistency-level Session

az cosmosdb sql database create -a $COSMOS -g $RG -n armario-virtual --throughput 400

az cosmosdb sql container create -a $COSMOS -g $RG -d armario-virtual -n prendas `
  --partition-key-path "/userId"
```

La creación de la cuenta tarda unos 5–10 minutos.

> Si el nivel gratuito no está disponible (ya lo usaste en otra cuenta), crea la cuenta en modo
> **serverless**: sustituye `--enable-free-tier true` por `--capabilities EnableServerless` y quita
> `--throughput 400` al crear la base de datos. Con el uso de un prototipo el coste es de céntimos.

Por portal: *Create a resource* → *Azure Cosmos DB* → *Azure Cosmos DB for NoSQL* → marca
*Apply Free Tier Discount* → después, en *Data Explorer*, crea la base de datos `armario-virtual`
(throughput compartido, 400 RU/s manual) y el contenedor `prendas` con clave de partición `/userId`.

---

## 2. Contenedor `prendas` en Blob Storage

```powershell
az storage container create --account-name $STORAGE -n prendas --public-access off --auth-mode key
```

Es privado: el navegador no accede directamente a Blob, sino que el backend sirve las imágenes
desde `GET /armario/prendas/{id}/imagen`. Por eso tampoco hace falta configurar CORS en la cuenta de
Storage.

---

## 3. Probar en local

### Opción A: claves en `Back/.env` (la más rápida)

```powershell
az cosmosdb show -n $COSMOS -g $RG --query documentEndpoint -o tsv          # → COSMOS_ENDPOINT
az cosmosdb keys list -n $COSMOS -g $RG --query primaryMasterKey -o tsv     # → COSMOS_KEY
```

Añade a `Back/.env` (ya tiene `AZURE_STORAGE_CONNECTION_STRING`):

```
COSMOS_ENDPOINT=https://tfmcosmos2026.documents.azure.com:443/
COSMOS_KEY=<clave primaria>
```

El resto de variables tienen valores por defecto (ver `Back/.env.example`). El `.env` está en
`.gitignore`: **no subas nunca las claves al repositorio**.

### Opción B: sin claves (`az login` + RBAC)

Es el mismo mecanismo que usará producción. Deja vacías `COSMOS_KEY` y
`AZURE_STORAGE_CONNECTION_STRING`, define `AZURE_STORAGE_ACCOUNT_URL` y asígnate los roles:

```powershell
$ME         = az ad signed-in-user show --query id -o tsv
$STORAGE_ID = az storage account show -n $STORAGE -g $RG --query id -o tsv
$COSMOS_ID  = az cosmosdb show -n $COSMOS -g $RG --query id -o tsv

az role assignment create --assignee $ME --role "Storage Blob Data Contributor" --scope $STORAGE_ID

# Rol de datos de Cosmos "Built-in Data Contributor" (no aparece en IAM del portal; solo por CLI)
az cosmosdb sql role assignment create -a $COSMOS -g $RG `
  --role-definition-id 00000000-0000-0000-0000-000000000002 `
  --principal-id $ME --scope $COSMOS_ID
```

Los roles tardan unos minutos en propagarse.

### Comprobación

Si el backend está bien configurado, `GET http://127.0.0.1:8000/` devuelve `"armario_configurado": true`.

---

## 4. Producción (Azure Container Apps)

El Container App ya usa una identidad administrada con el rol de **lector** de Storage para
descargar el modelo de `tfm-container/models`. Ahora también necesita **escribir** imágenes en
`prendas` y acceder a Cosmos. Los dos contenedores se mantienen separados para que la API no
pueda modificar los pesos del modelo.

```powershell
az containerapp identity show -n $APP -g $RG    # mira si es "SystemAssigned" o "UserAssigned"

# Identidad asignada por el sistema:
$PRINCIPAL = az containerapp identity show -n $APP -g $RG --query principalId -o tsv
# (Si es asignada por el usuario, usa el principalId de esa identidad y añade además la
#  variable AZURE_CLIENT_ID=<clientId> para que DefaultAzureCredential la elija.)

# Escritura SOLO sobre el contenedor `prendas`. Los modelos (`tfm-container/models`) siguen
# protegidos por el rol de lector que ya tenía la identidad (privilegio mínimo).
$PRENDAS_SCOPE = "$STORAGE_ID/blobServices/default/containers/prendas"
az role assignment create --assignee-object-id $PRINCIPAL --assignee-principal-type ServicePrincipal `
  --role "Storage Blob Data Contributor" --scope $PRENDAS_SCOPE

az cosmosdb sql role assignment create -a $COSMOS -g $RG `
  --role-definition-id 00000000-0000-0000-0000-000000000002 `
  --principal-id $PRINCIPAL --scope $COSMOS_ID
```

Variables de entorno del contenedor, **sin claves**:

```powershell
$COSMOS_ENDPOINT = az cosmosdb show -n $COSMOS -g $RG --query documentEndpoint -o tsv

az containerapp update -n $APP -g $RG --set-env-vars `
  AZURE_STORAGE_ACCOUNT_URL=https://$STORAGE.blob.core.windows.net `
  PRENDAS_BLOB_CONTAINER=prendas `
  COSMOS_ENDPOINT=$COSMOS_ENDPOINT `
  COSMOS_DATABASE=armario-virtual `
  COSMOS_CONTAINER=prendas `
  ALLOWED_ORIGINS=https://localhost,capacitor://localhost,http://localhost:5173
```

- No definas `AZURE_STORAGE_CONNECTION_STRING` ni `COSMOS_KEY` en el Container App: si existen,
  tienen prioridad sobre la identidad administrada.
- `ALLOWED_ORIGINS`: con Capacitor el origen de la app es `https://localhost` (Android) y
  `capacitor://localhost` (iOS). Añade aquí el dominio del front si lo publicas en web.
- `Back/Dockerfile` ya copia `armario.py` y `categories.py`, define `MODO_LOCAL=false` (el modelo se
  descarga de `tfm-container`) y `requirements.txt` incluye `azure-cosmos` y `azure-identity`.
  El pipeline `.github/workflows/deploy-backend.yml` despliega con cada push a `main` que toque `Back/`.

---

## 5. Verificación de extremo a extremo

1. Backend: desde `Back/`, `..\.venv\Scripts\python -m uvicorn main:app --reload` (o *Backend: FastAPI* en VS Code) → `GET /` con `armario_configurado: true`.
2. Front: `Front/.env.development.local` con `VITE_USE_MOCKS=false` y `VITE_API_BASE_URL=/api`, y luego `npm run dev`.
3. En la pestaña **Armario**, sube una foto: aparece la tarjeta con la categoría predicha.
4. Portal → Cosmos → *Data Explorer* → `armario-virtual/prendas`: está el documento.
   Portal → Storage → contenedor `prendas` → carpeta `demo/`: está la imagen.
5. Recarga la página: la prenda sigue ahí. Bórrala: desaparecen tanto el documento como el blob.
