from source.backend_qna_rag_module.retriever import DocumentRetrievalPipeline

class MyRAGClient:
    def __init__(self):
        self.retriever = DocumentRetrievalPipeline()

    def query(self, question: str):
        """
        Standard interface for experiments: must return
        {
            'answer': ...,
            'retrieved_chunks': [...],
        }
        """
        result = self.retriever.answer_query(question)
        return {
            "answer": result.get("answer", ""),
            "retrieved_chunks": result.get("retrieved_chunks", [])
        }
