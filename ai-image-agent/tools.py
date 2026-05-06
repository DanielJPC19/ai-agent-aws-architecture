"""
Herramienta LangChain que invoca la Lambda ImageResizeAgent via boto3.
Con LangGraph/LangChain >=1.x usa @tool con parámetros tipados (function calling nativo).
"""

import json
import boto3
from langchain_core.tools import tool
from config import LAMBDA_NAME, AWS_REGION, S3_BUCKET

_lambda_client = boto3.client("lambda", region_name=AWS_REGION)


@tool
def resize_rotate_image(
    image_name: str,
    rotation: int = 0,
    size: str | None = None,
    width: int | None = None,
    height: int | None = None,
) -> str:
    """
    Redimensiona y/o rota una imagen almacenada en AWS S3.

    Parámetros:
        image_name : Ruta de la imagen en S3, ej: "original/foto1.jpg"
        rotation   : Grados de rotación — 0, 90, 180 ó 270 (default: 0)
        size       : Preset de tamaño: "thumbnail" (150x150), "medium" (768x768),
                     "large" (1024x1024). Si se indica, ignora width/height.
        width      : Ancho en píxeles para dimensiones personalizadas.
        height     : Alto en píxeles para dimensiones personalizadas.

    Debes indicar 'size' O ambos 'width' y 'height'.
    """
    payload: dict = {
        "bucket": S3_BUCKET,
        "image_name": image_name,
        "rotation": rotation,
    }

    if size:
        payload["size"] = size
    elif width is not None and height is not None:
        payload["width"] = width
        payload["height"] = height
    else:
        return (
            "ERROR: debes indicar 'size' (thumbnail/medium/large) "
            "o ambos 'width' y 'height'."
        )

    try:
        response = _lambda_client.invoke(
            FunctionName=LAMBDA_NAME,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode(),
        )
    except Exception as e:
        return f"ERROR al conectar con Lambda: {type(e).__name__}: {e}"

    if response.get("FunctionError"):
        raw = response["Payload"].read().decode()
        return f"ERROR en Lambda: {raw}"

    outer = json.loads(response["Payload"].read().decode())
    if outer.get("statusCode") != 200:
        return f"Lambda devolvió statusCode {outer.get('statusCode')}: {outer}"

    result = json.loads(outer["body"])
    out_key = result["output_key"]
    w, h    = result["width"], result["height"]
    rot     = result["rotation"]
    bucket  = result["bucket"]

    return (
        f"Imagen procesada exitosamente.\n"
        f"  Dimensiones : {w}×{h} px\n"
        f"  Rotación    : {rot}°\n"
        f"  Guardada en : s3://{bucket}/{out_key}\n"
        f"  URL HTTPS   : https://{bucket}.s3.amazonaws.com/{out_key}"
    )
