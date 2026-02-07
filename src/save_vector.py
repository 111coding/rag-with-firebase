import json
from google.cloud.firestore_v1.vector import Vector
import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore


def save_vector():
    with open("embeddings.json", "r", encoding="utf-8") as f:
        embeddings = json.load(f)
        cred = credentials.Certificate("serviceAccountKey.json")
        try:
            firebase_admin.get_app()
        except ValueError:
            firebase_admin.initialize_app(cred)

        db = firestore.client()
        print("Firestore Client Initialized")
        collection = db.collection("vector_embeddings")
        for i, embedding in enumerate(embeddings):
            print(i, "번째 저장 중")
            collection.add(
                {
                    "filename": embedding["filename"],
                    "chunk_index": embedding["chunk_index"],
                    "content": embedding["content"],
                    "embedding": Vector(embedding["embedding"]),
                }
            )


if __name__ == "__main__":
    save_vector()
