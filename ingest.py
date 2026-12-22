"""Index the 24 MigrateCheck guidelines in local Chroma."""

import frontmatter
from langchain_aws import BedrockEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

import config
from masking import mask


class GuidelineError(Exception):
    """A safe validation message that does not include document contents."""


def load_chunks() -> list[Document]:
    chunks = []
    fields = ("id", "title", "category", "last_reviewed", "applies_to_tier")
    step = config.CHUNK_SIZE - config.CHUNK_OVERLAP

    for number in range(1, 25):
        guideline_id = f"GL-{number:03d}"
        path = config.DOCS_DIR / f"{guideline_id}.md"
        post = frontmatter.loads(path.read_text(encoding="utf-8-sig"))
        if post.get("id") != guideline_id or not post.content.strip():
            raise GuidelineError(f"Check the ID and body of {path.name}.")

        # Chroma needs simple values, including a string for the YAML date.
        metadata = {}
        for field in fields:
            if post.get(field) is None or not str(post[field]).strip():
                raise GuidelineError(f"Missing {field} in {path.name}.")
            metadata[field] = mask(str(post[field]))

        text = mask(post.content)
        for start in range(0, len(text), step):
            end = start + config.CHUNK_SIZE
            chunks.append(Document(
                id=f"{guideline_id}:{start}",
                page_content=text[start:end],
                metadata=metadata,
            ))
            if end >= len(text):
                break
    return chunks


def ingest() -> None:
    chunks = load_chunks()
    embeddings = BedrockEmbeddings(
        credentials_profile_name=config.AWS_PROFILE,
        region_name=config.AWS_REGION,
        model_id=config.EMBEDDING_MODEL_ID,
    )
    store = Chroma(
        collection_name=config.COLLECTION_NAME,
        persist_directory=str(config.CHROMA_DIR),
        embedding_function=embeddings,
    )

    # Reuse chunk IDs on reruns. Remove outdated chunks only after a successful write.
    ids = [chunk.id for chunk in chunks]
    previous = store.get(include=[])["ids"]
    store.add_documents(chunks, ids=ids)
    prefixes = tuple(f"GL-{n:03d}:" for n in range(1, 25))
    stale = [key for key in previous if key.startswith(prefixes) and key not in ids]
    if stale:
        store.delete(ids=stale)
    print(f"Indexed 24 guidelines as {len(chunks)} chunks in {config.COLLECTION_NAME}.")


if __name__ == "__main__":
    try:
        ingest()
    except GuidelineError as error:
        raise SystemExit(str(error)) from None
    except FileNotFoundError as error:
        raise SystemExit(f"Missing guideline file: {error.filename}") from None
    except ImportError:
        raise SystemExit(
            "Check Chroma dependencies. For a Windows DLL error, install the "
            "Microsoft Visual C++ Redistributable (x64)."
        ) from None
    except Exception as error:
        raise SystemExit(
            f"Ingestion failed ({type(error).__name__}). Check docs, Bedrock access and Chroma."
        ) from None
