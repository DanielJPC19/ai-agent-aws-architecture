from dotenv import load_dotenv
import os

load_dotenv()

BUCKET_NAME = os.environ["TU_BUCKET_NAME"]
REGION      = os.environ["TU_REGION"]
ACCOUNT_ID  = os.environ["TU_ACCOUNT_ID"]
LAMBDA_NAME = "ImageResizeAgent"

SIZES = {
    "thumbnail": (150, 150),
    "medium":    (768, 768),
    "large":     (1024, 1024),
}
