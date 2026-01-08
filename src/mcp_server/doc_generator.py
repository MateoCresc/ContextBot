"""Documentation Generator Module.

Generates markdown documentation using the chatbot's knowledge base.
"""
from typing import List, Optional
from pathlib import Path
from datetime import datetime
import re

from langchain_groq import ChatGroq

from ..utils.logger import setup_logger


logger = setup_logger("doc_generator")


class DocumentationGenerator:
    """Generates documentation using the chatbot's knowledge."""
    
    def __init__(self, query_engine, config: dict):
        """Initialize the documentation generator.
        
        Args:
            query_engine: The QueryEngine instance
            config: Configuration dictionary
        """
        self.query_engine = query_engine
        self.config = config
        
        # Initialize LLM for generation
        self.llm = ChatGroq(
            model=config["llm"]["model"],
            temperature=0.7,  # Higher for more creative documentation
            max_tokens=config["llm"]["max_tokens"]
        )
    
    async def generate_from_context(
        self,
        topic: str,
        context: str,
        include_examples: bool = True
    ) -> str:
        """Generate documentation from user-provided context.
        
        Args:
            topic: Main topic/title for the documentation
            context: Context or information to document
            include_examples: Whether to include code examples
            
        Returns:
            Generated markdown content
        """
        logger.info(f"Generating documentation for topic: {topic}")
        
        # Create prompt for documentation generation
        prompt = f"""Generate comprehensive markdown documentation for the following topic.

Topic: {topic}

Context/Information:
{context}

Requirements:
- Use proper markdown formatting with headers, lists, and code blocks
- Include a clear introduction and overview
- Organize information logically with appropriate sections
- {"Include code examples if applicable" if include_examples else "Focus on conceptual explanations"}
- Add a table of contents if the documentation is long
- Use bullet points and numbered lists where appropriate
- Include any relevant technical details

Generate the complete markdown documentation:"""
        
        # Generate documentation
        response = await self.llm.ainvoke(prompt)
        doc_content = response.content
        
        # Add metadata header
        metadata = self._generate_metadata(topic, "user_context")
        final_content = f"{metadata}\n\n{doc_content}"
        
        return final_content
    
    async def generate_from_existing(
        self,
        topic: str,
        reference_topics: List[str],
        style: str = "technical"
    ) -> str:
        """Generate documentation based on existing documentation.
        
        Args:
            topic: Topic for the new documentation
            reference_topics: Topics to search in existing docs
            style: Style of documentation (technical, tutorial, reference, overview)
            
        Returns:
            Generated markdown content
        """
        logger.info(f"Generating documentation from existing docs: {topic}")
        
        # Query existing documentation for each reference topic
        reference_content = []
        for ref_topic in reference_topics:
            query_result = self.query_engine.query(
                f"Provide detailed information about {ref_topic}"
            )
            reference_content.append({
                'topic': ref_topic,
                'content': query_result['answer'],
                'sources': query_result.get('sources', [])
            })
        
        # Combine reference content
        combined_context = "\n\n".join([
            f"### {ref['topic']}\n{ref['content']}\nSources: {', '.join(ref['sources'])}"
            for ref in reference_content
        ])
        
        # Create prompt based on style
        style_instructions = {
            'technical': "Focus on technical details, architecture, and implementation specifics.",
            'tutorial': "Create a step-by-step tutorial with examples and explanations.",
            'reference': "Generate a comprehensive reference guide with all details.",
            'overview': "Provide a high-level overview suitable for newcomers."
        }
        
        prompt = f"""Generate comprehensive markdown documentation for the following topic based on existing documentation.

Topic: {topic}
Style: {style}

Style Instructions: {style_instructions.get(style, style_instructions['technical'])}

Reference Documentation:
{combined_context}

Requirements:
- Synthesize information from the reference documentation
- Use proper markdown formatting
- Create a cohesive document that flows naturally
- Include a table of contents for longer documents
- Cite or reference related topics when relevant
- Add clear section headers
- Use code blocks, lists, and tables as appropriate
- Ensure technical accuracy based on the reference material

Generate the complete markdown documentation:"""
        
        # Generate documentation
        response = await self.llm.ainvoke(prompt)
        doc_content = response.content
        
        # Add metadata header with source references
        sources = set()
        for ref in reference_content:
            sources.update(ref['sources'])
        
        metadata = self._generate_metadata(
            topic,
            "existing_docs",
            reference_topics=reference_topics,
            sources=list(sources)
        )
        
        final_content = f"{metadata}\n\n{doc_content}"
        
        return final_content
    
    def _generate_metadata(
        self,
        topic: str,
        generation_type: str,
        reference_topics: Optional[List[str]] = None,
        sources: Optional[List[str]] = None
    ) -> str:
        """Generate metadata header for documentation.
        
        Args:
            topic: Document topic
            generation_type: Type of generation (user_context, existing_docs)
            reference_topics: Reference topics used
            sources: Source documents
            
        Returns:
            Formatted metadata as markdown comment
        """
        metadata = [
            "<!--",
            f"Generated by ContextBot MCP Server",
            f"Topic: {topic}",
            f"Generation Type: {generation_type}",
            f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ]
        
        if reference_topics:
            metadata.append(f"Reference Topics: {', '.join(reference_topics)}")
        
        if sources:
            metadata.append(f"Sources: {', '.join(sources)}")
        
        metadata.append("-->")
        
        return "\n".join(metadata)
    
    def extract_code_blocks(self, text: str) -> List[dict]:
        """Extract code blocks from text.
        
        Args:
            text: Text containing code blocks
            
        Returns:
            List of code blocks with language and content
        """
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.finditer(pattern, text, re.DOTALL)
        
        code_blocks = []
        for match in matches:
            language = match.group(1) or 'text'
            code = match.group(2).strip()
            code_blocks.append({
                'language': language,
                'code': code
            })
        
        return code_blocks
