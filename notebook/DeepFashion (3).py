# -*- coding: utf-8 -*-
"""
Converted from IPYNB to PY
"""

# %% [code] Cell 1
import pandas as pd
import os
from IPython.display import display

import os
from pathlib import Path

root_folder = Path(r"C:\Users\sergi\Desktop\TFM\TFM")
images_dir = root_folder / "imagenes" / "img-001"

print("Contenido:", os.listdir(root_folder))

anno_coarse_folder_path = root_folder / "Category and Attribute Prediction Benchmark" / "Anno_coarse"
eval_folder_path = root_folder / "Category and Attribute Prediction Benchmark" / "Eval"

print("1. Cargando particiones (train/val/test)...")
df_eval = pd.read_csv(eval_folder_path / 'list_eval_partition.txt', sep=r'\s+', skiprows=2, header=None, names=['image_name', 'evaluation_status'])

print("2. Cargando categorías principales...")
df_cat = pd.read_csv(anno_coarse_folder_path / 'list_category_img.txt', sep=r'\s+', skiprows=2, header=None, names=['image_name', 'category_label'])

display(df_cat.head(10))
#display(df_eval.head(10))

# %% [code] Cell 2
df_maestro = pd.merge(df_eval, df_cat, on='image_name')

# 2. Separamos en DataFrames independientes
df_train = df_maestro[df_maestro['evaluation_status'] == 'train'].reset_index(drop=True)
df_val   = df_maestro[df_maestro['evaluation_status'] == 'val'].reset_index(drop=True)
df_test  = df_maestro[df_maestro['evaluation_status'] == 'test'].reset_index(drop=True)

print(f"Entrenamiento: {len(df_train)} imágenes")
print(f"Validación:    {len(df_val)} imágenes")
print(f"Test:          {len(df_test)} imágenes")

# %% [code] Cell 3
# --- SUBSECT DE PRUEBA RÁPIDA (Sanity Check) ---
TAMANO_MUESTREO_TRAIN = 1000
TAMANO_MUESTREO_VAL   = 200

# Tomamos una muestra aleatoria fijando la semilla (random_state) para que sea reproducible
df_train_mini = df_train.sample(n=TAMANO_MUESTREO_TRAIN, random_state=42).reset_index(drop=True)
df_val_mini   = df_val.sample(n=TAMANO_MUESTREO_VAL, random_state=42).reset_index(drop=True)

print(f"Dataset de prueba creado:")
print(f" - Train mini: {len(df_train_mini)} imágenes")
print(f" - Val mini:   {len(df_val_mini)} imágenes")

# %% [code] Cell 4
import os
import time
from concurrent.futures import ThreadPoolExecutor
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader
from torchvision import models, transforms
from PIL import Image

# --- 1. TRANSFORMACIONES (Normalización ImageNet) ---
transform_train = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

transform_val = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

# --- 2. PRECARGAR ULTRARRÁPIDO CON 16 HILOS DIRECTO A MEMORIA ---
def preload_to_tensor_dataset(df, root_dir, transform):
    print(f"Cargando {len(df)} imágenes en memoria (16 hilos)...", end=" ")
    t0 = time.time()

    def load_item(item):
        _, row = item
        img_path = os.path.join(root_dir, row['image_name'])
        image = Image.open(img_path).convert("RGB")
        if transform:
            image = transform(image)
        return image, int(row['category_label']) - 1

    items = list(df.iterrows())
    with ThreadPoolExecutor(max_workers=16) as executor:
        results = list(executor.map(load_item, items))

    images_list, labels_list = zip(*results)
    all_images = torch.stack(images_list)
    all_labels = torch.tensor(labels_list, dtype=torch.long)
    print(f"¡Listo en {time.time() - t0:.2f}s! ({round(all_images.element_size() * all_images.nelement() / 1e6, 1)} MB)")
    return TensorDataset(all_images, all_labels)

train_dataset = preload_to_tensor_dataset(df_train_mini, images_dir, transform_train)
val_dataset   = preload_to_tensor_dataset(df_val_mini, images_dir, transform_val)

train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True, num_workers=0, pin_memory=True)
val_loader   = DataLoader(val_dataset, batch_size=64, shuffle=False, num_workers=0, pin_memory=True)

print(f"DataLoaders listos. Batches de entrenamiento: {len(train_loader)} | Validación: {len(val_loader)}")

# %% [code] Cell 5
# --- CONFIGURAR DISPOSITIVO ---

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
if torch.cuda.is_available():
    torch.backends.cudnn.benchmark = True
print(f"Entrenando en: {device}")

# --- MODELO PREENTRENADO (ConvNeXt-Tiny) ---
weights = models.ConvNeXt_Tiny_Weights.DEFAULT
model = models.convnext_tiny(weights=weights)

# Reemplazamos la capa final para predecir las 50 categorías principales
num_categories = 50
in_features = model.classifier[2].in_features
model.classifier[2] = nn.Linear(in_features, num_categories)

model = model.to(device)

# --- CRITERIO Y OPTIMIZADOR ---
criterion = nn.CrossEntropyLoss()
optimizer = optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-2)

# %% [code] Cell 6
from azure.storage.blob import BlobServiceClient
import os

import os
from dotenv import load_dotenv

# Cargar las variables del archivo .env
load_dotenv()

# Cadena de conexión de tu cuenta de almacenamiento en Azure (copiada desde Azure Portal -> Access Keys)
AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = "tfm-container"
blob_service_client = BlobServiceClient.from_connection_string(AZURE_STORAGE_CONNECTION_STRING)

# %% [code] Cell 7
def upload_model_to_azure(local_file_path, blob_name):
    """Sube el binario .pth a Azure Blob Storage reutilizando el contenedor existente."""
    blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=blob_name)
    with open(local_file_path, "rb") as data:
        blob_client.upload_blob(data, overwrite=True)
    print(f"✅ Nuevo mejor modelo subido a Azure Blob Storage: {blob_name}")

# %% [code] Cell 8
scaler = torch.cuda.amp.GradScaler()

def train_one_epoch(model, dataloader, criterion, optimizer, scaler, device):
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    for images, labels in dataloader:
        images, labels = images.to(device, non_blocking=True), labels.to(device, non_blocking=True)

        optimizer.zero_grad(set_to_none=True)

        with torch.cuda.amp.autocast():
            outputs = model(images)
            loss = criterion(outputs, labels)

        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()

        running_loss += loss.item() * images.size(0)
        _, preds = torch.max(outputs, 1)
        correct += torch.sum(preds == labels.data)
        total += labels.size(0)

    epoch_loss = running_loss / total
    epoch_acc = correct.double() / total
    return epoch_loss, epoch_acc.item()


def validate(model, dataloader, criterion, device):
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for images, labels in dataloader:
            images, labels = images.to(device, non_blocking=True), labels.to(device, non_blocking=True)

            with torch.cuda.amp.autocast():
                outputs = model(images)
                loss = criterion(outputs, labels)

            running_loss += loss.item() * images.size(0)
            _, preds = torch.max(outputs, 1)
            correct += torch.sum(preds == labels.data)
            total += labels.size(0)

    val_loss = running_loss / total
    val_acc = correct.double() / total
    return val_loss, val_acc.item()

# %% [code] Cell 9
import time
import mlflow

# --- EJECUCIÓN DEL ENTRENAMIENTO CON MLFLOW Y AZURE ---



# 1. Configuración de MLflow (único experimento activo además de Default)
mlflow.set_tracking_uri("http://localhost:5000")
experiment_name = "DeepFashion_ConvNeXt"
mlflow.set_experiment(experiment_name)

# 2. Recuperar el récord histórico del experimento si existe
best_acc = 0.0
exp = mlflow.get_experiment_by_name(experiment_name)
if exp:
    df_runs = mlflow.search_runs(experiment_ids=[exp.experiment_id])
    for col in ["metrics.best_val_acc", "metrics.val_acc"]:
        if col in df_runs.columns:
            valid_accs = df_runs[col].dropna()
            if not valid_accs.empty:
                best_acc = max(best_acc, float(valid_accs.max()))

initial_best_acc = best_acc
new_record_achieved = False

print(f"🔍 Conectado a MLflow UI: http://localhost:5000 | Experimento: {experiment_name}")
print(f"🏆 'best_acc' histórico recuperado: {best_acc * 100:.2f}%\n")

num_epochs = 5
learning_rate = 1e-4
batch_size = 64
run_name = "convnext_tiny_local"

# Iniciar la sesión de seguimiento en MLflow
with mlflow.start_run(run_name=run_name):

    # 1. Registrar hiperparámetros
    mlflow.log_param("architecture", "ConvNeXt-Tiny")
    mlflow.log_param("lr", learning_rate)
    mlflow.log_param("batch_size", batch_size)
    mlflow.log_param("precision", "fp16_amp")
    mlflow.log_param("optimizer", "AdamW")
    mlflow.log_param("train_samples", len(df_train_mini))
    mlflow.log_param("val_samples", len(df_val_mini))

    print(f"Comenzando entrenamiento [{run_name}]...\n" + "-"*40)

    for epoch in range(num_epochs):
        start_time = time.time()

        train_loss, train_acc = train_one_epoch(model, train_loader, criterion, optimizer, scaler, device)
        val_loss, val_acc     = validate(model, val_loader, criterion, device)

        elapsed = time.time() - start_time

        # 2. Registrar métricas en MLflow por época
        mlflow.log_metric("train_loss", train_loss, step=epoch)
        mlflow.log_metric("train_acc", train_acc, step=epoch)
        mlflow.log_metric("val_loss", val_loss, step=epoch)
        mlflow.log_metric("val_acc", val_acc, step=epoch)

        print(f"Epoch {epoch+1}/{num_epochs} [{elapsed:.0f}s]")
        print(f"  Train Loss: {train_loss:.4f} | Train Acc: {train_acc*100:.2f}%")
        print(f"  Val Loss:   {val_loss:.4f} | Val Acc:   {val_acc*100:.2f}%")

        # 3. Guardar el mejor modelo localmente y en Azure
        if val_acc > best_acc:
            best_acc = val_acc
            new_record_achieved = True
            local_pth = 'best_convnext_categories.pth'

        print("-" * 40)

    # 4. Registrar la precisión máxima alcanzada al finalizar
    mlflow.log_metric("best_val_acc", best_acc)
    print(f"Entrenamiento finalizado. Mejor precisión en validación: {best_acc*100:.2f}%")

    # 5. Subir a Azure Blob Storage SOLO si en esta sesión se batió el récord histórico
    if new_record_achieved and os.path.exists('best_convnext_categories.pth'):
        print(f"\n¡Récord superado ({best_acc*100:.2f}%)! Subiendo a Azure Blob Storage...")
        azure_blob_versioned = f"models/convnext_acc_{best_acc*100:.2f}_final.pth"
        upload_model_to_azure('best_convnext_categories.pth', azure_blob_versioned)
        upload_model_to_azure('best_convnext_categories.pth', "models/best_convnext_latest.pth")
        print("✅ Sincronización con Azure completada.")
    else:
        print(f"\nℹEl resultado de esta sesión ({best_acc*100:.2f}%) no superó el récord histórico previo ({initial_best_acc*100:.2f}%). No se sobrescribe en Azure.")
