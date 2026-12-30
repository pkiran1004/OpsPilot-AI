import os
import json
import math
import hashlib

from pathlib import Path
from tempfile import NamedTemporaryFile

import httpx

from backend.llm_provider import (
    get_ollama_url,
    model_lock
)


EMBEDDING_MODEL = "nomic-embed-text:v1.5"

BASE_DIR = Path(__file__).resolve().parents[1]

KNOWLEDGE_FILE = (
    BASE_DIR / "backend" / "knowledge_base.json"
)

INDEX_FILE = (
    BASE_DIR / "data" / "knowledge_index.json"
)

SIMILARITY_THRESHOLD = 0.50

TOP_K = 3


def load_knowledge():

    content = KNOWLEDGE_FILE.read_bytes()

    runbooks = json.loads(
        content.decode("utf-8")
    )

    fingerprint = hashlib.sha256(
        content
    ).hexdigest()

    return runbooks, fingerprint


def document_text(rule):

    return " ".join([
        rule["title"],
        " ".join(rule["keywords"]),
        rule["possible_cause"],
        " ".join(rule["checks"]),
        rule["recommendation"]
    ])


def validate_vector(vector):

    if not isinstance(vector, list) or not vector:
        raise ValueError("Invalid embedding vector")

    if not all(
        isinstance(value, (int, float))
        and math.isfinite(value)
        for value in vector
    ):
        raise ValueError("Invalid embedding values")

    if not any(vector):
        raise ValueError("Empty or zero embedding")

    return vector


def embed_texts(texts):

    if not model_lock.acquire(
        blocking=False
    ):

        raise RuntimeError(
            "Local AI provider is busy"
        )

    try:

        with httpx.Client(
            timeout=httpx.Timeout(
                120.0,
                connect=5.0
            ),
            trust_env=False,
            follow_redirects=False
        ) as client:

            response = client.post(
                get_ollama_url() + "/api/embed",

                json={
                    "model": EMBEDDING_MODEL,
                    "input": texts,
                    "truncate": False
                }
            )

            response.raise_for_status()

            vectors = response.json()[
                "embeddings"
            ]

        if len(vectors) != len(texts):

            raise ValueError(
                "Embedding count mismatch"
            )

        return [
            validate_vector(vector)
            for vector in vectors
        ]

    finally:

        model_lock.release()


def cosine_similarity(vector_a, vector_b):

    validate_vector(vector_a)
    validate_vector(vector_b)

    if len(vector_a) != len(vector_b):

        raise ValueError(
            "Embedding dimensions do not match"
        )

    dot_product = sum(
        a * b
        for a, b in zip(vector_a, vector_b)
    )

    norm_a = math.sqrt(
        sum(value ** 2 for value in vector_a)
    )

    norm_b = math.sqrt(
        sum(value ** 2 for value in vector_b)
    )

    return dot_product / (
        norm_a * norm_b
    )


def build_index():

    runbooks, fingerprint = load_knowledge()

    if not runbooks:
        raise ValueError("Knowledge base is empty")

    documents = [
        "search_document: " + document_text(rule)
        for rule in runbooks
    ]

    vectors = embed_texts(documents)

    index = {
        "schema_version": 1,
        "model": EMBEDDING_MODEL,
        "source_sha256": fingerprint,

        "entries": [
            {
                "id": rule["id"],
                "vector": vector
            }
            for rule, vector in zip(
                runbooks,
                vectors
            )
        ]
    }

    INDEX_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_path = None

    try:

        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=INDEX_FILE.parent,
            delete=False
        ) as file:

            temp_path = Path(file.name)

            json.dump(index, file)

        os.replace(temp_path, INDEX_FILE)

    finally:

        if temp_path:
            temp_path.unlink(missing_ok=True)

    return {
        "model": EMBEDDING_MODEL,
        "indexed_runbooks": len(runbooks),
        "dimensions": len(vectors[0]),
        "index_path": str(INDEX_FILE)
    }


def rank_vectors(query_vector, entries):

    results = []

    for entry in entries:

        score = cosine_similarity(
            query_vector,
            entry["vector"]
        )

        if score >= SIMILARITY_THRESHOLD:

            results.append({
                "id": entry["id"],
                "semantic_score": round(
                    score, 4
                )
            })

    results.sort(
        key=lambda item: item["semantic_score"],
        reverse=True
    )

    return results[:TOP_K]


def semantic_search(question):

    runbooks, fingerprint = load_knowledge()

    with INDEX_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        index = json.load(file)

    if (
        index["schema_version"] != 1
        or index["model"] != EMBEDDING_MODEL
        or index["source_sha256"] != fingerprint
    ):

        raise ValueError(
            "Vector index is outdated. Rebuild it."
        )

    query_vector = embed_texts([
        "search_query: " + question
    ])[0]

    results = rank_vectors(
        query_vector,
        index["entries"]
    )

    lookup = {
        rule["id"]: rule
        for rule in runbooks
    }

    return [
        {
            **lookup[item["id"]],
            "semantic_score": item[
                "semantic_score"
            ]
        }
        for item in results
    ]


def merge_runbooks(
    keyword_results,
    semantic_results
):

    merged = {}

    for rule in keyword_results:

        merged[rule["id"]] = dict(rule)

    for rule in semantic_results:

        rule_id = rule["id"]

        if rule_id in merged:

            merged[rule_id][
                "semantic_score"
            ] = rule["semantic_score"]

        else:

            merged[rule_id] = dict(rule)

    return list(merged.values())[:TOP_K]


def apply_hybrid_retrieval(result):

    output = {
        **result,
        "retrieval_method": "keyword",
        "rag_status": "disabled",
        "embedding_model": None
    }

    enabled = os.getenv(
        "OPSPILOT_RAG_ENABLED",
        "false"
    ).lower() == "true"

    if not enabled:

        return output

    try:

        semantic_results = semantic_search(
            result["question"]
        )

        output["knowledge"] = merge_runbooks(
            result.get("knowledge", []),
            semantic_results
        )

        output["retrieval_method"] = "hybrid"

        output["rag_status"] = "success"

        output["embedding_model"] = (
            EMBEDDING_MODEL
        )

        if result["source"] == "knowledge":

            output["answer"] = (
                f'Found {len(output["knowledge"])} '
                "relevant troubleshooting runbook(s)."
                if output["knowledge"]
                else "No matching runbook found."
            )

    except (
        httpx.HTTPError,
        OSError,
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError
    ):

        output["rag_status"] = "unavailable"

    return output


if __name__ == "__main__":

    result = build_index()

    print(json.dumps(
        result,
        indent=4
    ))