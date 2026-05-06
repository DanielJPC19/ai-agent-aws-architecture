"""
Agente de IA para redimensionado de imágenes.
Modelo    : gemini-2.0-flash (Google)
Framework : LangGraph (LangChain >=1.x) — function calling nativo
Invoca    : Lambda ImageResizeAgent via boto3 (sin API Gateway)
"""

import warnings
warnings.filterwarnings("ignore")

import boto3
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langgraph.prebuilt import create_react_agent

import config  # valida variables al importar
from config import GOOGLE_API_KEY, AWS_REGION, S3_BUCKET, LAMBDA_NAME
from tools import resize_rotate_image

# ── System message en español ────────────────────────────────────────────────
_SYSTEM = SystemMessage(content="""Eres un agente especializado en procesamiento de imágenes en AWS S3.

Tienes acceso a la herramienta 'resize_rotate_image' para redimensionar y rotar imágenes.

REGLAS ESTRICTAS:
- Siempre usa 'size' cuando el usuario mencione tamaños nombrados:
    "thumbnail" → 150×150 px
    "medium"    → 768×768 px
    "large"     → 1024×1024 px
- Si el usuario pide "1024x1024" o "versión grande", usa size="large".
- Si el usuario pide "768x768", usa size="medium".
- Si el usuario pide dimensiones distintas (ej: "512×512"), usa width y height.
- Extrae los grados de rotación del texto (ej: "90 grados" → rotation=90).
- SIEMPRE, después de llamar la herramienta, responde con un mensaje en español
  que incluya: confirmación de éxito, dimensiones, rotación y la ruta S3 resultado.""")

# ── Modelo Gemini ────────────────────────────────────────────────────────────
_llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    google_api_key=GOOGLE_API_KEY,
    temperature=0,
)

# ── Agente LangGraph ─────────────────────────────────────────────────────────
_agent = create_react_agent(
    model=_llm,
    tools=[resize_rotate_image],
    prompt=_SYSTEM,
)


def run(prompt: str, verbose: bool = True) -> str:
    """
    Ejecuta el agente con un prompt en lenguaje natural.
    Con verbose=True imprime el razonamiento paso a paso.
    """
    inputs = {"messages": [HumanMessage(content=prompt)]}

    if not verbose:
        result = _agent.invoke(inputs)
        return result["messages"][-1].content

    # Streaming para mostrar razonamiento en tiempo real
    final_answer = ""
    step = 0

    for chunk in _agent.stream(inputs, stream_mode="values"):
        messages = chunk.get("messages", [])
        if not messages:
            continue

        last = messages[-1]

        # Llamada a herramienta (Thought + Action)
        if isinstance(last, AIMessage) and last.tool_calls:
            step += 1
            for tc in last.tool_calls:
                args = tc.get("args", {})
                print(f"\n[Paso {step}] Thought: el agente decide usar la herramienta")
                print(f"  Action      : {tc['name']}")
                print(f"  Action Input: {args}")

        # Resultado de la herramienta (Observation)
        elif isinstance(last, ToolMessage):
            print(f"\n  Observation : {last.content}")

        # Respuesta final del LLM
        elif isinstance(last, AIMessage) and last.content and not last.tool_calls:
            final_answer = last.content

    return final_answer


def _confirm_s3(answer: str) -> str | None:
    """Extrae la key S3 de la respuesta y confirma que el objeto existe."""
    import re
    # Captura paths de S3 sin trailing punctuation
    patterns = [
        r's3://[^/\s]+/([\w/._-]+\.(?:jpg|jpeg|png))',
        r'((?:thumbnails|medium|large|processed)/[\w/._-]+\.(?:jpg|jpeg|png))',
    ]
    for pat in patterns:
        m = re.search(pat, answer)
        if m:
            key = m.group(1).rstrip(".,;)")
            try:
                s3 = boto3.client("s3", region_name=AWS_REGION)
                head = s3.head_object(Bucket=S3_BUCKET, Key=key)
                size_kb = round(head["ContentLength"] / 1024, 1)
                return f"✓ Confirmado en S3: s3://{S3_BUCKET}/{key} ({size_kb} KB)"
            except Exception as e:
                return f"⚠ No se pudo confirmar en S3 ({key}): {e}"
    return None


def interactive():
    """Modo interactivo: loop de prompts hasta escribir 'salir'."""
    print("\n" + "="*60)
    print("  Agente de Redimensionado de Imágenes")
    print(f"  Modelo  : gemini-2.5-flash-lite")
    print(f"  Bucket  : {S3_BUCKET}")
    print(f"  Lambda  : {LAMBDA_NAME}")
    print("  Escribe 'salir' para terminar.")
    print("="*60 + "\n")

    while True:
        try:
            prompt = input("Tu prompt > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo...")
            break

        if prompt.lower() in ("salir", "exit", "quit", "q"):
            print("¡Hasta luego!")
            break
        if not prompt:
            continue

        print()
        answer = run(prompt, verbose=True)

        print("\n" + "─"*60)
        print("RESPUESTA FINAL:")
        print(answer)

        s3_confirm = _confirm_s3(answer)
        if s3_confirm:
            print(s3_confirm)

        print("─"*60 + "\n")


if __name__ == "__main__":
    interactive()
