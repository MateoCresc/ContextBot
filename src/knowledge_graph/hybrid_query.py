"""Hybrid query engine combining RAG and Knowledge Graph."""
from typing import Dict, Any, Optional, List
from pathlib import Path

from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
import networkx as nx

from src.knowledge_graph.graph_query import KnowledgeGraphQuery
from src.utils.logger import setup_logger


logger = setup_logger(__name__)


class HybridQueryEngine:
    """Route queries between RAG, Knowledge Graph, and hybrid approaches."""
    
    # Keywords that indicate structured queries (best for KG)
    STRUCTURED_KEYWORDS = {
        'technology', 'technologies', 'tech', 'stack',
        'dependency', 'dependencies', 'depend', 'package', 'library',
        'service', 'services', 'api', 'endpoint',
        'repository', 'repositories', 'repo', 'repos', 'project', 'projects',
        'use', 'uses', 'using', 'used by',
        'connect', 'connection', 'related',
        'what technologies', 'which technologies',
        'what dependencies', 'which dependencies',
        'what services', 'which services',
        'what projects', 'which projects'
    }
    
    def __init__(
        self,
        rag_chain: ConversationalRetrievalChain,
        kg_query: KnowledgeGraphQuery,
        memory: ConversationBufferMemory
    ):
        """Initialize hybrid query engine.
        
        Args:
            rag_chain: Conversational retrieval chain for semantic queries
            kg_query: Knowledge graph query engine for structured queries
            memory: Conversation memory
        """
        self.rag_chain = rag_chain
        self.kg_query = kg_query
        self.memory = memory
        logger.info("HybridQueryEngine initialized")
    
    def classify_query(self, question: str) -> str:
        """Classify query type based on content.
        
        Args:
            question: User question
            
        Returns:
            'kg' for structured, 'rag' for semantic, 'hybrid' for both
        """
        question_lower = question.lower()
        
        # Check for structured query keywords
        has_structured = any(keyword in question_lower for keyword in self.STRUCTURED_KEYWORDS)
        
        # Check for semantic query patterns (how, why, explain)
        has_semantic = any(word in question_lower for word in ['how', 'why', 'explain', 'describe', 'what is'])
        
        if has_structured and not has_semantic:
            return 'kg'
        elif has_semantic and not has_structured:
            return 'rag'
        else:
            return 'hybrid'
    
    def query_kg(self, question: str) -> Dict[str, Any]:
        """Query knowledge graph for structured information.
        
        Args:
            question: User question
            
        Returns:
            Dictionary with KG results
        """
        question_lower = question.lower()
        results = {
            'source': 'knowledge_graph',
            'answer': '',
            'data': {}
        }
        
        # Try to extract repository name from question
        repos = self.kg_query.get_all_repositories()
        mentioned_repos = [repo for repo in repos if repo.lower() in question_lower]
        
        # Query patterns
        if any(word in question_lower for word in ['technologies', 'tech', 'stack']):
            if mentioned_repos:
                # Technologies for specific repo
                repo = mentioned_repos[0]
                techs = self.kg_query.get_technologies(repo)
                results['data']['technologies'] = techs
                results['answer'] = f"{repo} uses: {', '.join(techs) if techs else 'No technologies found'}"
            else:
                # All technologies
                all_techs = self.kg_query.get_all_technologies()
                results['data']['technologies'] = all_techs
                results['answer'] = f"Technologies in the system: {', '.join(all_techs)}"
        
        elif any(word in question_lower for word in ['dependencies', 'depend', 'package']):
            if mentioned_repos:
                repo = mentioned_repos[0]
                deps = self.kg_query.get_dependencies(repo)
                results['data']['dependencies'] = deps
                results['answer'] = f"{repo} depends on: {', '.join(deps) if deps else 'No dependencies found'}"
            else:
                all_deps = self.kg_query.get_all_dependencies()
                results['data']['dependencies'] = all_deps
                results['answer'] = f"Dependencies in the system: {', '.join(all_deps)}"
        
        elif any(word in question_lower for word in ['services', 'service', 'api']):
            if mentioned_repos:
                repo = mentioned_repos[0]
                services = self.kg_query.get_services(repo)
                results['data']['services'] = services
                results['answer'] = f"{repo} provides: {', '.join(services) if services else 'No services found'}"
        
        elif any(word in question_lower for word in ['projects', 'repositories', 'repos']):
            # Extract technology name if asking "which projects use X"
            for tech in self.kg_query.get_all_technologies():
                if tech.lower() in question_lower:
                    repos_using = self.kg_query.get_repos_using_tech(tech)
                    results['data']['repositories'] = repos_using
                    results['answer'] = f"Projects using {tech}: {', '.join(repos_using) if repos_using else 'None found'}"
                    break
            else:
                # List all repos
                all_repos = self.kg_query.get_all_repositories()
                results['data']['repositories'] = all_repos
                results['answer'] = f"Repositories: {', '.join(all_repos)}"
        
        elif mentioned_repos:
            # General info about a repository
            repo = mentioned_repos[0]
            stack = self.kg_query.get_tech_stack_summary(repo)
            results['data'] = stack
            
            parts = [f"**{repo}**"]
            if stack['technologies']:
                parts.append(f"Technologies: {', '.join(stack['technologies'])}")
            if stack['services']:
                parts.append(f"Services: {', '.join(stack['services'])}")
            if stack['dependencies']:
                parts.append(f"Dependencies: {', '.join(stack['dependencies'])}")
            
            results['answer'] = '\n'.join(parts)
        
        if not results['answer']:
            results['answer'] = "I couldn't find specific structured information for that query."
        
        return results
    
    def query_rag(self, question: str) -> Dict[str, Any]:
        """Query RAG for semantic information.
        
        Args:
            question: User question
            
        Returns:
            Dictionary with RAG results
        """
        chat_history = self.memory.load_memory_variables({}).get('chat_history', [])
        response = self.rag_chain.invoke({"question": question, "chat_history": chat_history})
        
        return {
            'source': 'rag',
            'answer': response['answer'],
            'source_documents': response.get('source_documents', [])
        }
    
    def query_hybrid(self, question: str) -> Dict[str, Any]:
        """Combine KG and RAG for comprehensive answer.
        
        Args:
            question: User question
            
        Returns:
            Dictionary with hybrid results
        """
        # Get both KG and RAG results
        kg_results = self.query_kg(question)
        rag_results = self.query_rag(question)
        
        # Combine answers
        combined_answer = f"{kg_results['answer']}\n\n{rag_results['answer']}"
        
        return {
            'source': 'hybrid',
            'answer': combined_answer,
            'kg_data': kg_results.get('data', {}),
            'source_documents': rag_results.get('source_documents', [])
        }
    
    def query(self, question: str) -> Dict[str, Any]:
        """Main query method with automatic routing.
        
        Args:
            question: User question
            
        Returns:
            Query results with answer and metadata
        """
        query_type = self.classify_query(question)
        logger.info(f"Query classified as: {query_type}")
        
        if query_type == 'kg':
            return self.query_kg(question)
        elif query_type == 'rag':
            return self.query_rag(question)
        else:
            return self.query_hybrid(question)
