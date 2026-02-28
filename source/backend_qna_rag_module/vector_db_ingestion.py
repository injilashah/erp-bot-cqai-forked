import io
import os
import zipfile
from typing import List, Dict, Optional
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
)
from schemas import ValidationError,InternalServerError
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker
from langchain_pinecone import PineconeVectorStore
import tempfile
import logfire
import tiktoken
from chunking_evaluation.chunking import ClusterSemanticChunker,RecursiveTokenChunker
from schemas import AccessControl
from utils import init_embeddings
from database.connection import init_pinecone_index

class DocumentIngestionSystem:
    def __init__(self): 
        """Initialize the document ingestion system with Pinecone"""
        self.index_name = "rag-docs-semantic-chunker" 
        self.index = init_pinecone_index(index_name=self.index_name)
        logfire.info("Connected to Pinecone index", index_name=self.index_name)
        self.embeddings = init_embeddings(task_type="RETRIEVAL_DOCUMENT")
        """self.embeddings = HuggingFaceInferenceAPIEmbeddings(
            api_key=HF_TOKEN,
            model_name="Qwen/Qwen3-Embedding-0.6B"
                            )"""
        logfire.info("Embeddings initialized")
        self.vector_store = PineconeVectorStore(
            index=self.index,
            embedding=self.embeddings,
            text_key="text"
        )
        logfire.info("Vector store initialized")
        """self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=200,
            chunk_overlap=0,
             length_function=len,
             separators=["\n\n", "\n", ".", "?", "!", " ",""]
         )"""
        # self.text_splitter = SemanticChunker(
        #     embeddings=self.embeddings,
        #     breakpoint_threshold_type="percentile",  # or "standard_deviation"
        #     breakpoint_threshold_amount=95,  # percentile threshold (0-100)
        #     add_start_index=False
        # )
        # Cluster Semantic Chunker with max chunk size
        def openai_token_count(text: str) -> int:
            """Count tokens using OpenAI's tiktoken"""
            encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
            return len(encoding.encode(text))
        
        def embedding_function(texts):
            """Wrapper for embeddings to work with ClusterSemanticChunker"""
            if isinstance(texts, str):
                texts = [texts]
            return self.embeddings.embed_documents(texts)
        self.text_splitter = ClusterSemanticChunker(
            embedding_function=embedding_function,
            max_chunk_size=400,
            length_function=openai_token_count
        )
        #logfire.info("Using ClusterSemanticChunker with max_chunk_size=400")
        """self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=200,
            chunk_overlap=0,
            length_function=len,
        
         )"""
        logfire.info("DocumentIngestionSystem initialized successfully")

    def load_document_from_bytes(self, file_content: bytes, filename: str) -> List:
        
        file_extension = os.path.splitext(filename)[1].lower()

        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
                tmp_file.write(file_content)
                tmp_file_path = tmp_file.name

            try:
                if file_extension == '.pdf':
                    loader = PyPDFLoader(tmp_file_path)
                elif file_extension == '.txt':
                    loader = TextLoader(tmp_file_path)
                else:
                    raise ValidationError(f"Unsupported file type: {file_extension}")

                documents = loader.load()
                return documents

            finally:
                os.unlink(tmp_file_path)

        except Exception as e:
            logfire.error(
                "Document loading failed",
                filename=filename,
                error=str(e),
                exc_info=True
            )
            raise InternalServerError(
                "Failed to process the uploaded file due to an internal error"
            )

    def create_metadata(self, access_control, filename, chunk_text, additional_metadata=None, page_number=None):
        """Create metadata including the original text chunk"""
        metadata = {
            "text": chunk_text,  # ADD THIS LINE - stores the original text
            "document_name": filename,
            "departments":  access_control.departments,
            "min_access_level": access_control.min_access_level,
            "is_public": access_control.is_public
             }
        if page_number is not None:
            metadata["page"] = page_number
        if access_control.specific_users:
            metadata["specific_users"] = access_control.specific_users
        if additional_metadata:
            metadata.update(additional_metadata)
        return metadata

    @logfire.instrument("ingest_document")
    def ingest_document(self, file_content, filename, access_control, additional_metadata=None):
        logfire.info("Starting document ingestion",
                    filename=filename,
                    file_size=len(file_content),
                    is_public=access_control.is_public)
        try:
            documents = self.load_document_from_bytes(file_content, filename)
            if not documents:
                logfire.error("Document extraction returned empty list", filename=filename)
                raise ValidationError(
    "The uploaded file could not be processed. "
    "Please ensure the file is valid, non-empty, and in a supported format."
)
            # Merge all pages into one string
            full_text = "\n".join([doc.page_content for doc in documents])
            # ClusterSemanticChunker uses split_text method
            chunks_text = self.text_splitter.split_text(full_text)  # returns List[str]
            logfire.info("Document split into chunks",
                        filename=filename,
                        num_chunks=len(chunks_text),
                        total_text_length=len(full_text))
            def batch_iter(items, batch_size):
                for j,i in enumerate(range(0, len(items), batch_size),1):
                    print(f"Processing {j}th batch")
                    yield items[i : i + batch_size]
            all_embeddings = []
            batch_size = 5  # Adjust based on your quota
            with logfire.span("generate_embeddings", num_batches=(len(chunks_text) + batch_size - 1) // batch_size):
                for batch_num, batch in enumerate(batch_iter(chunks_text, batch_size), 1):
                    #print("###############here is the chunk content", batch)
                    logfire.debug(f"Processing batch {batch_num}", batch_size=len(batch))
                    vectors = self.embeddings.embed_documents(batch)
                    all_embeddings.extend(vectors)
            # Create Pinecone records
            records = []
            for i, (chunk_text, embedding) in enumerate(zip(chunks_text, all_embeddings)):
                metadata = self.create_metadata(
                    access_control,
                    filename,
                    chunk_text,
                    additional_metadata,
                )
                #metadata["chunk_index"] = i
                records.append({
                    "id": f"{filename}_chunk_{i}",
                    "values": embedding,
                    "metadata": metadata
                })
            # Upsert records into Pinecone
            with logfire.span("upload_to_pinecone", num_records=len(records)):
                self.vector_store.index.upsert(vectors=records,namespace="__default__")
            logfire.info("Document successfully ingested",
                        filename=filename,
                        chunks_created=len(records))
            return {
                "success": True,
                "filename": filename,
                "chunks_created": len(records),
                "document_ids": [r["id"] for r in records]
            }
        except Exception as e:
            logfire.error("Document ingestion failed",
                         filename=filename,
                         error=str(e),
                         exc_info=True)
            return {"success": False, "filename": filename, "error": str(e)}
        
    def ingest_multiple_documents(
        self,
        files: List[tuple],  # List of (file_content, filename)
        access_control: AccessControl,
        additional_metadata: Optional[Dict] = None
    ) -> Dict:
        """Ingest multiple documents with the same access control"""
        logfire.info("Starting multiple document ingestion",
                    num_files=len(files),
                    is_public=access_control.is_public)
        results = {
            "total_files": len(files),
            "successful": [],
            "failed": [],
            "total_chunks": 0
        }
        
        for file_content, filename in files:
            result = self.ingest_document(
                file_content=file_content,
                filename=filename,
                access_control=access_control,
                additional_metadata=additional_metadata
            )
            
            if result["success"]:
                results["successful"].append(filename)
                results["total_chunks"] += result["chunks_created"]
            else:
                results["failed"].append({
                    "filename": filename,
                    "error": result.get("error", "Unknown error")
                })
        
        logfire.info("Multiple document ingestion completed",
                    total_files=results["total_files"],
                    successful=len(results["successful"]),
                    failed=len(results["failed"]),
                    total_chunks=results["total_chunks"])
        
        return results

    def extract_files_from_zip(self, zip_content: bytes) -> List[tuple]:
        """Extract files from a zip folder"""
        files = []
        
        with zipfile.ZipFile(io.BytesIO(zip_content)) as zip_file:
            for file_info in zip_file.filelist:
                # Skip directories and hidden files
                if file_info.is_dir() or file_info.filename.startswith('__MACOSX'):
                    continue
                
                filename = os.path.basename(file_info.filename)
                
                # Skip hidden files
                if filename.startswith('.'):
                    continue
                
                # Check file extension
                file_extension = os.path.splitext(filename)[1].lower()
                if file_extension in ['.pdf', '.txt']:
                    file_content = zip_file.read(file_info.filename)
                    files.append((file_content, filename))
                    
        return files

    def create_access_filter(
        self,
        user_department: str,
        user_role_level: int,
        user_email: Optional[str] = None
    ) -> Dict:
        """Create a filter for querying documents based on user permissions"""
        # For Pinecone metadata filtering
        filter_dict = {
            "$or": [
                {"is_public": {"$eq": True}},
                {
                    "$and": [
                        {"departments": {"$contains": user_department}},
                        {"min_access_level": {"$lte": user_role_level}}
                    ]
                }
            ]
        }
        
        if user_email:
            filter_dict["$or"].append({"specific_users": {"$contains": user_email}})
        
        return filter_dict