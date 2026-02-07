from google import genai
from google.genai import types
import json
from dotenv import load_dotenv
import os

load_dotenv()


def embed_text():
    # 1. 텍스트 파일 읽기
    origin_file_name = "230425_민법_표준판례_2023년.md"
    with open(origin_file_name, "r", encoding="utf-8") as f:
        text = f.read()

    # 2. 텍스트를 의미 단위로 분할 (Chunking)
    texts = text.split("---")

    # 3. 데이터 가공
    chunks_data = []
    for i, chunk in enumerate(texts):
        if not chunk.strip():
            continue
        chunks_data.append(
            {
                "filename": origin_file_name,
                "chunk_index": i,
                "content": chunk.strip(),
            }
        )

    all_embeddings = []
    batch_size = 100

    genai_client = genai.Client(api_key=os.getenv("GOOGLE_GENAI_API_KEY"))
    for i in range(0, len(chunks_data), batch_size):
        batch = chunks_data[i : i + batch_size]
        batch_texts = [c["content"] for c in batch]

        response = genai_client.models.embed_content(
            model="gemini-embedding-001",
            contents=batch_texts,
            # Firestore 벡터 차원 수 제한: 2048
            config=types.EmbedContentConfig(
                output_dimensionality=768
            ),  # 768(연산속도 빠름, 비용 저렴), 1536(성능과 비용의 밸런스가 좋음), 3072(성능 좋음, 비용 비쌈)
        )
        for j, embedding in enumerate(response.embeddings):
            batch[j]["embedding"] = embedding.values

        all_embeddings.extend(batch)

    # 임베딩 결과 반환 (리스트 형태)
    save_path = "embeddings.json"
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(all_embeddings, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    embed_text()
