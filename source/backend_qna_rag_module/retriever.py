from utils import  init_embeddings, model_setup2,get_memory
from database.connection import init_pinecone_index
from langchain_core.prompts import ChatPromptTemplate
from typing import List, Dict
from langchain_core.runnables.history import RunnableWithMessageHistory
from dotenv import load_dotenv
load_dotenv()
import logfire
from .rewrite_query import QueryRewriteAgent
from langchain_core.output_parsers import StrOutputParser
class DocumentRetrievalPipeline:
    """
    End-to-end document retrieval and response generation pipeline.

    Responsibilities:
    - Query rewriting using conversation history
    - Vector-based retrieval from Pinecone
    - Optional access control filtering
    - Cross-encoder reranking
    - Threshold-based filtering
    - Final answer synthesis using retrieved documents
    """
    def __init__(self, session_id,reranker):

        """ 
        Initialize the document retrieval pipeline.

        Args:
        session_id (str): Unique session identifier used for chat memory.
        reranker: Cross-encoder reranker model with a `.predict()` method.
        """
        self.index = init_pinecone_index()
        self.embeddings = init_embeddings(task_type="RETRIEVAL_QUERY")
        self.model = model_setup2()
        self.session_id = session_id
        self.reranker =reranker  
        
    def answer_query(self, query: str, user: dict=None, initial_k: int = 5, final_k: int = 3, reranker_threshold: float = None):
        """
        
        Main entry point for processing a user query.

        Workflow:
        1. Rewrite query using conversation history.
        2. Return directly if answer is found in memory.
        3. Retrieve documents from Pinecone.
        4. Rerank retrieved chunks.
        5. Apply optional reranker threshold.
        6. Return top chunks or a fallback response.

        Args:
            query (str): User's natural language query.
            user (dict, optional): User metadata for access control.
            initial_k (int): Number of chunks retrieved before reranking.
            final_k (int): Number of chunks retained after reranking.
            reranker_threshold (float, optional): Minimum reranker score required.

        Returns:
            tuple:
                - Retrieved chunks OR final answer dict
                - Rewritten query (or None)

        """
        with logfire.span("answer_query",
                         query_length=len(query),
                         initial_k=initial_k,
                         final_k=final_k,
                        ):
            logfire.info("Starting query processing", 
                        query_preview=query[:100] if len(query) > 100 else query)
                        #user_department=user.get("Department"))
            #Rewrite query using conversation history for better retrieval
            agent=QueryRewriteAgent(self.model,self.session_id)
            response = agent.process_query(query)
            if response["source"]=="memory":
                return {
                    "answer": response["answer"]},None
            
            rewritten_query = response["query"]
            print("Rewritten query:",rewritten_query)
            print(f"\n{'='*60}")
            print(f"QUERY REWRITTEN WITH CONTEXT")
            print(f"{'='*60}")
            print(f"Original: {query}")
            print(f"Rewritten: {rewritten_query}")
            print(f"{'='*60}\n")

            #Retrieve and group documents (with reranking if enabled)
            docs = self.retrieve_and_group(
                rewritten_query, 
                top_k_chunks=initial_k,
                rerank_k=final_k,
                user=user,
                reranker_threshold=reranker_threshold
            )

            
            # Check if threshold was not met (returns None)
            if docs is None:
                return {
                    "answer": "Sorry, I cannot help you with this."
                },None
            
            if not docs:
                return {
                    "answer": "Sorry, I cannot help you with this." },None
            
            if rewritten_query:
                return docs,rewritten_query
            
            #print("##### Retrieved documents #####",docs)
            return docs,None

    @logfire.instrument("rerank_chunks")
    def rerank_chunks(self, query: str, chunks: List[Dict]) -> List[Dict]:
        """
        Rerank retrieved chunks using a cross-encoder model.

        Args:
            query (str): Search query.
            chunks (List[Dict]): Retrieved chunks containing text and similarity scores.

        Returns:
            List[Dict]: Chunks sorted by reranker score (descending),
                        each augmented with `reranker_score`.
        """
        logfire.info("Reranking chunks", num_chunks=len(chunks))
        # Prepare pairs for reranking: (query, chunk_text)
        pairs = [(query, chunk["text"]) for chunk in chunks]
        # Get reranker scores
        reranker_scores = self.reranker.predict(pairs)
        # Add reranker scores to chunks
        for i, chunk in enumerate(chunks):
            chunk["reranker_score"] = float(reranker_scores[i])
        # Sort by reranker score (descending)
        reranked_chunks = sorted(chunks, key=lambda x: x["reranker_score"], reverse=True)

        logfire.info("Chunks reranked",
                    num_chunks=len(reranked_chunks),
                    top_score=reranked_chunks[0]["reranker_score"] if reranked_chunks else None)
        
        return reranked_chunks
    def retrieve_and_group(self, query: str, top_k_chunks: int = 5, rerank_k: int = 3, user: dict = None, reranker_threshold: float = None):
        """
        Retrieve, rerank, and filter document chunks.

        Steps:
        - Embed query
        - Apply metadata-based access filtering (if user provided)
        - Query Pinecone
        - Rerank results
        - Apply reranker threshold
        - Return top reranked chunks

        Args:
            query (str): Search query.
            top_k_chunks (int): Initial number of chunks retrieved.
            rerank_k (int): Number of chunks kept after reranking.
            user (dict, optional): User metadata for access control.
            reranker_threshold (float, optional): Minimum reranker score.

        Returns:
            List[Dict]: Top reranked chunks,
            None: If threshold filtering removes all chunks.
    
        """ 
        
        #query_embedding = self.embeddings.embed_query(query, output_dimensionality=1536)
        query_embedding = self.embeddings.embed_query(query)
        
        # Create and apply access filter if user is provided
        filter_dict = None
        if user:
            user_department = user.get("department")
            user_access_level = user.get("access_level", 0)
            
            if user_department and user_access_level is not None:
                filter_dict = self._create_access_filter(
                    user_department=user_department,
                    user_access_level=user_access_level
                )
                logfire.info("Applying pre-filtering to Pinecone query",
                            user_department=user_department,
                            user_access_level=user_access_level)
            else:
                logfire.warning("User provided but missing Department or access_level, skipping filter")
        
        # Build query parameters
        query_params = {
            "vector": query_embedding,
            "top_k": top_k_chunks,
            "include_metadata": True
        }
        
        # Add filter if available (Pinecone will filter BEFORE similarity search)
        if filter_dict:
            query_params["filter"] = filter_dict
            print(f"\n{'='*60}")
            print(f"PRE-FILTERING APPLIED")
            print(f"{'='*60}")
            print(f"User Department: {user.get('department')}")
            print(f"User Access Level: {user.get('access_level')}")
            
        # Retrieve top K chunks from Pinecone (with pre-filtering if filter_dict is set)
        results = self.index.query(**query_params)
        
        if not results.get("matches"):
            if filter_dict:
                print(f"No documents found matching the access filter.")
            return []
        
        # Log how many chunks were retrieved after filtering
        if filter_dict:
            print(f"Retrieved {len(results['matches'])} chunks after pre-filtering")
        
        if not results.get("matches"):
            return []
        
        # Prepare chunks for reranking
        chunks = []
        """print(f"\n{'='*60}")
        print(f"RETRIEVAL DETAILS")
        print(f"{'='*60}")
        print(f"Query: {query[:100]}..." if len(query) > 100 else f"Query: {query}")
        print(f"Initial retrieval: {len(results['matches'])} chunks retrieved")
        print(f"\nTop {min(5, len(results['matches']))} chunks (before reranking):")
        """
        for i, match in enumerate(results["matches"][:5], 1):
            doc_name = match["metadata"]["document_name"]
            score = match["score"]
            chunk_id = match["id"][:20] + "..." if len(match["id"]) > 20 else match["id"]
            print(f"  {i}. Doc: {doc_name[:30]:<30} | Score: {score:.4f} | ID: {chunk_id}")
        
        for match in results["matches"]:
            chunks.append({
                "text": match["metadata"]["text"],
                "score": match["score"],
                "chunk_id": match["id"],
                "metadata": match["metadata"],
                "document_name": match["metadata"]["document_name"]
            })
        
       
        print(f"\nReranking {len(chunks)} chunks...")
        chunks = self.rerank_chunks(query, chunks)
        
        # Check if chunks is empty after reranking
        if not chunks:
            logfire.warning("No chunks returned after reranking")
            return None
        
        # Apply reranker threshold if specified (with type safety)
        if reranker_threshold is not None:
            # Ensure threshold is a float
            try:
                threshold = float(reranker_threshold)
            except (ValueError, TypeError) as e:
                logfire.error(f"Invalid reranker_threshold type: {type(reranker_threshold)}, value: {reranker_threshold}", error=str(e))
                threshold = None
            
            if threshold is not None:
                chunks_before = len(chunks)
                
                # Filter chunks with type safety
                filtered_chunks = []
                for chunk in chunks:
                    score = chunk.get("reranker_score")
                    if score is not None:
                        try:
                            score_float = float(score)
                            if score_float >= threshold:
                                filtered_chunks.append(chunk)
                        except (ValueError, TypeError) as e:
                            logfire.warning(f"Invalid reranker_score type: {type(score)}, value: {score}", error=str(e))
                            continue
                    else:
                        logfire.warning("Chunk missing reranker_score, skipping threshold check")
                
                chunks = filtered_chunks
                chunks_after = len(chunks)
                
                if chunks_after < chunks_before:
                    logfire.info(f"Filtered {chunks_before} chunks to {chunks_after} using reranker threshold {threshold}")
                    print(f"Filtered {chunks_before} chunks to {chunks_after} using reranker threshold: {threshold}")
                
                # If no chunks pass threshold, return None to signal failure
                if not chunks:
                    logfire.warning(f"No chunks above reranker threshold {threshold}")
                    print(f"No chunks found above reranker threshold: {threshold}")
                    return None  # Return None to signal threshold not met
        
        # Keep only top rerank_k chunks
        chunks = chunks[:rerank_k]
        print(f"Reranked and kept top {len(chunks)} chunks")
        print(f"\nTop {min(5, len(chunks))} chunks (after reranking):")
        for i, chunk in enumerate(chunks[:5], 1):
            doc_name = chunk["document_name"]
            rerank_score = chunk.get("reranker_score", 0)
            orig_score = chunk.get("score", 0)
            chunk_id = chunk["chunk_id"][:20] + "..." if len(chunk["chunk_id"]) > 20 else chunk["chunk_id"]
            print(f"  {i}. Doc: {doc_name[:30]:<30} | Rerank: {rerank_score:.4f} | Original: {orig_score:.4f} | ID: {chunk_id}")
    
        return chunks
    
    def _create_access_filter(
        self,
        user_department: str,
        user_access_level: int
    ) -> Dict:
        """
        Create a Pinecone metadata filter for access control.

        Logic:
        - User access level must be >= document min_access_level
        - Document must belong to user's department OR be marked as 'All'

        Args:
            user_department (str): User's department.
            user_access_level (int): User's access level.

        Returns:
            Dict: Pinecone-compatible metadata filter.
    
        """
        filter_dict = {
                "$and": [
                    # Access level rule remains mandatory
                    {"min_access_level": {"$lte": user_access_level}},
                    {
                        "$or": [
                            # If departments list contains "all" → allow
                            {"departments": "All"},
                            # Otherwise match user's department
                            {"departments": {"$in": [user_department]}}
                        ]
                    }
                ]
            }
        return filter_dict
    
    async def generate_response_with_streaming(self, query: str, docs):
            """
            Generate a streamed SLM response using retrieved documents.

            Uses:
            - Conversation memory
            - Strict document-grounded synthesis rules
            - Async token streaming

            Args:
                query (str): User query.
                docs (List[Dict]): Retrieved document chunks.

            Yields:
                str: Incremental response tokens.
           """
            
            print("Generating final response...")
            docs = "\n\n---\n\n".join([
                    f"Relevance Score: {c.get('reranker_score'):.4f}\nText:\n{c['text']}"
                    for c in docs
                ])
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a helpful assistatn with Document Synthesis capabilites.
                Answer the users query using information explicitly present in the retrieved documents.
                Rules:
                Give clear, factual, and concise answers.
                Never mention documents, sources, retrieval, or similarity scores.
                Do not use external knowledge or hallucinate.
                If the answer is not found, respond exactly: “Sorry! I cannot help you with this” and STOP. 
                Your response should sound like a natural, helpful assistant, not a system analyzing documents. """),
                        
            
                ("human", "{input}"),
                ("human", "Documents: {docs}"),
            ])
            

            chain = prompt | self.model
            
            agent = RunnableWithMessageHistory(
                chain,
                get_memory,                         
                input_messages_key="input",
                history_messages_key="chat_history"
            )

            streamed_text = ""
            try:
                async for chunk in agent.astream(
                {"input": query, "docs": docs},
                config={"configurable": {"session_id": self.session_id}}
                ): 
                    if hasattr(chunk, 'content'):
                        delta = chunk.content or ""
                    else:
                        delta = str(chunk)
                    
                    print(f"Yielding token: {repr(delta)}")  #Debug 
                    streamed_text += delta
                    yield delta
                   
            except Exception as e:
                
                result = "Internal Server Error"
                yield result

                
    
    
                
    def generate_response(self, query: str, docs):
            """
            Generate a final non-streamed response using retrieved documents.

            Enforces:
            - Strict grounding in documents
            - No hallucinations
            - Clear fallback message if answer is missing

            Args:
                query (str): User query.
                docs (List[Dict]): Retrieved document chunks.

            Returns:
                str: Final synthesized answer.
            """
            print("Generating final response...")
            docs = "\n\n---\n\n".join([
                    f"Relevance Score: {c.get('reranker_score'):.4f}\nText:\n{c['text']}"
                    for c in docs
                ])
            
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a Document synthesis assistant.
                Given users query analyze the provided documents and generate a response based solely  on their content.
                Rules:
                - Provide factual, user friendly and concise answers.
                - Never include phrases like "in the provided documents".You should answer just like  
                a helpful AI Assistant.
                - Do not hallucinate and never answer any question from you own knowledge (e.g if asked to generate code or anything irrelevant). Only respond if you find answer in the provided documents.
                - If you don't find relevant answer for the query then strictly state: "Sorry! I cannot help you with this". STOP and do not add any further explanations
               """),
            
                ("human", "{input}"),
                ("human", "Documents: {docs}")
            ])

            chain = prompt | self.model | StrOutputParser()
            
            agent = RunnableWithMessageHistory(
                chain,
                get_memory,                         
                input_messages_key="input",
                history_messages_key="chat_history"
            )

            
           
            result = agent.invoke(
                    {"input": query, "docs": docs},
                    config={"configurable": {"session_id": self.session_id}}
                )
            print(result)
            return result
            
   
    