"""
ImageAgent — orquesta el pipeline completo:
  1. Sube imagen local a S3 (original/)
  2. Invoca Lambda para redimensionar
  3. Descarga resultado opcionalmente
  4. Lista el estado del bucket
"""

from pathlib import Path
from services.s3_service import upload_image, download_image, list_all_processed
from services.lambda_service import resize_image, resize_all_sizes
from config import BUCKET_NAME, SIZES


class ImageAgent:

    def process(
        self,
        local_path: str | Path,
        *,
        size: str | None = "thumbnail",
        width: int = 256,
        height: int = 256,
        rotation: int = 0,
        download: bool = False,
    ) -> dict:
        """
        Pipeline completo: upload → resize → (download opcional).

        Retorna el resultado de la Lambda con campo extra 'local_path' si download=True.
        """
        local_path = Path(local_path)
        if not local_path.exists():
            raise FileNotFoundError(f"No existe la imagen local: {local_path}")

        print(f"[1/3] Subiendo '{local_path.name}' a s3://{BUCKET_NAME}/original/ ...")
        s3_key = upload_image(local_path)
        print(f"      Subida como: {s3_key}")

        print(f"[2/3] Invocando Lambda ({size or f'{width}x{height}'}, rot={rotation}°) ...")
        result = resize_image(
            s3_key,
            size=size,
            width=width,
            height=height,
            rotation=rotation,
        )
        print(f"      Imagen procesada: {result['output_key']}")

        if download:
            print(f"[3/3] Descargando resultado a images/ ...")
            dest = download_image(result["output_key"])
            result["local_path"] = str(dest)
            print(f"      Guardado en: {dest}")
        else:
            print(f"[3/3] Descarga omitida (download=False).")

        return result

    def process_all_sizes(
        self,
        local_path: str | Path,
        rotation: int = 0,
        download: bool = False,
    ) -> dict[str, dict]:
        """Genera thumbnail, medium y large de una imagen local."""
        local_path = Path(local_path)
        if not local_path.exists():
            raise FileNotFoundError(f"No existe la imagen local: {local_path}")

        print(f"Subiendo '{local_path.name}' ...")
        s3_key = upload_image(local_path)

        print(f"Generando {list(SIZES.keys())} (rot={rotation}°) ...")
        results = resize_all_sizes(s3_key, rotation=rotation)

        if download:
            for preset, res in results.items():
                dest = download_image(res["output_key"])
                results[preset]["local_path"] = str(dest)
                print(f"  {preset} → {dest}")

        return results

    def status(self) -> None:
        """Imprime el estado actual de todas las carpetas del bucket."""
        print(f"\nEstado de s3://{BUCKET_NAME}/")
        print("=" * 50)
        all_items = list_all_processed()
        for folder, items in all_items.items():
            print(f"\n  {folder}/ ({len(items)} objeto{'s' if len(items) != 1 else ''})")
            for item in items:
                print(f"    {item['key']}  ({item['size_kb']} KB)")
        print()
