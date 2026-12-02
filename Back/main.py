import truststore

# Usa el almacén de certificados del sistema operativo en lugar del de certifi.
# Necesario en equipos con antivirus que inspeccionan HTTPS (p. ej. Norton), cuyo
# certificado raíz está en Windows pero no en certifi. En Linux/Docker no cambia nada.
truststore.inject_into_ssl()

import io  # noqa: E402
import os  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402
import timm
import torch
from torchvision import transforms
from torchvision.transforms import InterpolationMode
from PIL import Image, UnidentifiedImageError
from fastapi import FastAPI, File, Header, HTTPException, Query, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from azure.storage.blob import BlobServiceClient

BASE_DIR = Path(__file__).resolve().parent   # carpeta Back/
REPO_DIR = BASE_DIR.parent                     # raíz del repositorio (Front/, Back/, notebook/)
load_dotenv(BASE_DIR / ".env")

from armario import (  # noqa: E402  (tras load_dotenv para que lea el .env)
    USER_ID_PATTERN,
    AlmacenamientoNoConfigurado,
    PrendaNoEncontrada,
    RepositorioPrendas,
)
from categories import NUM_CATEGORIES, category_info  # noqa: E402

app = FastAPI(
    title="Fashion Recommendation API",
    description="API para clasificación de prendas de vestir y recuperación de recomendaciones de ropa."
)

# Orígenes permitidos (frontend). En local con el proxy de Vite no hace falta CORS,
# pero sí cuando el front se sirva desde otro dominio.
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,https://localhost:5173").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

# --- 1. CARGA DEL MODELO PYTORCH ---
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# MODO_LOCAL=true  -> usa el checkpoint del notebook (desarrollo local)
# MODO_LOCAL=false -> descarga el modelo desde Azure Blob Storage (contenedor Docker / producción)
MODO_LOCAL = os.getenv("MODO_LOCAL", "true").lower() == "true"
DEFAULT_MODEL_NAME = "convnextv2_tiny.fcmae_ft_in22k_in1k"
LOCAL_CANDIDATES = [
    REPO_DIR / "notebook" / "best_convnextv2_macro_f1.pth",
]
MODEL_PATH = (
    next((p for p in LOCAL_CANDIDATES if p.exists()), LOCAL_CANDIDATES[0])
    if MODO_LOCAL
    else Path(tempfile.gettempdir()) / "best_convnext_latest.pth"
)
CONTAINER_NAME = "tfm-container"
BLOB_NAME = "models/best_convnext_latest.pth"
CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")

if not MODO_LOCAL and CONNECTION_STRING:
    try:
        blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
        blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=BLOB_NAME)
        with open(MODEL_PATH, "wb") as f:
            f.write(blob_client.download_blob().readall())
        print("✅ Modelo descargado desde Azure Blob Storage.")
    except Exception as e:
        print(f"⚠️ Error al descargar desde Azure: {e}")
elif MODO_LOCAL:
    print(f"📁 Modo local activo. Buscando modelo en: {MODEL_PATH}")

model_name = DEFAULT_MODEL_NAME
model = timm.create_model(model_name, pretrained=False, num_classes=NUM_CATEGORIES)
ckpt_img_size = 288

try:
    checkpoint = torch.load(MODEL_PATH, map_location=device, weights_only=True)
    if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
        ckpt_model_name = checkpoint.get("model_name", DEFAULT_MODEL_NAME)
        ckpt_img_size = checkpoint.get("img_size", 288)
        if ckpt_model_name != model_name:
            model_name = ckpt_model_name
            model = timm.create_model(model_name, pretrained=False, num_classes=NUM_CATEGORIES)
        state_dict = checkpoint["state_dict"]
    else:
        state_dict = checkpoint

    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()
    print(f"✅ Modelo {model_name} ({ckpt_img_size}x{ckpt_img_size}) cargado correctamente.")
except Exception as e:
    model.to(device)
    model.eval()
    print(f"⚠️ No se pudo cargar el modelo: {e}")

# Transformación alineada con la validación del modelo (288x288 por defecto o la del checkpoint)
data_cfg = timm.data.resolve_model_data_config(model)
IMG_SIZE = ckpt_img_size
MEAN = list(data_cfg["mean"])
STD = list(data_cfg["std"])

def pil_to_float_tensor(pic: Image.Image) -> torch.Tensor:
    w, h = pic.size
    tensor = torch.frombuffer(bytearray(pic.tobytes()), dtype=torch.uint8)
    return tensor.view(h, w, len(pic.getbands())).permute(2, 0, 1).float().div(255.0)


transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE), interpolation=InterpolationMode.BICUBIC),
    transforms.Lambda(pil_to_float_tensor),
    transforms.Normalize(mean=MEAN, std=STD),
])


def predict(image: Image.Image, k: int = 3) -> dict:
    """Clasifica una imagen RGB y devuelve la categoría principal y las k más probables."""
    tensor = transform(image).unsqueeze(0).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(tensor), dim=1)
        top_probs, top_indices = torch.topk(probs, k=k)

    predictions = [
        {
            **category_info(top_indices[0][i].item()),
            "confidence": round(top_probs[0][i].item() * 100, 2),
        }
        for i in range(k)
    ]
    return {"top_prediction": predictions[0], "top_3_predictions": predictions}


# --- 2. ARMARIO VIRTUAL (Blob Storage + Cosmos DB) ---
repositorio = RepositorioPrendas()

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB (el front ya reduce las fotos antes de subirlas)
DEFAULT_USER_ID = "demo"


def validar_usuario(user_id: str) -> str:
    """Hasta que haya autenticación real, el usuario llega en la cabecera X-User-Id."""
    if not USER_ID_PATTERN.fullmatch(user_id):
        raise HTTPException(status_code=400, detail="Identificador de usuario no válido.")
    return user_id


def prenda_publica(doc: dict) -> dict:
    """Documento de Cosmos -> respuesta para el frontend."""
    return {
        "id": doc["id"],
        # Ruta relativa: el front le antepone su URL base. El usuario va en la query
        # porque un <img> no puede enviar cabeceras.
        "imageUrl": f"/armario/prendas/{doc['id']}/imagen?userId={doc['userId']}",
        "createdAt": doc.get("createdAt"),
        "category": doc.get("categoryName"),
        "categoryType": doc.get("categoryType"),
        "confidence": doc.get("confidence"),
    }


async def leer_imagen(file: UploadFile) -> tuple[bytes, Image.Image]:
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo enviado no es una imagen válida.")
    data = await file.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="La imagen supera el tamaño máximo (10 MB).")
    try:
        image = Image.open(io.BytesIO(data)).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="No se pudo leer la imagen.")
    return data, image


async def en_repositorio(func, *args):
    """Ejecuta una operación del repositorio (SDK síncrono) traduciendo sus errores a HTTP."""
    try:
        return await run_in_threadpool(func, *args)
    except AlmacenamientoNoConfigurado as exc:
        raise HTTPException(status_code=503, detail=f"Almacenamiento del armario no configurado: {exc}")
    except PrendaNoEncontrada:
        raise HTTPException(status_code=404, detail="La prenda no existe.")


# --- 3. ENDPOINTS DE LA API ---

@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "Fashion API backend",
        "armario_configurado": repositorio.configured,
    }


@app.post("/predict-image/")
async def predict_image(file: UploadFile = File(...)):
    """
    Recibe una imagen (JPG/PNG), la procesa con el modelo y devuelve la categoría
    predicha con sus probabilidades. No guarda nada (útil para pruebas).
    """
    _, image = await leer_imagen(file)
    try:
        prediction = await run_in_threadpool(predict, image)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al procesar la imagen: {str(e)}")
    return {"success": True, **prediction}


@app.get("/armario/prendas")
async def listar_prendas(x_user_id: str = Header(DEFAULT_USER_ID)):
    user_id = validar_usuario(x_user_id)
    documentos = await en_repositorio(repositorio.listar, user_id)
    return [prenda_publica(d) for d in documentos]


@app.post("/armario/prendas", status_code=201)
async def crear_prenda(image: UploadFile = File(...), x_user_id: str = Header(DEFAULT_USER_ID)):
    """Clasifica la foto con el modelo y la guarda en el armario del usuario."""
    user_id = validar_usuario(x_user_id)
    if not repositorio.configured:
        # Se comprueba antes de ejecutar el modelo para no gastar inferencia en balde.
        raise HTTPException(
            status_code=503,
            detail=f"Almacenamiento del armario no configurado: {repositorio.config_error}",
        )
    data, pil_image = await leer_imagen(image)
    prediction = await run_in_threadpool(predict, pil_image)
    documento = await en_repositorio(
        repositorio.crear, user_id, data, image.content_type, prediction
    )
    return prenda_publica(documento)


@app.get("/armario/prendas/{prenda_id}/imagen")
async def imagen_prenda(prenda_id: str, user_id: str = Query(DEFAULT_USER_ID, alias="userId")):
    user_id = validar_usuario(user_id)
    data, content_type = await en_repositorio(repositorio.obtener_imagen, user_id, prenda_id)
    # El id de cada prenda es único e inmutable: el navegador puede cachear la imagen.
    return Response(
        content=data,
        media_type=content_type,
        headers={"Cache-Control": "private, max-age=86400, immutable"},
    )


@app.delete("/armario/prendas/{prenda_id}", status_code=204)
async def eliminar_prenda(prenda_id: str, x_user_id: str = Header(DEFAULT_USER_ID)):
    user_id = validar_usuario(x_user_id)
    await en_repositorio(repositorio.eliminar, user_id, prenda_id)
    return Response(status_code=204)


@app.post("/process-audio-recommendation/")
async def process_audio_recommendation(audio: UploadFile = File(...)):
    """
    Endpoint para recibir notas de audio (e.g., WEBM/MP4/WAV),
    transcribir/analizar la petición y devolver combinaciones de ropa.
    """
    if not (audio.content_type or "").startswith("audio/"):
        raise HTTPException(status_code=400, detail="El archivo enviado no es un audio válido.")

    # 1. Guardar o leer los bytes del audio
    audio_bytes = await audio.read()

    # TODO: Integrar aquí la transcripción (ej. Whisper o Gemini Audio)
    # y el motor de recomendación de combinaciones de ropa.

    return {
        "success": True,
        "message": "Audio recibido correctamente.",
        "size_bytes": len(audio_bytes),
        "recommended_outfits": []
    }
