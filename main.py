import io
import os
from pathlib import Path
import timm
import torch
from torchvision import transforms
from torchvision.transforms import InterpolationMode
from PIL import Image
from fastapi import FastAPI, File, UploadFile, HTTPException
from dotenv import load_dotenv
from azure.storage.blob import BlobServiceClient

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = FastAPI(
    title="Fashion Recommendation API",
    description="API para clasificación de prendas de vestir y recuperación de recomendaciones de ropa."
)

# --- 1. CARGA DEL MODELO PYTORCH ---
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

MODO_LOCAL = True  # Cambia a False para descargar el modelo desde Azure Blob Storage
DEFAULT_MODEL_NAME = "convnextv2_tiny.fcmae_ft_in22k_in1k"
NUM_CATEGORIES = 50
LOCAL_CANDIDATES = [
    BASE_DIR / "notebook" / "best_convnextv2_macro_f1.pth",
]
MODEL_PATH = next((p for p in LOCAL_CANDIDATES if p.exists()), LOCAL_CANDIDATES[0])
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

# Mapeo de categorías (Ajusta según tu df_cat)
CATEGORY_NAMES = {
    0: "Anorak", 1: "Blazer", 2: "Blouse", 3: "Bomber", 4: "Button-Down",
    # Add remaining category mappings here...
}


# --- 2. ENDPOINTS DE LA API ---

@app.get("/")
def health_check():
    return {"status": "ok", "service": "Fashion API backend"}


@app.post("/predict-image/")
async def predict_image(file: UploadFile = File(...)):
    """
    Recibe una imagen (JPG/PNG), la procesa con ConvNeXt-Tiny
    y devuelve la categoría predicha con sus probabilidades.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo enviado no es una imagen válida.")

    try:
        # Leer la imagen enviada
        image_bytes = await file.read()
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        
        # Preprocesar
        tensor = transform(image).unsqueeze(0).to(device)
        
        # Inferencia
        with torch.no_grad():
            outputs = model(tensor)
            probs = torch.softmax(outputs, dim=1)
            top_probs, top_indices = torch.topk(probs, k=3)
            
        # Formatear respuesta
        predictions = []
        for i in range(3):
            idx = top_indices[0][i].item()
            predictions.append({
                "category_id": idx,
                "confidence": round(top_probs[0][i].item() * 100, 2)
            })
            
        return {
            "success": True,
            "top_prediction": predictions[0],
            "top_3_predictions": predictions
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al procesar la imagen: {str(e)}")


@app.post("/process-audio-recommendation/")
async def process_audio_recommendation(file: UploadFile = File(...)):
    """
    Endpoint para recibir notas de audio (e.g., MP3/WAV/M4A),
    transcribir/analizar la petición y devolver combinaciones de ropa.
    """
    if not file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="El archivo enviado no es un audio válido.")
    
    # 1. Guardar o leer los bytes del audio
    audio_bytes = await file.read()
    
    # TODO: Integrar aquí la transcripción (ej. Whisper o Gemini Audio) 
    # y el motor de recomendación de combinaciones de ropa.
    
    return {
        "success": True,
        "message": "Audio recibido correctamente.",
        "recommended_outfits": []
    }