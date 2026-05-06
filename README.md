# Agente de IA para Redimensionado de Imágenes en AWS

Reto universitario de arquitectura cloud que combina **AWS Lambda**, **S3**, **LangGraph** y **Gemini** para construir un agente de inteligencia artificial capaz de redimensionar y rotar imágenes usando lenguaje natural en español.

---

## Tabla de contenidos

1. [Descripción general](#1-descripción-general)
2. [Arquitectura del sistema](#2-arquitectura-del-sistema)
3. [Estructura del proyecto](#3-estructura-del-proyecto)
4. [Infraestructura AWS desplegada](#4-infraestructura-aws-desplegada)
5. [Módulo 1 — SDK directo (`main.py`)](#5-módulo-1--sdk-directo-mainpy)
6. [Módulo 2 — Agente de IA (`ai-image-agent/`)](#6-módulo-2--agente-de-ia-ai-image-agent)
7. [Instalación y configuración](#7-instalación-y-configuración)
8. [Cómo ejecutar el proyecto](#8-cómo-ejecutar-el-proyecto)
9. [Prompts de ejemplo y resultados](#9-prompts-de-ejemplo-y-resultados)
10. [Decisiones técnicas y problemas resueltos](#10-decisiones-técnicas-y-problemas-resueltos)
11. [Referencia rápida de comandos](#11-referencia-rápida-de-comandos)

---

## 1. Descripción general

El proyecto implementa dos formas de procesar imágenes almacenadas en AWS S3:

| Módulo | Interfaz | Uso |
|--------|----------|-----|
| `main.py` + `services/` | CLI con flags | Programático / scripts |
| `ai-image-agent/agent.py` | Lenguaje natural (IA) | Interactivo / conversacional |

Ambos módulos invocan la misma **función Lambda** (`ImageResizeAgent`) que procesa las imágenes con Pillow y las guarda de vuelta en S3.

### Capacidades del agente

- Interpretar instrucciones en español sin formato específico
- Elegir automáticamente el tamaño adecuado (`thumbnail`, `medium`, `large`)
- Extraer dimensiones exactas de texto (`"512x512 píxeles"`)
- Extraer grados de rotación del texto (`"rotada 90 grados"`)
- Confirmar que la imagen procesada existe en S3
- Mostrar el razonamiento paso a paso (Thought → Action → Observation)

---

## 2. Arquitectura del sistema

```
┌─────────────────────────────────────────────────────────────────┐
│                        USUARIO                                  │
│              (prompt en español / comando CLI)                  │
└───────────────────────┬─────────────────────────────────────────┘
                        │
          ┌─────────────▼──────────────┐
          │       MÓDULO IA            │      ┌──────────────────┐
          │  ai-image-agent/agent.py   │      │  MÓDULO SDK      │
          │                            │      │  main.py         │
          │  ┌──────────────────────┐  │      │  services/       │
          │  │  Gemini 2.5 Flash    │  │      └────────┬─────────┘
          │  │  (LangGraph ReAct)   │  │               │
          │  └──────────┬───────────┘  │               │
          │             │ function     │               │
          │             │ calling      │               │
          │  ┌──────────▼───────────┐  │               │
          │  │  resize_rotate_image │  │               │
          │  │  (LangChain @tool)   │  │               │
          └──┴──────────┬───────────┴──┘               │
                        │ boto3.invoke()                │ boto3.invoke()
                        └──────────────┬────────────────┘
                                       │
               ┌───────────────────────▼────────────────────────┐
               │            AWS Lambda                          │
               │         ImageResizeAgent                       │
               │         Python 3.12 + Pillow                  │
               │   Layer: Klayers-p312-Pillow:9                 │
               │   Rol: lambda-run-role                         │
               └───────────────────────┬────────────────────────┘
                                       │ s3:GetObject / s3:PutObject
               ┌───────────────────────▼────────────────────────┐
               │          AWS S3 — ai-image-lab-daniel          │
               │                                                │
               │  original/    ← imágenes fuente (entrada)     │
               │  thumbnails/  ← 150 × 150 px                  │
               │  medium/      ← 768 × 768 px                  │
               │  large/       ← 1024 × 1024 px                │
               │  processed/   ← dimensiones personalizadas     │
               └────────────────────────────────────────────────┘
```

### Flujo detallado del agente de IA

```
Usuario escribe: "Redimensiona original/foto1.jpg a thumbnail y rótala 90°"
        │
        ▼
[LangGraph] HumanMessage → Gemini 2.5 Flash
        │
        │  Gemini analiza el prompt y decide llamar la herramienta
        ▼
[AIMessage] tool_call: resize_rotate_image(
              image_name="original/foto1.jpg",
              size="thumbnail",
              rotation=90
            )
        │
        ▼
[tools.py] boto3.client("lambda").invoke(
              FunctionName="ImageResizeAgent",
              Payload={"bucket": "...", "image_name": "...", "size": "thumbnail", ...}
           )
        │
        ▼
[Lambda] Descarga imagen de S3 → Pillow.resize(150,150) → rotate(90) → guarda en S3
        │
        ▼
[ToolMessage] "Imagen procesada. Guardada en s3://.../thumbnails/resized_150x150_rot90_foto1.jpg"
        │
        ▼
[AIMessage] Gemini genera respuesta final en español con la ruta S3
        │
        ▼
Usuario ve: confirmación + ruta S3 + verificación boto3 del objeto
```

---

## 3. Estructura del proyecto

```
solution_architect/
│
├── README.md                        ← este archivo
├── .env                             ← variables de entorno (raíz)
├── requirements.txt                 ← dependencias del SDK directo
├── config.py                        ← carga .env para módulo SDK
├── main.py                          ← CLI del módulo SDK
│
├── services/                        ← capa de servicios AWS
│   ├── s3_service.py                ← upload, download, list S3
│   └── lambda_service.py            ← invoke Lambda
│
├── agent/                           ← orquestador SDK
│   └── image_agent.py               ← pipeline upload→resize→download
│
├── images/                          ← imágenes locales
│   ├── demo.jpg                     ← generada automáticamente (1280×1280)
│   └── resized_150x150_rot0_demo.jpg← resultado de ejemplo
│
└── ai-image-agent/                  ← módulo del agente de IA
    ├── .env                         ← variables del agente
    ├── requirements.txt             ← dependencias LangChain + Gemini
    ├── config.py                    ← carga y valida variables
    ├── tools.py                     ← herramienta @tool → boto3 → Lambda
    ├── agent.py                     ← LangGraph ReAct + modo interactivo
    └── README.md                    ← documentación del submódulo
```

---

## 4. Infraestructura AWS desplegada

Todos los recursos están en `us-east-1` bajo la cuenta `450472459730` del sandbox de AWS Academy.

### Bucket S3 — `ai-image-lab-daniel`

| Carpeta | Propósito | Contenido actual |
|---------|-----------|-----------------|
| `original/` | Imágenes fuente (entrada) | `foto1.jpg`, `test_image.jpg`, `demo.jpg` |
| `thumbnails/` | Miniaturas 150×150 px | Imágenes procesadas |
| `medium/` | Tamaño medio 768×768 px | Imágenes procesadas |
| `large/` | Tamaño grande 1024×1024 px | Imágenes procesadas |
| `processed/` | Dimensiones personalizadas | Imágenes con width/height custom |

### Función Lambda — `ImageResizeAgent`

| Parámetro | Valor |
|-----------|-------|
| Runtime | Python 3.12 |
| Memoria | 256 MB |
| Timeout | 30 segundos |
| Layer Pillow | `arn:aws:lambda:us-east-1:770693421928:layer:Klayers-p312-Pillow:9` |
| Rol de ejecución | `lambda-run-role` (s3:GetObject + s3:PutObject + logs:*) |

**Parámetros que acepta la Lambda:**

```json
{
  "bucket":     "ai-image-lab-daniel",
  "image_name": "original/foto1.jpg",
  "size":       "thumbnail",
  "rotation":   90
}
```

O con dimensiones personalizadas:

```json
{
  "bucket":     "ai-image-lab-daniel",
  "image_name": "original/foto1.jpg",
  "width":      512,
  "height":     512,
  "rotation":   0
}
```

**Mapeo de carpetas en S3:**

| `size` | Dimensiones | Carpeta destino |
|--------|-------------|-----------------|
| `thumbnail` | 150 × 150 px | `thumbnails/` |
| `medium` | 768 × 768 px | `medium/` |
| `large` | 1024 × 1024 px | `large/` |
| *(custom width/height)* | Lo que se pida | `processed/` |

> **Nota sobre API Gateway:** El sandbox de AWS Academy (rol `voclabs`) no tiene permisos `apigateway:POST` para crear APIs REST. La Lambda se invoca directamente con `boto3.client("lambda").invoke()`, lo que es equivalente en funcionalidad.

---

## 5. Módulo 1 — SDK directo (`main.py`)

Interfaz CLI que usa boto3 directamente para subir imágenes locales, invocar la Lambda y opcionalmente descargar el resultado.

### Archivos clave

**`services/s3_service.py`** — operaciones S3:
- `upload_image(local_path, s3_key)` — sube una imagen local a `original/`
- `download_image(s3_key, local_dir)` — descarga una imagen procesada
- `list_folder(prefix)` — lista objetos en una carpeta del bucket
- `list_all_processed()` — estado completo de todas las carpetas

**`services/lambda_service.py`** — invocación Lambda:
- `resize_image(image_name, size, width, height, rotation)` — procesa una imagen
- `resize_all_sizes(image_name, rotation)` — genera los 3 presets a la vez

**`agent/image_agent.py`** — orquestador:
- `process(local_path, size, rotation, download)` — pipeline completo
- `process_all_sizes(local_path, rotation, download)` — genera thumbnail + medium + large
- `status()` — imprime el estado del bucket

---

## 6. Módulo 2 — Agente de IA (`ai-image-agent/`)

Agente conversacional que interpreta instrucciones en lenguaje natural usando **Gemini 2.5 Flash Lite** como LLM y **LangGraph** como framework de agente.

### Componentes

**`config.py`** — carga y valida variables de entorno. Falla con mensaje claro si falta alguna.

**`tools.py`** — define la herramienta `resize_rotate_image` con el decorador `@tool` de LangChain. El LLM recibe el esquema tipado de la función y genera llamadas estructuradas (function calling nativo, sin parsing de texto).

**`agent.py`** — construye el agente con `langgraph.prebuilt.create_react_agent` y expone:
- `run(prompt, verbose=True)` — ejecuta el agente y retorna la respuesta
- `interactive()` — loop interactivo para uso conversacional

### Por qué LangGraph en lugar de LangChain clásico

| Aspecto | LangChain 0.2 (clásico) | LangGraph 1.x (actual) |
|---------|------------------------|------------------------|
| Parsing | ReAct textual (frágil) | Function calling nativo (robusto) |
| `create_react_agent` | `langchain.agents` | `langgraph.prebuilt` |
| Formato output | Texto parseado con regex | Objetos estructurados |
| Compatibilidad Gemini | Problemática | Excelente |

### Por qué Gemini 2.5 Flash Lite

El sandbox de AWS Academy proporciona una clave de Google AI Studio del **free tier**. Durante el desarrollo se probaron los siguientes modelos:

| Modelo | Resultado |
|--------|-----------|
| `gemini-1.5-flash` | Deprecado en API v1beta (error 404) |
| `gemini-2.0-flash` | Quota = 0 en free tier (error 429) |
| `gemini-2.0-flash-lite` | Quota agotada en free tier (error 429) |
| `gemini-2.5-flash-lite` | ✅ Funciona en free tier |

---

## 7. Instalación y configuración

### Prerequisitos

- Python 3.12+
- Credenciales AWS configuradas (`~/.aws/credentials`) con acceso a S3 y Lambda
- Clave de API de Google (Google AI Studio: https://aistudio.google.com)

### Configurar credenciales AWS

Si usas AWS Academy, copia las credenciales del panel "AWS Details → AWS CLI" a `~/.aws/credentials`:

```ini
[default]
aws_access_key_id = ASIA...
aws_secret_access_key = ...
aws_session_token = IQoJ...
```

> Las credenciales del sandbox expiran cuando termina la sesión. Debes renovarlas cada vez que inicies una nueva sesión en AWS Academy.

### Instalar dependencias del módulo SDK

```bash
cd solution_architect/

python3 -m venv .venv
source .venv/bin/activate          # Linux/Mac
# .venv\Scripts\activate           # Windows

pip install -r requirements.txt
```

**`requirements.txt` (módulo SDK):**
```
boto3>=1.34.0
python-dotenv>=1.0.0
Pillow>=10.0.0
```

### Instalar dependencias del agente de IA

```bash
cd solution_architect/ai-image-agent/

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

**`requirements.txt` (agente IA):**
```
langchain>=0.2.0
langchain-core>=0.2.0
langchain-google-genai>=1.0.0
langchain-community>=0.2.0
google-generativeai>=0.5.0
python-dotenv>=1.0.0
pillow>=10.0.0
boto3>=1.34.0
```

### Variables de entorno

**`.env` (raíz — módulo SDK):**
```env
TU_BUCKET_NAME=ai-image-lab-daniel
TU_REGION=us-east-1
TU_ACCOUNT_ID=450472459730
TU_LAMBDA_ARN=arn:aws:lambda:us-east-1:450472459730:function:ImageResizeAgent
TU_LAMBDA_ROLE=arn:aws:iam::450472459730:role/lambda-run-role
```

**`ai-image-agent/.env` (agente IA):**
```env
GOOGLE_API_KEY=tu_clave_de_aistudio.google.com
AWS_REGION=us-east-1
S3_BUCKET=ai-image-lab-daniel
LAMBDA_NAME=ImageResizeAgent
GEMINI_MODEL=gemini-2.5-flash-lite
```

---

## 8. Cómo ejecutar el proyecto

### Módulo 1 — SDK directo

Ejecutar desde `solution_architect/` con el entorno virtual activado.

#### Generar thumbnail de una imagen local

```bash
python main.py images/mi_foto.jpg --size thumbnail
```

#### Generar los 3 tamaños a la vez

```bash
python main.py images/mi_foto.jpg --all
```

#### Con rotación y descarga del resultado

```bash
python main.py images/mi_foto.jpg --size medium --rotation 90 --download
```

#### Ver estado actual del bucket S3

```bash
python main.py --status
```

#### Demo automático (genera imagen de prueba 1280×1280)

```bash
python main.py
```

**Todos los flags disponibles:**

| Flag | Descripción | Default |
|------|-------------|---------|
| `image` | Ruta a imagen local (opcional) | genera `images/demo.jpg` |
| `--size` | `thumbnail` / `medium` / `large` | `thumbnail` |
| `--rotation` | Grados de rotación (0, 90, 180, 270) | `0` |
| `--all` | Genera los 3 presets simultáneamente | `false` |
| `--download` | Descarga el resultado a `images/` | `false` |
| `--status` | Muestra estado del bucket S3 | — |

#### Uso programático (en tus propios scripts)

```python
from services.s3_service import upload_image, list_all_processed
from services.lambda_service import resize_image, resize_all_sizes

# Subir imagen local
s3_key = upload_image("images/mi_foto.jpg")   # → "original/mi_foto.jpg"

# Redimensionar
result = resize_image(s3_key, size="thumbnail", rotation=90)
print(result["output_key"])  # → "thumbnails/resized_150x150_rot90_mi_foto.jpg"

# Generar los 3 tamaños
results = resize_all_sizes(s3_key)
# → {"thumbnail": {...}, "medium": {...}, "large": {...}}

# Ver estado del bucket
state = list_all_processed()
for folder, items in state.items():
    print(folder, items)
```

---

### Módulo 2 — Agente de IA

Ejecutar desde `solution_architect/ai-image-agent/` con su propio entorno virtual activado.

#### Iniciar el modo interactivo

```bash
cd ai-image-agent/
source .venv/bin/activate
python agent.py
```

Verás el banner de bienvenida y el prompt `Tu prompt >`. Escribe en español y el agente procesará la imagen automáticamente.

#### Uso programático del agente

```python
# Desde ai-image-agent/
import sys
sys.path.insert(0, '.')
from agent import run

# Llamada simple (sin verbose)
respuesta = run(
    "Redimensiona original/foto1.jpg a tamaño medium",
    verbose=False
)
print(respuesta)

# Con verbose (muestra razonamiento paso a paso)
respuesta = run(
    "Quiero una versión thumbnail de original/foto1.jpg rotada 180 grados",
    verbose=True
)
```

---

## 9. Prompts de ejemplo y resultados

### Prompts probados y verificados

#### Prompt A — Tamaño nombrado + rotación

```
Tu prompt > Redimensiona la imagen original/foto1.jpg a tamaño thumbnail y rótala 90 grados
```

**Razonamiento del agente:**
```
[Paso 1] Thought: el agente decide usar la herramienta
  Action      : resize_rotate_image
  Action Input: {'image_name': 'original/foto1.jpg', 'size': 'thumbnail', 'rotation': 90}

  Observation : Imagen procesada exitosamente.
                Dimensiones : 150×150 px
                Rotación    : 90°
                Guardada en : s3://ai-image-lab-daniel/thumbnails/resized_150x150_rot90_foto1.jpg
```

**Respuesta final:**
```
¡Claro! La imagen original/foto1.jpg ha sido redimensionada a 150x150 píxeles
y rotada 90 grados. La imagen resultante se ha guardado en
s3://ai-image-lab-daniel/thumbnails/resized_150x150_rot90_foto1.jpg.

✓ Confirmado en S3: s3://ai-image-lab-daniel/thumbnails/resized_150x150_rot90_foto1.jpg (2.7 KB)
```

---

#### Prompt B — Dimensiones exactas en texto

```
Tu prompt > Reduce la imagen original/foto1.jpg a 768x768 píxeles sin rotación
```

**Razonamiento del agente:**
```
[Paso 1] Thought: el agente decide usar la herramienta
  Action      : resize_rotate_image
  Action Input: {'image_name': 'original/foto1.jpg', 'size': 'medium', 'width': 768, 'height': 768}

  Observation : Imagen procesada exitosamente.
                Dimensiones : 768×768 px
                Rotación    : 0°
                Guardada en : s3://ai-image-lab-daniel/medium/resized_768x768_rot0_foto1.jpg
```

**Respuesta final:**
```
La imagen original/foto1.jpg ha sido redimensionada a 768x768 píxeles sin rotación.
La imagen procesada se ha guardado en
s3://ai-image-lab-daniel/medium/resized_768x768_rot0_foto1.jpg.

✓ Confirmado en S3: s3://ai-image-lab-daniel/medium/resized_768x768_rot0_foto1.jpg (20.5 KB)
```

---

#### Prompt C — Descripción semántica del tamaño

```
Tu prompt > Quiero una versión grande (1024x1024) de original/foto1.jpg rotada 180 grados
```

**Razonamiento del agente:**
```
[Paso 1] Thought: el agente decide usar la herramienta
  Action      : resize_rotate_image
  Action Input: {'image_name': 'original/foto1.jpg', 'size': 'large', 'rotation': 180}

  Observation : Imagen procesada exitosamente.
                Dimensiones : 1024×1024 px
                Rotación    : 180°
                Guardada en : s3://ai-image-lab-daniel/large/resized_1024x1024_rot180_foto1.jpg
```

**Respuesta final:**
```
Se ha procesado la imagen con éxito:
- Dimensiones: 1024×1024 px
- Rotación: 180°
Guardada en: s3://ai-image-lab-daniel/large/resized_1024x1024_rot180_foto1.jpg

✓ Confirmado en S3: s3://ai-image-lab-daniel/large/resized_1024x1024_rot180_foto1.jpg (33.2 KB)
```

---

### Más prompts que puedes usar

```
# Dimensiones completamente personalizadas
Tu prompt > Redimensiona original/foto1.jpg a 512x512 píxeles

# Múltiples imágenes (una por prompt)
Tu prompt > Procesa original/test_image.jpg como thumbnail sin rotación

# Rotación sin cambio de tamaño no es posible directamente,
# pero puedes pedir el mismo tamaño con rotación:
Tu prompt > Quiero original/demo.jpg en tamaño medium rotada 270 grados

# Lenguaje informal
Tu prompt > Hazme una miniatura de la foto original/foto1.jpg

# Terminar la sesión
Tu prompt > salir
```

---

## 10. Decisiones técnicas y problemas resueltos

### IAM: no hay LabRole en este sandbox

El sandbox de AWS Academy usa el rol `voclabs` para las credenciales CLI. A diferencia de otros sandboxes donde existe `LabRole`, este sandbox no lo tiene. El rol `voclabs` no tiene `iam:PassRole` para crear Lambdas directamente.

**Solución:** Se descubrió que `lambda-run-role` (rol existente en el sandbox con trusted principal `lambda.amazonaws.com`) puede ser pasado por `voclabs`. Este rol ya tenía `s3:GetObject`, `s3:PutObject` y `logs:*`, suficiente para el proyecto.

### API Gateway: sin permisos

El rol `voclabs` no tiene `apigateway:POST`. Se intentó también una Lambda Function URL (AuthType=NONE), pero una SCP (Service Control Policy) del sandbox de AWS Academy bloquea el acceso HTTP público a Function URLs.

**Solución:** Invocación directa con `boto3.client("lambda").invoke()`. Es equivalente funcionalmente y más eficiente (sin overhead HTTP).

### LangChain 1.x: API completamente diferente

`pip install langchain>=0.2` instala LangChain 1.x donde `create_react_agent` y `AgentExecutor` fueron removidos de `langchain.agents` y migrados a LangGraph.

**Solución:** Migrar a `langgraph.prebuilt.create_react_agent`. Ventaja adicional: LangGraph usa function calling nativo del modelo en lugar de parsear texto ReAct, lo que es mucho más robusto con Gemini.

### Gemini: modelo deprecado y quotas

`gemini-1.5-flash` fue deprecado en la API v1beta. `gemini-2.0-flash` y `gemini-2.0-flash-lite` tienen quota = 0 en el free tier de AI Studio.

**Solución:** `gemini-2.5-flash-lite` tiene cuota disponible en free tier y es compatible con function calling.

### Lambda: carpetas incorrectas (`mediums/`, `larges/`)

El código original de la Lambda usaba `folder = k + 's'` para construir el nombre de carpeta, generando `mediums/` y `larges/` en lugar de `medium/` y `large/`.

**Solución:** Se reemplazó por un `FOLDER_MAP` explícito:

```python
FOLDER_MAP = {
    "thumbnail": "thumbnails",
    "medium":    "medium",
    "large":     "large",
}
```

---

## 11. Referencia rápida de comandos

```bash
# ── MÓDULO SDK (solution_architect/) ────────────────────────────────────────

# Activar entorno
source .venv/bin/activate

# Demo completo
python main.py

# Thumbnail de imagen propia
python main.py images/foto.jpg --size thumbnail

# Medium con rotación, descargando resultado
python main.py images/foto.jpg --size medium --rotation 90 --download

# Generar los 3 tamaños
python main.py images/foto.jpg --all --download

# Estado del bucket
python main.py --status


# ── AGENTE DE IA (solution_architect/ai-image-agent/) ───────────────────────

# Activar entorno
cd ai-image-agent/ && source .venv/bin/activate

# Modo interactivo
python agent.py

# Verificar configuración
python -c "import config; print('Config OK')"

# Ver imágenes en S3
python -c "
import boto3
s3 = boto3.client('s3', region_name='us-east-1')
for o in s3.list_objects_v2(Bucket='ai-image-lab-daniel').get('Contents', []):
    if not o['Key'].endswith('/'):
        print(f\"{o['Key']:55s} {round(o['Size']/1024,1):>6} KB\")
"
```
