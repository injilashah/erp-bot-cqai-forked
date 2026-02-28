import os
from typing import Any, Dict, List
from dotenv import load_dotenv
from pinecone import Pinecone
from .preprocess import PreprocessDataFrame
import logfire
from schemas import ServiceUnavailableError, NotFoundError

load_dotenv()

def retrieve_department(query: str, namespace: str = "__default__", top_k: int = 2) -> str:
    """
    Search a Pinecone index for the given query using Logfire for structured logging.

    Raises:
        ServiceUnavailableError: When ticket routing service is temporarily unavailable or returns invalid results
        NotFoundError: When query pattern is not found in the knowledge base
        ValidationError: When query similarity is too low and needs rephrasing
    """

    api_key = os.getenv("PINECONE_API_KEY")
    host = os.getenv("PINECONE_INDEX_HOST")

    if not api_key or not host:
        logfire.error(
            "Missing required Pinecone environment variables",
            api_key_present=bool(api_key),
            host_present=bool(host)
        )
        raise ServiceUnavailableError("Ticket routing service is temporarily unavailable. Please try again later")
    try:
        with logfire.span("Initialize Pinecone client"):
            pc = Pinecone(api_key=api_key)
            index = pc.Index(host=host)

    except Exception as exc:
        logfire.exception("Failed to initialize Pinecone client", error=str(exc))
        raise ServiceUnavailableError("Ticket routing service is temporarily unavailable. Please try again later.")
    try:
        query_payload = {
            "inputs": {"text": query},
            "top_k": top_k,
        }

        with logfire.span(
            "Pinecone search",
            namespace=namespace,
            top_k=top_k,
            query_preview=query[:50]
        ):
            results = index.search(namespace=namespace, query=query_payload)

    except Exception as exc:
        logfire.exception("Pinecone search failed", error=str(exc))
        raise ServiceUnavailableError("Ticket routing service is temporarily unavailable. Please try again later.")

    if not results:
        logfire.info("Pinecone returned empty result", namespace=namespace)
        raise ServiceUnavailableError("Search service returned invalid results. Please try again later.")

    hits: List[Dict[str, Any]] = results.get("result", {}).get("hits", [])

    if not hits:
        logfire.info("No hits found", query=query)
        raise NotFoundError("Your issue type is not recognized in our support system. Please rephrase you query.")

    best_hit = hits[0]
    score = round(best_hit.get("_score", 0.0), 1)
    fields = best_hit.get("fields", {})

    department = fields.get("department")

    logfire.debug(
        "Top Pinecone hit",
        score=score,
        department=department,
        query=query,
    )
    if score <0.1:
        logfire.info("Similarity score too low hence no department retrieved", score=score)
        raise NotFoundError("Your issue type is not recognized in our support system. Please rephrase you query.")
    return department

def main() -> None:
    """CLI test function"""
    user_input = input("Enter your query: ").strip()

    if not user_input:
        logfire.warning("No query entered")
        return

    cleaned = PreprocessDataFrame.clean_text(user_input)
    logfire.info("Cleaned query", cleaned_query=cleaned[:100])

    try:
        result = retrieve_department(cleaned)
        print(f"Retrieved department: {result}")
    except Exception as e:
        print(f"Error: {e}")
