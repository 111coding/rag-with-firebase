# RAG with Firebase

## RAG란?
**RAG (Retrieval-Augmented Generation, 검색 증강 생성)** 는 LLM(거대 언어 모델)이 학습하지 않은 외부 데이터를 참조하여 답변의 정확성을 높이는 기술입니다.
기존 LLM의 한계인 할루시네이션(거짓 답변)을 줄이고, 최신 정보나 비공개 데이터(기업 내부 문서 등)를 활용하여 답변할 수 있게 해줍니다.

이 프로젝트에서는 **민법 표준 판례** 데이터를 벡터화하여 저장해두고, 사용자의 법률 질문에 대해 가장 관련성 높은 판례를 찾아 답변하도록 구현되었습니다.

## RAG 구성요소
이 프로젝트는 **Serverless** 환경에서 **Full-Managed** 서비스들을 활용하여 RAG 파이프라인을 구축했습니다.

- **Embedding Model**: `gemini-embedding-001`
  - 텍스트(판례, 질문)를 기계가 이해할 수 있는 숫자 형태(Vector)로 변환합니다.
- **Vector Database**: `Cloud Firestore`
  - 변환된 벡터 데이터를 저장하고, 사용자의 질문과 가장 유사한 데이터를 검색(Vector Search)합니다.
- **LLM**: `gemini-2.5-flash`
  - 검색된 판례 데이터를 바탕으로 사용자의 질문에 대한 최종 자연어 답변을 생성합니다.
- **Runtime**: `Cloud Functions for Firebase (Python)`
  - 사용자의 요청을 받아 임베딩 -> 검색 -> 답변 생성의 전체 흐름을 제어하는 서버리스 백엔드입니다.

## pyenv 설치하기
```sh
brew install pyenv
```

## 가상환경 세팅하기
```sh
# .venv 폴더가 없다면
python -m venv .venv

# python 가상환경 활성화
source .venv/bin/activate

# python 가상환경 확인
which python

# 의존성 설치는 최초 한번만!
pip install -r requirements.txt
```

## 처리하기
### 1. 파일 파싱 (PDF -> txt)
```markdown
@230425_민법_표준판례_2023년.pdf 파일을 txt 파일로 파싱할거야.
모든 내용들 빠짐없이 파싱해.
출력 파일 이름은 230425_민법_표준판례_2023년.txt 으로 해.
```

### 2. 마크다운 형태로 변환하면서 의미단위로 끊기 (Formatting & Chunking)
```markdown
@230425_민법_표준판례_2023년.txt 파일을 임베딩 하기 좋게 마크다운(.md) 형태로 변환할거야.
가장 작은 단위로 청킹할건데 각 청크별로 `---` 으로 구분해.
목차와 판례 색인은 제외해.
출력 파일 이름은 230425_민법_표준판례_2023년.md 으로 해.
```

### 3. 임베딩
1. 임베딩 위한 Gemini API Key 발급
2. .env.example 파일을 .env 파일로 복사하고 GOOGLE_GENAI_API_KEY 부분에 Gemini API Key 추가
3. 임베딩 실행
```sh
python src/embedding.py
```

### 4. Firestore에 저장
1. Firebase 프로젝트 만들기 (Blaze 요금제 사용해야함)
2. Firestore 데이터베이스 생성
3. `vector_embeddings` 컬렉션 생성
4. Firebase Admin SDK 발급받아서 프로젝트 루트 경로에 `serviceAccountKey.json` 으로 저장
![Firebase Admin SDK 발급 방법](images/firebase_admin_sdk.png)
5. 저장
```sh
python src/save_to_firestore.py
```

### 5. 조회 해보기
1. gcloud 설치 (https://docs.cloud.google.com/sdk/docs/downloads-homebrew?hl=ko)
```sh
brew update && brew install --cask gcloud-cli
```
2. gcloud 초기화
```sh
gcloud init
```
3. 벡터 인덱싱 생성하기
```sh
gcloud firestore indexes composite create --project=<PROJECT_ID> --collection-group=vector_embeddings --query-scope=COLLECTION --field-config=vector-config='{"dimension":"768","flat": "{}"}',field-path=embedding
```
4. 검색해보기
```sh
python src/search.py
```

### 6. RAG 파이프라인 배포하기 (Functions)
1. Firebase CLI 설치 (https://firebase.google.com/docs/cli?hl=ko)
2. Firebase CLI login
```sh
firebase login
```
3. Firebase functions 초기화
```sh
firebase init functions
```
3. Antigravity 로 functions 폴더 열기
```sh
agy functions
```
4. 가상환경 활성화
```sh
source venv/bin/activate
```
5. Firebase functions 의존성 추가
- functions/requirements.txt
```sh
firebase_functions~=0.1.0

# Embedding & Inference
google-genai==1.50.1
# Save to firestore
google-cloud-firestore==2.21.0
# firestore
google-cloud==0.34.0
firebase_admin==7.1.0
```
6. 의존성 설치
```sh
pip install -r requirements.txt
```
7. 함수 작성
- `src/functions.py` 내용 `functions/main.py` 로 복사 후 YOUR_API_KEY 부분에 Gemini API Key 추가
8. 테스트
- 요청 URL : http://127.0.0.1:5001/프로젝트아이디/us-central1/on_rag_request?question=질문
```sh
firebase emulators:start --only functions
```
9. 배포
```sh
firebase deploy --only functions
```