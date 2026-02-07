# Welcome to Cloud Functions for Firebase for Python!
# To get started, simply uncomment the below code or create your own.
# Deploy with `firebase deploy`

from flask import Request
from firebase_functions import https_fn
from firebase_functions.options import set_global_options
from firebase_admin import initialize_app, firestore
import firebase_admin
import json
from google.genai import types
from google.cloud.firestore_v1.base_vector_query import DistanceMeasure
from google.cloud.firestore_v1.vector import Vector
from google import genai


# For cost control, you can set the maximum number of containers that can be
# running at the same time. This helps mitigate the impact of unexpected
# traffic spikes by instead downgrading performance. This limit is a per-function
# limit. You can override the limit for each function using the max_instances
# parameter in the decorator, e.g. @https_fn.on_request(max_instances=5).
set_global_options(max_instances=10)

initialize_app()


@https_fn.on_request()
def on_rag_request(request: https_fn.Request) -> https_fn.Response:
    question = request.args.get("question")
    if not question:
        return https_fn.Response("No question provided", status=400)
    # 1. 질문 임베딩
    genai_client = genai.Client(api_key="YOUR_API_KEY")
    response = genai_client.models.embed_content(
        model="gemini-embedding-001",
        contents=question,
        config=types.EmbedContentConfig(output_dimensionality=768),
    )
    query_embedding = response.embeddings[0].values

    # # 2. 질문과 가장 유사한 청크 찾기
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
    context = ""
    for doc in docs:
        context += "✅ 유사도 : " + str(1 - doc.to_dict()["vector_distance"]) + "\n"
        context += doc.to_dict()["content"] + "\n\n"
        context += "---\n\n"

    prompt = r"""
당신은 대한민국의 민법 판례에 정통한 법률 전문가 AI입니다.
다음 [참고 문서]를 바탕으로 사용자의 [질문]에 대해 정확하고 알기 쉽게 답변해 주세요.

[참고 문서]
{{context}}

[질문]
{{question}}

[지침]
1. 답변은 오직 제공된 [참고 문서]의 내용에만 기반하여 작성해야 합니다. 문서에 없는 내용은 절대 지어내거나 외부 지식을 사용하지 마세요.
2. 답변에 인용된 판례의 **판결 요지**나 **사건 번호**(예: 대법원 2011. 1. 27. 선고 2009다19864 판결)를 명시하여 신뢰성을 높이세요.
3. [참고 문서]에서 질문에 대한 답을 찾을 수 없는 경우, 솔직하게 "제공된 판례 정보로는 해당 질문에 답변할 수 없습니다."라고 말하세요.
4. 법률 용어는 일반인도 이해하기 쉽게 설명하되, 정확성을 잃지 않도록 주의하세요.
5. 답변의 끝에는 참고한 판례의 목록을 간략히 나열해 주세요.

답변:"""

    prompt = prompt.replace(r"{{context}}", context)
    prompt = prompt.replace(r"{{question}}", question)

    # 3. Generate answer
    response = genai_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    return https_fn.Response(
        json.dumps({"answer": response.text}, ensure_ascii=False),
        status=200,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
