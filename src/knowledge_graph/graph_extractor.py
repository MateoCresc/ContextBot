"""Extract entities and relationships from README documents using LLM."""
import json
import re
from typing import Dict, List, Any
from pathlib import Path
from langchain_groq import ChatGroq

from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class GraphExtractor:
    """Extract structured knowledge from documents using LLM."""
    
    # Extraction prompt template
    EXTRACTION_PROMPT = """You are a knowledge extraction assistant. Analyze this README document and extract structured information.

README Content:
{content}

Extract the following information and return ONLY valid JSON (no markdown, no extra text):

{{
  "repository": "name_of_the_repository",
  "description": "brief description of what this project does",
  "technologies": ["Python", "React", "FastAPI", "etc"],
  "services": ["REST API", "Database", "Cache", "Authentication", "etc"],
  "dependencies": ["langchain", "fastapi", "postgresql", "etc"],
  "relationships": [
    {{"source": "repository_name", "target": "Python", "type": "USES_TECH"}},
    {{"source": "repository_name", "target": "fastapi", "type": "DEPENDS_ON"}},
    {{"source": "repository_name", "target": "REST API", "type": "PROVIDES"}},
    {{"source": "REST API", "target": "FastAPI", "type": "BUILT_WITH"}}
  ]
}}

Rules:
- Extract only factual information from the document
- Technologies: programming languages, frameworks, libraries mentioned
- Services: types of services provided (API, Database, etc)
- Dependencies: specific packages/libraries used
- Relationships: connections between entities
- Use consistent naming (capitalize technologies properly)
- Return ONLY the JSON object, nothing else

JSON:"""

    def __init__(self, api_key: str = None):
        """Initialize the graph extractor.
        
        Args:
            api_key: Groq API key (optional, uses env var if not provided)
        """
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0.1,  # Low temperature for structured extraction
            max_tokens=2048
        )
        logger.info("GraphExtractor initialized")
    
    def extract_from_text(self, content: str, filename: str = "unknown") -> Dict[str, Any]:
        """Extract entities and relationships from text content.
        
        Args:
            content: Text content to extract from
            filename: Name of the source file (for context)
            
        Returns:
            Dictionary with extracted entities and relationships
        """
        logger.info(f"Extracting entities from: {filename}")
        
        try:
            # Prepare prompt
            prompt = self.EXTRACTION_PROMPT.format(content=content)
            
            # Call LLM
            response = self.llm.invoke(prompt)
            response_text = response.content.strip()
            
            # Clean response - remove markdown code blocks if present
            response_text = re.sub(r'^```json\s*', '', response_text)
            response_text = re.sub(r'\s*```$', '', response_text)
            response_text = response_text.strip()
            
            # Parse JSON
            try:
                extracted_data = json.loads(response_text)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON from LLM response: {e}")
                logger.error(f"Response was: {response_text[:1000]}")
                
                # Try to extract JSON from response even if malformed
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    try:
                        extracted_data = json.loads(json_match.group(0))
                        logger.info("Successfully extracted JSON from malformed response")
                    except:
                        return self._create_empty_extraction(filename)
                else:
                    return self._create_empty_extraction(filename)
            
            # Validate and clean data
            extracted_data = self._validate_extraction(extracted_data, filename)
            
            logger.info(f"Successfully extracted {len(extracted_data.get('technologies', []))} technologies, "
                       f"{len(extracted_data.get('dependencies', []))} dependencies")
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Error extracting from {filename}: {e}")
            return self._create_empty_extraction(filename)
    
    def extract_from_file(self, filepath: Path) -> Dict[str, Any]:
        """Extract entities from a README file.
        
        Args:
            filepath: Path to the README file
            
        Returns:
            Dictionary with extracted entities and relationships
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return self.extract_from_text(content, filepath.name)
            
        except Exception as e:
            logger.error(f"Error reading file {filepath}: {e}")
            return self._create_empty_extraction(filepath.name)
    
    def extract_from_directory(self, directory: Path) -> List[Dict[str, Any]]:
        """Extract entities from all README files in a directory.
        
        Args:
            directory: Path to directory containing README files
            
        Returns:
            List of extraction results
        """
        logger.info(f"Extracting from directory: {directory}")
        
        results = []
        
        # Find all .md files
        md_files = list(directory.rglob("*.md"))
        logger.info(f"Found {len(md_files)} markdown files")
        
        for filepath in md_files:
            logger.info(f"Processing: {filepath.name}")
            extraction = self.extract_from_file(filepath)
            
            # Add source metadata
            extraction['source_file'] = str(filepath)
            extraction['source_name'] = filepath.stem
            
            results.append(extraction)
        
        logger.info(f"Completed extraction from {len(results)} files")
        return results
    
    def _validate_extraction(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """Validate and clean extracted data.
        
        Args:
            data: Raw extracted data
            filename: Source filename
            
        Returns:
            Validated and cleaned data
        """
        # Ensure required fields exist
        required_fields = ['repository', 'technologies', 'services', 'dependencies', 'relationships']
        for field in required_fields:
            if field not in data:
                data[field] = [] if field != 'repository' else filename.replace('.md', '')
        
        # Clean and deduplicate lists
        if isinstance(data.get('technologies'), list):
            data['technologies'] = list(set(t.strip() for t in data['technologies'] if t))
        
        if isinstance(data.get('services'), list):
            data['services'] = list(set(s.strip() for s in data['services'] if s))
        
        if isinstance(data.get('dependencies'), list):
            data['dependencies'] = list(set(d.strip() for d in data['dependencies'] if d))
        
        # Validate relationships
        if isinstance(data.get('relationships'), list):
            valid_relationships = []
            for rel in data['relationships']:
                if isinstance(rel, dict) and 'source' in rel and 'target' in rel and 'type' in rel:
                    valid_relationships.append(rel)
            data['relationships'] = valid_relationships
        
        return data
    
    def _create_empty_extraction(self, filename: str) -> Dict[str, Any]:
        """Create empty extraction result for failed extractions.
        
        Args:
            filename: Source filename
            
        Returns:
            Empty extraction structure
        """
        return {
            'repository': filename.replace('.md', ''),
            'description': '',
            'technologies': [],
            'services': [],
            'dependencies': [],
            'relationships': [],
            'extraction_failed': True
        }
    
    def save_extractions(self, extractions: List[Dict[str, Any]], output_path: Path):
        """Save extraction results to JSON file.
        
        Args:
            extractions: List of extraction results
            output_path: Path to save JSON file
        """
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(extractions, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved {len(extractions)} extractions to {output_path}")
            
        except Exception as e:
            logger.error(f"Error saving extractions: {e}")
