"""Query engine for interacting with the chatbot."""
import os
from typing import Optional, List
from difflib import SequenceMatcher
from langchain_groq import ChatGroq
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate
from langchain_community.vectorstores import Chroma
from langchain.schema import Document

from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class QueryEngine:
    """Query engine for the chatbot with improved precision."""
    
    def __init__(
        self,
        vectorstore: Chroma,
        model: str = "llama-3.3-70b-versatile",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        k: int = 5
    ):
        """Initialize the query engine.
        
        Args:
            vectorstore: ChromaDB vector store instance
            model: Groq model to use (Llama 3.3 70B)
            temperature: Temperature for response generation
            max_tokens: Maximum tokens in response
            k: Number of documents to retrieve
        """
        self.vectorstore = vectorstore
        self.k = k
        
        # Initialize LLM
        self.llm = ChatGroq(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        # Initialize memory
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
        
        # Custom prompt to avoid repetition and improve precision
        self.qa_prompt = PromptTemplate(
            input_variables=["context", "question"],
            template="""You are a technical documentation assistant. Use the following context to answer the question.

IMPORTANT INSTRUCTIONS:
- Be concise and precise
- Do not repeat information
- If the context doesn't contain the answer, say "I don't have enough information"
- Cite specific sources when possible
- Avoid generic explanations unless specifically asked
- Structure your answer clearly with bullet points when listing multiple items

Context:
{context}

Question: {question}

Answer:"""
        )
        
        # Use MMR retriever for diverse, non-redundant results
        self.retriever = self.vectorstore.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": self.k,
                "fetch_k": self.k * 3,  # Fetch 3x candidates, return k diverse ones
                "lambda_mult": 0.5  # Balance between relevance (1.0) and diversity (0.0)
            }
        )
        
        # Create retrieval chain with custom prompt
        self.chain = ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=self.retriever,
            memory=self.memory,
            return_source_documents=True,
            combine_docs_chain_kwargs={"prompt": self.qa_prompt},
            verbose=False
        )
        
        logger.info("Query engine initialized with MMR retrieval")
    
    def _deduplicate_documents(self, documents: List[Document], threshold: float = 0.8) -> List[Document]:
        """Remove duplicate or highly similar documents.
        
        Args:
            documents: List of retrieved documents
            threshold: Similarity threshold (0-1) for considering duplicates
            
        Returns:
            Deduplicated list of documents
        """
        if not documents:
            return documents
        
        unique_docs = [documents[0]]
        
        for doc in documents[1:]:
            is_duplicate = False
            for unique_doc in unique_docs:
                similarity = SequenceMatcher(
                    None, 
                    doc.page_content, 
                    unique_doc.page_content
                ).ratio()
                
                if similarity > threshold:
                    is_duplicate = True
                    logger.debug(f"Skipping duplicate doc (similarity: {similarity:.2f})")
                    break
            
            if not is_duplicate:
                unique_docs.append(doc)
        
        if len(unique_docs) < len(documents):
            logger.info(f"Deduplicated {len(documents)} docs to {len(unique_docs)}")
        
        return unique_docs
    
    def query(self, question: str) -> dict:
        """Query the chatbot with a question.
        
        Args:
            question: User's question
            
        Returns:
            Dictionary with answer and source documents
        """
        logger.info(f"Processing query: {question}")
        
        # Get chat history and query
        chat_history = self.memory.load_memory_variables({}).get("chat_history", [])
        result = self.chain({"question": question, "chat_history": chat_history})
        
        # Deduplicate source documents to remove redundant context
        source_docs = result.get("source_documents", [])
        unique_docs = self._deduplicate_documents(source_docs, threshold=0.8)
        
        # Extract unique sources
        sources = [doc.metadata.get("source", "Unknown") for doc in unique_docs]
        
        logger.info(f"Query completed with {len(unique_docs)} unique sources (from {len(source_docs)} total)")
        
        return {
            "answer": result["answer"],
            "sources": sources
        }
    
    def reset_conversation(self):
        """Reset the conversation memory."""
        self.memory.clear()
        logger.info("Conversation memory reset")
