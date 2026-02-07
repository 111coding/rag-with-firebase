import os
from google import genai
from dotenv import load_dotenv
from search import search

load_dotenv()


def generate_answer(question):
    # 1. Retrieve context
    context = search(question)

    # 2. Prepare prompt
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
    genai_client = genai.Client(api_key=os.getenv("GOOGLE_GENAI_API_KEY"))
    response = genai_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    print("\n[AI 답변]\n")
    print(response.text)
    return response.text


if __name__ == "__main__":
    # Test Question
    generate_answer(
        "사적인 관계에서 평등권을 침해당했을 때 불법행위로 손해배상을 청구할 수 있나요?"
    )
