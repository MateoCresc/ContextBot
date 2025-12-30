"""Document loader for processing readme files."""
import os
from pathlib import Path
from typing import List
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class DocumentProcessor:
    """Process and load documents from the data directory."""
    
    def __init__(self, docs_path: str, chunk_size: int = 1000, chunk_overlap: int = 200):
        """Initialize the document processor.
        
        Args:
            docs_path: Path to the documents directory
            chunk_size: Size of text chunks for splitting
            chunk_overlap: Overlap between chunks
        """
        self.docs_path = Path(docs_path)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
        )
    
    def load_documents(self) -> List[Document]:
        """Load all markdown documents from the docs directory.
        
        Returns:
            List of processed Document objects
        """
        if not self.docs_path.exists():
            logger.error(f"Documents path does not exist: {self.docs_path}")
            return []
        
        logger.info(f"Loading documents from {self.docs_path}")
        
        # Load markdown files
        loader = DirectoryLoader(
            str(self.docs_path),
            glob="**/*.md",
            loader_cls=TextLoader,
            loader_kwargs={'encoding': 'utf-8'}
        )
        
        documents = loader.load()
        logger.info(f"Loaded {len(documents)} documents")
        
        # Split documents into chunks
        split_docs = self.text_splitter.split_documents(documents)
        logger.info(f"Split into {len(split_docs)} chunks")
        
        return split_docs
