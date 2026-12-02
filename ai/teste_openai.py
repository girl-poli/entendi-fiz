
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

client = OpenAI(max_retries=0, timeout=30)

resposta = client.responses.create(
    model="gpt-6-luna",
    instructions=(
        "Voce se chama Lina. "
        "Explique investimentos em linguagem popular, "
        "simples e sem termos bancarios complicados."
    ),
    input="O que e uma cota de investimento? Responda em duas frases.",
    max_output_tokens=150,
    store=False
)

print("\nLINA COM VOCE")
print(resposta.output_text)

print("\nCONSUMO DE TOKENS")
print(resposta.usage)
