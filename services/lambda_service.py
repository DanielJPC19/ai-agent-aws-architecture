import boto3
import json
from config import LAMBDA_NAME, REGION, BUCKET_NAME, SIZES


_lambda = boto3.client("lambda", region_name=REGION)


def resize_image(
    image_name: str,
    *,
    size: str | None = None,
    width: int = 256,
    height: int = 256,
    rotation: int = 0,
    bucket: str = BUCKET_NAME,
) -> dict:
    """
    Invoca ImageResizeAgent para redimensionar una imagen en S3.

    Parámetros:
        image_name  — s3_key de la imagen origen (ej. 'original/foto.jpg')
        size        — preset: 'thumbnail' | 'medium' | 'large'  (ignora width/height)
        width/height — dimensiones custom si no se usa size
        rotation    — grados de rotación (0, 90, 180, 270)
        bucket      — bucket S3 (usa el configurado por defecto)

    Retorna el dict con: message, output_key, bucket, width, height, rotation
    """
    if size and size not in SIZES:
        raise ValueError(f"size debe ser uno de {list(SIZES.keys())}")

    payload: dict = {"bucket": bucket, "image_name": image_name, "rotation": rotation}
    if size:
        payload["size"] = size
    else:
        payload["width"] = width
        payload["height"] = height

    response = _lambda.invoke(
        FunctionName=LAMBDA_NAME,
        InvocationType="RequestResponse",
        Payload=json.dumps(payload).encode(),
    )

    if response.get("FunctionError"):
        raw = response["Payload"].read().decode()
        raise RuntimeError(f"Lambda error: {raw}")

    outer = json.loads(response["Payload"].read().decode())

    if outer.get("statusCode") != 200:
        raise RuntimeError(f"Lambda devolvió statusCode {outer.get('statusCode')}: {outer}")

    return json.loads(outer["body"])


def resize_all_sizes(image_name: str, rotation: int = 0) -> dict[str, dict]:
    """Genera los tres presets (thumbnail, medium, large) de una imagen."""
    return {
        preset: resize_image(image_name, size=preset, rotation=rotation)
        for preset in SIZES
    }
