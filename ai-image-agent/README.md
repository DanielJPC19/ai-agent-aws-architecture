# Image Resize Agent — LangGraph + Gemini + AWS Lambda

Agente de IA en lenguaje natural que redimensiona y rota imágenes almacenadas en AWS S3, usando Gemini 2.0 Flash como LLM y LangGraph (LangChain ≥1.x) como framework de agente.

## Arquitectura

```
Usuario (texto natural)
        │
        ▼
  agent.py  ←── Gemini 1.5 Flash (LangChain ReAct)
        │
        ▼
  tools.py  ←── resize_rotate_image (Tool)
        │
        ▼
  boto3.lambda.invoke()
        │
        ▼
  AWS Lambda: ImageResizeAgent (python3.12 + Pillow)
        │
        ▼
  AWS S3: ai-image-lab-daniel/
          ├── original/       ← imágenes fuente
          ├── thumbnails/     ← 150×150 px
          ├── medium/         ← 768×768 px
          ├── large/          ← 1024×1024 px
          └── processed/      ← dimensiones custom
```

> **Nota:** El proyecto usa invocación directa de Lambda via boto3 (sin API Gateway),
> ya que el rol `voclabs` del sandbox AWS Academy no tiene permisos `apigateway:*`.

## Instalación

```bash
cd ai-image-agent/

# Crear entorno virtual
python3 -m venv .venv && source .venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

## Configuración

Edita `.env` con tus valores:

```env
GOOGLE_API_KEY=tu_clave_de_aistudio.google.com
AWS_REGION=us-east-1
S3_BUCKET=ai-image-lab-daniel
LAMBDA_NAME=ImageResizeAgent
```

Las credenciales de AWS se toman del entorno (`~/.aws/credentials` o variables de entorno).

## Uso

```bash
python agent.py
```

### Ejemplos de prompts

| Prompt | Resultado |
|--------|-----------|
| `Redimensiona original/foto1.jpg a thumbnail y rótala 90°` | thumbnails/resized_150x150_rot90_foto1.jpg |
| `Reduce original/foto1.jpg a 768x768 sin rotación` | medium/resized_768x768_rot0_foto1.jpg |
| `Versión large de original/foto1.jpg rotada 180°` | large/resized_1024x1024_rot180_foto1.jpg |
| `Redimensiona original/foto1.jpg a 512x512 píxeles` | processed/resized_512x512_rot0_foto1.jpg |

### Uso programático

```python
from agent import run

respuesta = run("Redimensiona original/foto1.jpg a tamaño medium")
print(respuesta)
```

## Tamaños disponibles

| Preset | Dimensiones |
|--------|-------------|
| `thumbnail` | 150 × 150 px |
| `medium` | 768 × 768 px |
| `large` | 1024 × 1024 px |

Para dimensiones custom usa: `width` y `height` en píxeles.

## Estructura del proyecto

```
ai-image-agent/
├── .env            # Variables de entorno (no commitear)
├── config.py       # Carga y valida variables
├── tools.py        # Herramienta LangChain → Lambda boto3
├── agent.py        # Agente ReAct + modo interactivo
├── requirements.txt
└── README.md
```

## Errores comunes y soluciones

| Error | Causa | Solución |
|-------|-------|----------|
| `EnvironmentError: Faltan variables` | `.env` incompleto | Verificar que existen las 4 variables |
| `NoCredentialsError` | AWS sin configurar | Ejecutar `aws configure` o pegar credenciales del sandbox |
| `ResourceNotFoundException` | Lambda no existe | Verificar que `ImageResizeAgent` está desplegada en us-east-1 |
| `Lambda reportó error: ...` | Imagen no existe en S3 | Subir la imagen a `original/` antes de procesar |
| `OutputParserException` | Gemini generó formato incorrecto | El `handle_parsing_errors` reintenta automáticamente |
| `google.api_core.exceptions.InvalidArgument` | API key inválida | Verificar `GOOGLE_API_KEY` en aistudio.google.com |
