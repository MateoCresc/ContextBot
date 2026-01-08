# ContextBot - Project Onboarding Assistant

An intelligent chatbot assistant that helps with code project onboarding using documentation as a knowledge base. Built with LangChain, ChromaDB, and LLMs (Groq/Google Gemini).

## Overview

ContextBot is a RAG (Retrieval-Augmented Generation) system enhanced with knowledge graph capabilities that processes project documentation and provides intelligent answers about your codebase. It includes an MCP (Model Context Protocol) server for generating new documentation based on existing knowledge.

## Requirements

### System Requirements
- Python 3.8+
- Windows/Linux/macOS
- At least 2GB RAM
- Internet connection for API calls

### API Keys
- **GROQ_API_KEY**: Required for the main chatbot (get from https://console.groq.com)
- **GEMINI_API_KEY**: Optional, if using Google Gemini models (get from https://aistudio.google.com/apikey)

### Python Dependencies
```
langchain==0.3.15
langchain-groq==0.2.1
langchain-community==0.3.15
chromadb==0.5.23
sentence-transformers==3.3.1
pypdf==3.17.4
python-dotenv==1.0.0
pyyaml==6.0.1
pydantic==2.10.5
mcp>=1.0.0
```

## Features & Functions

### Core Capabilities
- **🤖 Interactive Chatbot**: Query your documentation through a conversational interface
- **📄 Document Processing**: Automatically loads, chunks, and processes markdown files
- **🔍 Vector Search**: Uses ChromaDB with sentence transformers for semantic search
- **🧠 Knowledge Graph**: Extracts entities and relationships for enhanced querying
- **💬 Conversation Memory**: Maintains context across multiple questions
- **📚 Source Attribution**: Shows which documents were used to generate answers
- **💾 Persistent Storage**: Saves vector embeddings for quick startup

### MCP Server (Documentation Generator)
The integrated MCP server provides tools for:
- **Query Chatbot**: Ask questions through MCP protocol
- **Generate Documentation**: Create .md files from user-provided context
- **Generate from Existing**: Synthesize new docs based on existing documentation
- **List Documents**: View all available documents in the knowledge base
- **Reset Conversation**: Clear conversation history

Supports multiple documentation styles: technical, tutorial, reference, and overview.

## Setup Instructions

### 1. Environment Setup

Activate the virtual environment:
```powershell
# On Windows
.venv\Scripts\Activate.ps1

# If you get an execution policy error, run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the example environment file and add your Google Gemini API key:
```powershell
copy .env.example .env
```

Edit [.env](.env) and set your Gemini API key:
```
GEMINI_API_KEY=your-gemini-api-key-here
```

**Get your Gemini API key:**
1. Go to https://aistudio.google.com/apikey
2. Click "Create API key"
3. Copy and paste it in your .env file

### 4. Add Your Documents

Place your project README files in the [data/docs/readmes/](data/docs/readmes/) directory. The bot currently has:
- linkedin_searcher.md
- recruiting_metrics_api.md
- recruiting_metrics_functions.md
- recruiting_metrics_ui.md
- sodalert.md

You can add more `.md` files as needed.

### 5. Configure Settings (Optional)

Edit [config/config.yaml](config/config.yaml) to customize:
- Document paths
- Embedding model and chunk sizes
- LLM model and parameters
- Retrieval settings

## Usage

### Interactive Mode

Run the chatbot in interactive mode:
```powershell
python main.py
```

This will:
1. Load and process all README files (first run)
2. Create embeddings and store them in ChromaDB
3. Start an interactive chat session

Example interaction:
```
You: What is the recruiting metrics API?

Bot: The recruiting metrics API is... [answer based on your docs]

Sources: recruiting_metrics_api.md

You: How does the LinkedIn searcher work?

Bot: The LinkedIn searcher... [answer based on your docs]
```

### Commands

- Type your question normally to ask the bot
- Type `reset` to clear conversation history
- Type `quit` to exit

### Programmatic Usage

```python
from main import ContextBot

# Initialize the bot
bot = ContextBot()
bot.initialize()

# Ask questions
response = bot.ask("What projects are documented here?")
print(response["answer"])
print(response["sources"])

# Reset conversation
bot.reset()
```

## How It Works

1. **Document Loading**: Reads all `.md` files from the data directory
2. **Chunking**: Splits documents into overlapping chunks (default: 1000 chars)
3. **Embedding**: Creates vector embeddings using Google Gemini's embedding model
4. **Storage**: Persists embeddings in ChromaDB for fast retrieval
5. **Query**: When you ask a question:
   - Embeds your question
   - Finds most similar document chunks (default: top 3)
   - Sends chunks + question to Gemini for answer generation
   - Returns answer with source attribution

## Configuration

Key settings in [config/config.yaml](config/config.yaml):

- `embeddings.model`: Google embedding model (default: models/embedding-001)
- `embeddings.chunk_size`: Size of text chunks (default: 1000)
- `embeddings.chunk_overlap`: Overlap between chunks (default: 200)
- `llm.model`: Gemini model to use (default: gemini-2.0-flash-exp)
- `llm.temperature`: Response creativity (0-1, default: 0.7)
- `llm.max_tokens`: Maximum response length (default: 2048)
- `retrieval.k`: Number of documents to retrieve (default: 3)

## Troubleshooting

### Virtual Environment Not Activating
If `.venv\Scripts\Activate.ps1` fails, you may need to change PowerShell execution policy:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Import Errors
Make sure you're in the project root directory and the virtual environment is activated.

### API Key Errors
Verify your Gemini API key is correctly set in the `.env` file.

### No Documents Found
Ensure your `.md` files are in the `data/docs/readmes/` directory.

## Development

### Adding New Features

The codebase is modular:
- Modify [src/document_loader.py](src/document_loader.py) to support new file types
- Edit [src/vectorstore.py](src/vectorstore.py) to change vector store backend
- Update [src/query_engine.py](src/query_engine.py) to customize retrieval logic

### Running Tests

```powershell
pytest tests/
```

## Dependencies

- **langchain**: LLM application framework
- **langchain-google-genai**: Google Gemini AI integration
- **chromadb**: Vector database
- **pypdf**: PDF processing (for future expansion)
- **python-dotenv**: Environment variable management

## License

MIT License

## Support

For issues or questions, please open an issue in the repository.
