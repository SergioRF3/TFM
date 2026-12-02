"""
Persistencia del armario virtual.

- Imágenes de las prendas -> Azure Blob Storage (contenedor privado, por defecto `prendas`).
- Metadatos y predicción del modelo -> Azure Cosmos DB for NoSQL
  (base de datos `armario-virtual`, contenedor `prendas`, clave de partición `/userId`).

Autenticación:
- Si hay cadena de conexión / clave en el entorno se usan (cómodo en desarrollo local).
- Si no, se usa DefaultAzureCredential: identidad administrada en Azure Container Apps
  o la sesión de `az login` en local.

Si falta configuración el repositorio no lanza error al arrancar: `configured` queda a
False y la API responde 503, de modo que el resto del backend sigue funcionando.
"""

import os
import re
import uuid
from datetime import datetime, timezone

from azure.core.exceptions import ResourceNotFoundError

USER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/heic": "heic",
    "image/heif": "heif",
}


class AlmacenamientoNoConfigurado(RuntimeError):
    """Faltan variables de entorno de Blob Storage o Cosmos DB."""


class PrendaNoEncontrada(LookupError):
    """La prenda no existe (o no pertenece al usuario)."""


class RepositorioPrendas:
    def __init__(self) -> None:
        self.blob_container_name = os.getenv("PRENDAS_BLOB_CONTAINER", "prendas")
        self.cosmos_database_name = os.getenv("COSMOS_DATABASE", "armario-virtual")
        self.cosmos_container_name = os.getenv("COSMOS_CONTAINER", "prendas")

        self._blob_container = None
        self._cosmos_container = None
        self.config_error: str | None = None

        try:
            self._blob_container = self._crear_cliente_blob()
            self._cosmos_container = self._crear_cliente_cosmos()
        except AlmacenamientoNoConfigurado as exc:
            self.config_error = str(exc)
            print(f"⚠️ Armario sin almacenamiento: {exc}")
        except Exception as exc:
            # El cliente de Cosmos se conecta al crearse: un fallo de red, TLS o credenciales
            # no debe impedir que arranque el resto de la API (responderá 503).
            self._blob_container = self._cosmos_container = None
            self.config_error = f"no se pudo conectar ({type(exc).__name__}: {exc})"
            print(f"⚠️ Armario sin almacenamiento: {self.config_error}")
        else:
            print(
                f"✅ Armario conectado: Blob '{self.blob_container_name}' + "
                f"Cosmos '{self.cosmos_database_name}/{self.cosmos_container_name}'"
            )

    # --- Inicialización de clientes -------------------------------------------------

    @staticmethod
    def _credencial_azure():
        from azure.identity import DefaultAzureCredential

        return DefaultAzureCredential()

    def _crear_cliente_blob(self):
        from azure.storage.blob import BlobServiceClient

        connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        account_url = os.getenv("AZURE_STORAGE_ACCOUNT_URL")
        if connection_string:
            service = BlobServiceClient.from_connection_string(connection_string)
        elif account_url:
            service = BlobServiceClient(account_url, credential=self._credencial_azure())
        else:
            raise AlmacenamientoNoConfigurado(
                "define AZURE_STORAGE_CONNECTION_STRING o AZURE_STORAGE_ACCOUNT_URL"
            )
        return service.get_container_client(self.blob_container_name)

    def _crear_cliente_cosmos(self):
        from azure.cosmos import CosmosClient

        endpoint = os.getenv("COSMOS_ENDPOINT")
        if not endpoint:
            raise AlmacenamientoNoConfigurado("define COSMOS_ENDPOINT")
        credential = os.getenv("COSMOS_KEY") or self._credencial_azure()
        client = CosmosClient(endpoint, credential=credential)
        return client.get_database_client(self.cosmos_database_name).get_container_client(
            self.cosmos_container_name
        )

    # --- API pública ----------------------------------------------------------------

    @property
    def configured(self) -> bool:
        return self._blob_container is not None and self._cosmos_container is not None

    def _exigir_configuracion(self) -> None:
        if not self.configured:
            raise AlmacenamientoNoConfigurado(self.config_error or "almacenamiento no configurado")

    def listar(self, user_id: str) -> list[dict]:
        self._exigir_configuracion()
        items = self._cosmos_container.query_items(
            query="SELECT * FROM c WHERE c.userId = @userId ORDER BY c.createdAt DESC",
            parameters=[{"name": "@userId", "value": user_id}],
            partition_key=user_id,
        )
        return list(items)

    def crear(self, user_id: str, image_bytes: bytes, content_type: str, prediccion: dict) -> dict:
        """Sube la imagen a Blob y guarda el documento en Cosmos. Devuelve el documento."""
        self._exigir_configuracion()
        from azure.storage.blob import ContentSettings

        prenda_id = str(uuid.uuid4())
        extension = _EXTENSIONS.get(content_type, "jpg")
        blob_name = f"{user_id}/{prenda_id}.{extension}"

        self._blob_container.upload_blob(
            name=blob_name,
            data=image_bytes,
            overwrite=False,
            content_settings=ContentSettings(content_type=content_type),
        )

        top = prediccion["top_prediction"]
        documento = {
            "id": prenda_id,
            "userId": user_id,
            "blobName": blob_name,
            "contentType": content_type,
            "categoryId": top["category_id"],
            "categoryName": top["category_name"],
            "categoryType": top["category_type"],
            "confidence": top["confidence"],
            "top3": prediccion["top_3_predictions"],
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
        try:
            self._cosmos_container.create_item(documento)
        except Exception:
            # Si falla Cosmos, no dejamos una imagen huérfana en Blob.
            self._blob_container.delete_blob(blob_name, delete_snapshots="include")
            raise
        return documento

    def _leer(self, user_id: str, prenda_id: str) -> dict:
        try:
            return self._cosmos_container.read_item(item=prenda_id, partition_key=user_id)
        except ResourceNotFoundError as exc:
            raise PrendaNoEncontrada(prenda_id) from exc

    def obtener_imagen(self, user_id: str, prenda_id: str) -> tuple[bytes, str]:
        self._exigir_configuracion()
        documento = self._leer(user_id, prenda_id)
        try:
            data = self._blob_container.download_blob(documento["blobName"]).readall()
        except ResourceNotFoundError as exc:
            raise PrendaNoEncontrada(prenda_id) from exc
        return data, documento.get("contentType", "image/jpeg")

    def eliminar(self, user_id: str, prenda_id: str) -> None:
        self._exigir_configuracion()
        documento = self._leer(user_id, prenda_id)
        try:
            self._blob_container.delete_blob(documento["blobName"], delete_snapshots="include")
        except ResourceNotFoundError:
            pass  # La imagen ya no estaba; se borra igualmente el documento.
        self._cosmos_container.delete_item(item=prenda_id, partition_key=user_id)
