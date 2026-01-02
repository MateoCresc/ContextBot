"""MCP Tools for Documentation Generation."""
import json
from typing import Dict, Any, List, Optional
from pathlib import Path

from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from langchain.schema import Document

from src.document_loader import DocumentProcessor
from src.vectorstore import VectorStoreManager
from src.knowledge_graph.graph_extractor import GraphExtractor
from src.knowledge_graph.hybrid_query import HybridQueryEngine
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class DocumentationTools:
    """MCP tools for documentation generation and management."""
    
    # README generation prompt template
    README_GENERATION_PROMPT = PromptTemplate(
        input_variables=["project_name", "context"],
        template="""You are a technical documentation expert. Generate a comprehensive README.md file for the following project.

Project Name: {project_name}

Context Information:
{context}

Generate a well-structured README.md with the following sections:
1. # Project Title - Clear, descriptive title
2. ## Description - Brief overview of what the project does
3. ## Technologies Used - List of technologies, frameworks, and libraries
4. ## Prerequisites - Required software, versions, and system requirements
5. ## Installation - Step-by-step setup instructions
6. ## Configuration - Environment variables and configuration files
7. ## Usage - How to run and use the application
8. ## Project Structure - Directory layout and key files
9. ## API/Services - If applicable, describe APIs or services provided
10. ## Testing - How to run tests
11. ## Contributing - Guidelines for contributors (if applicable)
12. ## License - License information (if available)

IMPORTANT:
- Use proper markdown formatting
- Be specific and actionable
- Include code examples where appropriate
- Use bullet points for lists
- Keep language clear and concise
- Base content ONLY on provided context, don't hallucinate
- If information is missing, use placeholders like `[To be added]`

README.md:
"""
    )
    
    def __init__(
        self,
        llm: ChatGroq,
        doc_processor: DocumentProcessor,
        vectorstore_manager: VectorStoreManager,
        graph_extractor: GraphExtractor,
        hybrid_engine: Optional[HybridQueryEngine] = None
    ):
        """Initialize documentation tools.
        
        Args:
            llm: Groq LLM instance
            doc_processor: Document processor for loading docs
            vectorstore_manager: Vector store manager
            graph_extractor: Knowledge graph extractor
            hybrid_engine: Optional hybrid query engine
        """
        self.llm = llm
        self.doc_processor = doc_processor
        self.vectorstore_manager = vectorstore_manager
        self.graph_extractor = graph_extractor
        self.hybrid_engine = hybrid_engine
        
        logger.info("DocumentationTools initialized")
    
    def generate_readme(
        self,
        project_name: str,
        context_sources: Optional[List[str]] = None,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate README.md file for a project.
        
        Args:
            project_name: Name of the project
            context_sources: Optional list of file paths to use as context
            output_path: Optional path to save the generated README
            
        Returns:
            Dictionary with generated content and metadata
        """
        try:
            logger.info(f"Generating README for project: {project_name}")
            
            # Gather context
            context_parts = []
            
            if context_sources:
                # Load specific files as context
                for source in context_sources:
                    try:
                        file_path = Path(source)
                        if file_path.exists():
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                                context_parts.append(f"File: {source}\n{content}")
                    except Exception as e:
                        logger.warning(f"Could not read {source}: {e}")
            else:
                # Use all available documentation
                try:
                    docs = self.doc_processor.load_documents()
                    for doc in docs[:10]:  # Limit to avoid token overflow
                        context_parts.append(f"Source: {doc.metadata.get('source', 'Unknown')}\n{doc.page_content}")
                except Exception as e:
                    logger.warning(f"Could not load documents: {e}")
            
            # Combine context
            context = "\n\n---\n\n".join(context_parts) if context_parts else "No context available"
            
            # Generate README
            prompt = self.README_GENERATION_PROMPT.format(
                project_name=project_name,
                context=context[:15000]  # Limit context to avoid token limits
            )
            
            response = self.llm.invoke(prompt)
            readme_content = response.content.strip()
            
            # Save to file if path provided
            if output_path:
                output_file = Path(output_path)
                output_file.parent.mkdir(parents=True, exist_ok=True)
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(readme_content)
                logger.info(f"README saved to {output_path}")
            
            return {
                "success": True,
                "content": readme_content,
                "project_name": project_name,
                "output_path": output_path,
                "sources_used": len(context_parts)
            }
            
        except Exception as e:
            logger.error(f"Error generating README: {e}")
            return {
                "success": False,
                "error": str(e),
                "project_name": project_name
            }
    
    def extract_documentation_entities(
        self,
        file_path: str
    ) -> Dict[str, Any]:
        """Extract structured entities from documentation file.
        
        Args:
            file_path: Path to documentation file
            
        Returns:
            Dictionary with extracted entities (technologies, services, dependencies)
        """
        try:
            logger.info(f"Extracting entities from: {file_path}")
            
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}"
                }
            
            # Use graph extractor
            extraction = self.graph_extractor.extract_from_file(file_path_obj)
            
            return {
                "success": True,
                "file": file_path,
                "repository": extraction.get("repository", "Unknown"),
                "description": extraction.get("description", ""),
                "technologies": extraction.get("technologies", []),
                "services": extraction.get("services", []),
                "dependencies": extraction.get("dependencies", []),
                "relationships": extraction.get("relationships", [])
            }
            
        except Exception as e:
            logger.error(f"Error extracting entities: {e}")
            return {
                "success": False,
                "error": str(e),
                "file": file_path
            }
    
    def query_documentation(
        self,
        question: str,
        use_hybrid: bool = True
    ) -> Dict[str, Any]:
        """Query the documentation knowledge base.
        
        Args:
            question: Natural language question
            use_hybrid: Whether to use hybrid RAG + KG query
            
        Returns:
            Dictionary with answer and sources
        """
        try:
            logger.info(f"Querying documentation: {question}")
            
            if use_hybrid and self.hybrid_engine:
                response = self.hybrid_engine.query(question)
            else:
                # Fallback to basic RAG query if hybrid not available
                logger.warning("Hybrid engine not available, using basic query")
                return {
                    "success": False,
                    "error": "Hybrid query engine not initialized"
                }
            
            return {
                "success": True,
                "question": question,
                "answer": response.get("answer", ""),
                "source_type": response.get("source", "unknown"),
                "sources": response.get("sources", []),
                "structured_data": response.get("data", {})
            }
            
        except Exception as e:
            logger.error(f"Error querying documentation: {e}")
            return {
                "success": False,
                "error": str(e),
                "question": question
            }
    
    def add_document_to_knowledge_base(
        self,
        file_path: str,
        force_reload: bool = False
    ) -> Dict[str, Any]:
        """Add a new document to the vector store knowledge base.
        
        Args:
            file_path: Path to the document to add
            force_reload: Whether to reload the entire vector store
            
        Returns:
            Dictionary with success status and metadata
        """
        try:
            logger.info(f"Adding document to knowledge base: {file_path}")
            
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                return {
                    "success": False,
                    "error": f"File not found: {file_path}"
                }
            
            # Read file content
            with open(file_path_obj, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Create document
            doc = Document(
                page_content=content,
                metadata={
                    "source": str(file_path_obj),
                    "filename": file_path_obj.name
                }
            )
            
            # Split into chunks
            chunks = self.doc_processor.text_splitter.split_documents([doc])
            
            # Add to vector store
            vectorstore = self.vectorstore_manager.load_vectorstore()
            vectorstore.add_documents(chunks)
            
            logger.info(f"Added {len(chunks)} chunks from {file_path}")
            
            return {
                "success": True,
                "file": file_path,
                "chunks_added": len(chunks),
                "message": f"Successfully added {len(chunks)} chunks to knowledge base"
            }
            
        except Exception as e:
            logger.error(f"Error adding document: {e}")
            return {
                "success": False,
                "error": str(e),
                "file": file_path
            }
    
    def list_available_documents(self) -> Dict[str, Any]:
        """List all documents currently in the knowledge base.
        
        Returns:
            Dictionary with list of document sources
        """
        try:
            logger.info("Listing available documents")
            
            # Get documents from processor
            docs_path = Path(self.doc_processor.docs_path)
            
            if not docs_path.exists():
                return {
                    "success": False,
                    "error": f"Documentation path not found: {docs_path}"
                }
            
            # Find all markdown files
            md_files = list(docs_path.glob("**/*.md"))
            txt_files = list(docs_path.glob("**/*.txt"))
            
            all_files = md_files + txt_files
            
            file_info = [
                {
                    "path": str(f),
                    "name": f.name,
                    "size": f.stat().st_size,
                    "type": f.suffix
                }
                for f in all_files
            ]
            
            return {
                "success": True,
                "total_documents": len(file_info),
                "documents": file_info
            }
            
        except Exception as e:
            logger.error(f"Error listing documents: {e}")
            return {
                "success": False,
                "error": str(e)
            }
