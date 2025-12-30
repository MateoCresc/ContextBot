"""Vector store manager for ChromaDB."""
import os
from typing import List, Optional
from pathlib import Path
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document

# Disable ChromaDB telemetry
os.environ["ANONYMIZED_TELEMETRY"] = "False"

from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class VectorStoreManager:
    """Manage ChromaDB vector store for document embeddings."""
    
    def __init__(
        self,
        persist_directory: str = "./chroma_db",
        collection_name: str = "project_docs",
        embedding_model: str = "all-MiniLM-L6-v2"
    ):
        """Initialize the vector store manager.
        
        Args:
            persist_directory: Directory to persist ChromaDB data
            collection_name: Name of the collection
            embedding_model: HuggingFace embedding model to use (local, free)
        """
        self.persist_directory = Path(persist_directory)
        self.collection_name = collection_name
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        self.vectorstore: Optional[Chroma] = None
    
    def create_vectorstore(self, documents: List[Document]) -> Chroma:
        """Create a new vector store from documents.
        
        Args:
            documents: List of Document objects to embed
            
        Returns:
            Chroma vector store instance
        """
        logger.info(f"Creating vector store with {len(documents)} documents")
        
        self.vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            collection_name=self.collection_name,
            persist_directory=str(self.persist_directory)
        )
        
        logger.info("Vector store created and persisted")
        return self.vectorstore
    
    def load_vectorstore(self) -> Chroma:
        """Load existing vector store from disk.
        
        Returns:
            Chroma vector store instance
        """
        if not self.persist_directory.exists():
            logger.error(f"Vector store directory does not exist: {self.persist_directory}")
            raise FileNotFoundError(f"Vector store not found at {self.persist_directory}")
        
        logger.info("Loading existing vector store")
        self.vectorstore = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
            persist_directory=str(self.persist_directory)
        )
        
        return self.vectorstore
    
    def get_or_create_vectorstore(self, documents: Optional[List[Document]] = None) -> Chroma:
        """Get existing vector store or create new one.
        
        Args:
            documents: Documents to use if creating new store
            
        Returns:
            Chroma vector store instance
        """
        try:
            return self.load_vectorstore()
        except FileNotFoundError:
            if documents is None:
                raise ValueError("Documents required to create new vector store")
            return self.create_vectorstore(documents)
