"""Find guideline passages for an answer or assessment."""

from langchain_aws import BedrockEmbeddings
from langchain_chroma import Chroma

import config
from masking import mask


def retrieve(masked_message: str) -> dict:
    """Return evidence and candidate titles. Only cited titles become sources."""
    question = mask(masked_message).strip()
    if not question:
        return {"outcome": "needs_details", "user_message": "Please enter a question."}
    if not (config.CHROMA_DIR / "chroma.sqlite3").is_file():
        return {"outcome": "error", "user_message": "Guideline index missing. Run ingest.py first."}

    try:
        embeddings = BedrockEmbeddings(
            credentials_profile_name=config.AWS_PROFILE,
            region_name=config.AWS_REGION,
            model_id=config.EMBEDDING_MODEL_ID,
        )
        store = Chroma(
            collection_name=config.COLLECTION_NAME,
            persist_directory=str(config.CHROMA_DIR),
            embedding_function=embeddings,
            create_collection_if_not_exists=False,
        )
        search = store.as_retriever(
            search_type=config.SEARCH_TYPE,
            search_kwargs={"k": config.K, "fetch_k": config.FETCH_K},
        )
        documents = search.invoke(question)
        if not documents:
            return {"outcome": "cannot_answer", "user_message": "I do not know"}

        titles = {}
        passages = []
        for doc in documents:
            guideline_id = doc.metadata["id"]
            titles[guideline_id] = doc.metadata["title"]
            passages.append(f"[{guideline_id}] {titles[guideline_id]}\n{doc.page_content}")

        return {
            "retrieved_ids": list(titles),
            "retrieved_text": "\n\n".join(passages),
            "titles": titles,
        }
    except Exception:
        return {
            "outcome": "error",
            "user_message": "Could not search guidelines. Check Bedrock access and the Chroma index.",
        }


if __name__ == "__main__":
    result = retrieve("Can we retain an application that holds regulated data?")
    if "outcome" in result:
        raise SystemExit(result["user_message"])
    for guideline_id, title in result["titles"].items():
        print(f"{guideline_id} - {title}")
