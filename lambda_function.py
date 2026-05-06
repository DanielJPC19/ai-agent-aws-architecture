import json
from io import BytesIO
import boto3
from PIL import Image

s3 = boto3.client("s3")

SIZES = {
    "thumbnail": (150, 150),
    "medium":    (768, 768),
    "large":     (1024, 1024),
}

FOLDER_MAP = {
    "thumbnail": "thumbnails",
    "medium":    "medium",
    "large":     "large",
}

def lambda_handler(event, context):
    if "body" in event and event["body"]:
        body = json.loads(event["body"])
    else:
        body = event

    bucket     = body["bucket"]
    image_name = body["image_name"]
    width      = int(body.get("width", 256))
    height     = int(body.get("height", 256))
    rotation   = int(body.get("rotation", 0))
    size_key   = body.get("size", None)

    if size_key and size_key in SIZES:
        width, height = SIZES[size_key]

    folder = FOLDER_MAP.get(size_key, "processed") if size_key else "processed"
    if not size_key:
        for k, v in SIZES.items():
            if (width, height) == v:
                folder = FOLDER_MAP[k]
                break

    resp = s3.get_object(Bucket=bucket, Key=image_name)
    img  = Image.open(BytesIO(resp["Body"].read()))

    if img.mode in ("RGBA", "P"):
        img = img.convert("RGBA")
        fmt, ct = "PNG", "image/png"
    else:
        img = img.convert("RGB")
        fmt, ct = "JPEG", "image/jpeg"

    img = img.resize((width, height), Image.LANCZOS)
    if rotation:
        img = img.rotate(rotation, expand=True)

    buf = BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)

    base    = image_name.split("/")[-1]
    out_key = f"{folder}/resized_{width}x{height}_rot{rotation}_{base}"

    s3.put_object(Bucket=bucket, Key=out_key, Body=buf, ContentType=ct)

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"},
        "body": json.dumps({
            "message": "Imagen procesada exitosamente",
            "output_key": out_key,
            "bucket": bucket,
            "width": width,
            "height": height,
            "rotation": rotation
        })
    }
