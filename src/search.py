from firebase_admin import credentials, firestore
from google.genai import types
import firebase_admin
from google.cloud.firestore_v1.base_vector_query import DistanceMeasure
from google.cloud.firestore_v1.vector import Vector
from google import genai
from dotenv import load_dotenv
import os

load_dotenv()


def search(question):
    # 1. 질문 임베딩
    genai_client = genai.Client(api_key=os.getenv("GOOGLE_GENAI_API_KEY"))
    response = genai_client.models.embed_content(
        model="gemini-embedding-001",
        contents=question,
        config=types.EmbedContentConfig(output_dimensionality=768),
    )
    query_embedding = response.embeddings[0].values

    # # 2. 질문과 가장 유사한 청크 찾기
    cred = credentials.Certificate("serviceAccountKey.json")
    try:
        firebase_admin.get_app()
    except ValueError:
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    collection = db.collection("vector_embeddings")
    vector_query = collection.find_nearest(
        vector_field="embedding",  # 문서 내 임베딩 필드명
        query_vector=Vector(query_embedding),
        distance_measure=DistanceMeasure.COSINE,  # 코사인 유사도 사용
        limit=10,  # 최대 10개 결과
        distance_threshold=0.7,  # 코사인 유사도 0.5 이상. 높을수록 정확하지만 결과가 줄어듬
        distance_result_field="vector_distance",  # 코사인 유사도 결과 필드명
    )
    docs = vector_query.stream()
    result = ""
    for doc in docs:
        result += "✅ 유사도 : " + str(1 - doc.to_dict()["vector_distance"]) + "\n"
        result += doc.to_dict()["content"] + "\n\n"
        result += "---\n\n"

    return result


if __name__ == "__main__":
    # question = "상속회복청구권의 소멸시효에 대한 과거 관습법은 현재도 유효한가요?"
    # question = "종중 구성원 자격을 성년 남자로만 제한하는 것은 유효한가요?"
    question = (
        "사적인 관계에서 평등권을 침해당했을 때 불법행위로 손해배상을 청구할 수 있나요?"
    )
    # question = "사정변경의 원칙에 따라 계약을 해제할 수 있는 요건은 무엇인가요?"
    # question = "이사 사임 후 회사의 확정채무에 대한 보증계약을 해지할 수 있나요?"
    # question = "강행법규를 위반한 사람이 나중에 스스로 무효를 주장하는 것이 신의칙 위반인가요?"
    # question = "통상임금 제외 합의가 무효일 때 추가 수당 청구가 신의칙에 위배되나요?"
    # question = "오랫동안 권리를 행사하지 않으면 실효의 원칙에 따라 권리가 소멸하나요?"
    # question = "보증 계약 시 채권자가 보증인에게 주채무자의 신용상태를 알려줘야 할 의무가 있나요?"
    # question = "숙박업소에서 투숙객의 안전을 배려해야 할 보호의무가 있나요?"
    result = search(question)
    print(result)
