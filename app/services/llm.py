import os
from typing import List
from openai import OpenAI

_client = None


def _client_instance() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _client


def get_embeddings(texts: List[str]) -> List[List[float]]:
    client = _client_instance()
    model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    res = client.embeddings.create(model=model, input=texts)
    return [d.embedding for d in res.data]


def generate_response(prompt: str, model: str | None = None) -> str:
    client = _client_instance()
    m = model or os.getenv("GPT_MODEL", "gpt-4o-mini")
    completion = client.chat.completions.create(
        model=m,
        messages=[
            {"role": "system", "content": "You are a helpful, professional customer support AI."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    return completion.choices[0].message.content
