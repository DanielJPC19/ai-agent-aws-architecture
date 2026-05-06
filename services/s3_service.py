import boto3
from pathlib import Path
from config import BUCKET_NAME, REGION


_s3 = boto3.client("s3", region_name=REGION)


def upload_image(local_path: str | Path, s3_key: str | None = None) -> str:
    """Sube una imagen local al bucket. Retorna el s3_key usado."""
    local_path = Path(local_path)
    if s3_key is None:
        s3_key = f"original/{local_path.name}"

    suffix = local_path.suffix.lower()
    content_type = "image/png" if suffix == ".png" else "image/jpeg"

    _s3.upload_file(
        str(local_path),
        BUCKET_NAME,
        s3_key,
        ExtraArgs={"ContentType": content_type},
    )
    return s3_key


def download_image(s3_key: str, local_dir: str | Path = "images") -> Path:
    """Descarga un objeto S3 a un directorio local. Retorna la ruta local."""
    local_dir = Path(local_dir)
    local_dir.mkdir(parents=True, exist_ok=True)
    dest = local_dir / Path(s3_key).name
    _s3.download_file(BUCKET_NAME, s3_key, str(dest))
    return dest


def list_folder(prefix: str) -> list[dict]:
    """Lista los objetos de una carpeta del bucket (excluye el prefijo vacío)."""
    resp = _s3.list_objects_v2(Bucket=BUCKET_NAME, Prefix=prefix)
    return [
        {"key": o["Key"], "size_kb": round(o["Size"] / 1024, 1)}
        for o in resp.get("Contents", [])
        if o["Key"] != prefix
    ]


def list_all_processed() -> dict[str, list[dict]]:
    """Retorna un dict con todas las imágenes procesadas por carpeta."""
    return {
        folder: list_folder(f"{folder}/")
        for folder in ("original", "thumbnails", "medium", "large", "processed")
    }
