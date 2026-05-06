import os
from dotenv import load_dotenv

load_dotenv()

_REQUIRED = {
    "GOOGLE_API_KEY": "Clave de API de Google (aistudio.google.com)",
    "AWS_REGION":     "Región de AWS (ej: us-east-1)",
    "S3_BUCKET":      "Nombre del bucket S3",
    "LAMBDA_NAME":    "Nombre de la función Lambda",
}

missing = [f"  {k} — {desc}" for k, desc in _REQUIRED.items() if not os.getenv(k)]
if missing:
    raise EnvironmentError(
        "Faltan variables de entorno requeridas en .env:\n" + "\n".join(missing)
    )

GOOGLE_API_KEY = os.environ["GOOGLE_API_KEY"]
AWS_REGION     = os.environ["AWS_REGION"]
S3_BUCKET      = os.environ["S3_BUCKET"]
LAMBDA_NAME    = os.environ["LAMBDA_NAME"]

SIZES = {
    "thumbnail": (150, 150),
    "medium":    (768, 768),
    "large":     (1024, 1024),
}
