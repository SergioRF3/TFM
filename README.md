# TFM
Desarrollo de aplicación multimodal de aprendizaje profundo como prótesis cognitiva para la asistencia autónoma de vestimenta en personas con discapacidad intelectual

## Estructura del repositorio

| Carpeta | Contenido |
| --- | --- |
| `Front/` | App móvil (Vue 3 + Vite + Capacitor). Ver `Front/README.md`. |
| `Back/` | API REST (FastAPI): clasificación de prendas, armario virtual (Blob + Cosmos DB) y recomendación por voz. Ver `Back/docs/AZURE_SETUP.md`. |
| `notebook/` | Entrenamiento del clasificador ConvNeXtV2-Tiny sobre DeepFashion (MLflow, checkpoints). |
| `.github/workflows/` | `deploy-backend.yml` (Docker → ACR → Container Apps) y `deploy-frontend.yml` (Azure Static Web Apps, preparado). |

Los datos de DeepFashion (`imagenes/`, `Category and Attribute Prediction Benchmark/`) y los pesos `.pth` no se versionan.

## Ejecución en local

Desde VS Code (*Run and Debug*): **Backend + Frontend**, o **Depurar todo** para tener puntos de interrupción en back y front.

Desde la terminal:

```powershell
# Backend (desde Back/)
$env:PYTHONIOENCODING="utf-8"; ..\.venv\Scripts\python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000

# Frontend (desde Front/)
npm run dev
```
