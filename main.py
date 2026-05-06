"""
Demo CLI del agente de redimensionado de imágenes.

Uso:
    python main.py                          # demo con imagen generada
    python main.py images/mi_foto.jpg       # imagen local propia
    python main.py images/mi_foto.jpg --all # genera los 3 tamaños
"""

import sys
import argparse
from pathlib import Path

from PIL import Image, ImageDraw
from agent.image_agent import ImageAgent
from config import BUCKET_NAME, REGION, LAMBDA_NAME


def generate_test_image(path: Path = Path("images/demo.jpg")) -> Path:
    """Genera una imagen de prueba 1280x1280 si no existe ninguna en images/."""
    path.parent.mkdir(exist_ok=True)
    img = Image.new("RGB", (1280, 1280), color=(70, 130, 180))
    draw = ImageDraw.Draw(img)
    draw.ellipse([300, 300, 980, 980], fill=(255, 200, 0), outline=(200, 100, 0), width=8)
    draw.rectangle([100, 100, 1180, 1180], outline=(255, 255, 255), width=6)
    img.save(path, format="JPEG", quality=90)
    print(f"Imagen de prueba generada: {path}")
    return path


def main():
    parser = argparse.ArgumentParser(description="Image Resize Agent")
    parser.add_argument("image", nargs="?", help="Ruta a imagen local (opcional)")
    parser.add_argument("--all", action="store_true", help="Generar los 3 presets de tamaño")
    parser.add_argument("--size", choices=["thumbnail", "medium", "large"],
                        default="thumbnail", help="Preset de tamaño (default: thumbnail)")
    parser.add_argument("--rotation", type=int, default=0,
                        help="Grados de rotación (default: 0)")
    parser.add_argument("--download", action="store_true",
                        help="Descargar imagen procesada a images/")
    parser.add_argument("--status", action="store_true",
                        help="Mostrar estado del bucket S3")
    args = parser.parse_args()

    print(f"\n{'='*55}")
    print(f"  Image Resize Agent")
    print(f"  Bucket : {BUCKET_NAME}  |  Region: {REGION}")
    print(f"  Lambda : {LAMBDA_NAME}")
    print(f"{'='*55}\n")

    agent = ImageAgent()

    if args.status:
        agent.status()
        return

    # Imagen a procesar
    if args.image:
        image_path = Path(args.image)
    else:
        image_path = generate_test_image()

    if args.all:
        results = agent.process_all_sizes(
            image_path, rotation=args.rotation, download=args.download
        )
        print("\nResultados:")
        for preset, r in results.items():
            print(f"  {preset:10s} → {r['output_key']}")
    else:
        result = agent.process(
            image_path,
            size=args.size,
            rotation=args.rotation,
            download=args.download,
        )
        print(f"\nResultado:")
        print(f"  output_key : {result['output_key']}")
        print(f"  dimensiones: {result['width']}x{result['height']} px")
        print(f"  rotación   : {result['rotation']}°")
        if "local_path" in result:
            print(f"  local      : {result['local_path']}")

    print()
    agent.status()


if __name__ == "__main__":
    main()
