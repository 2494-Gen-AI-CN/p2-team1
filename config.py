"""Shared MigrateCheck settings. Importing this file makes no AWS calls."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"
SYSTEMS_CSV = ROOT / "data" / "systems.csv"
CHROMA_DIR = ROOT / "chroma"
COLLECTION_NAME = "guidelines"
LOG_FILE = ROOT / "requests.jsonl"

AWS_PROFILE = "migratecheck"
AWS_REGION = "us-east-1"
CHAT_MODEL_ID = "us.amazon.nova-2-lite-v1:0"
EMBEDDING_MODEL_ID = "amazon.titan-embed-text-v2:0"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 100
SEARCH_TYPE = "mmr"
K = 4
FETCH_K = 10
MAX_TRIES = 3  # Includes the first draft.