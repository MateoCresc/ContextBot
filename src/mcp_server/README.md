# ContextBot MCP Server

An MCP (Model Context Protocol) server that provides tools to interact with the ContextBot chatbot and generate documentation.

## Features

### Available Tools

1. **query_chatbot** - Query the chatbot with questions about your documented projects
   - Returns answers based on the knowledge base
   - Supports both RAG and knowledge graph queries
   - Provides source attribution

2. **generate_documentation** - Generate new markdown documentation from user-provided context
   - Creates structured .md files
   - Supports code examples
   - Saves to `data/generated/` directory

3. **generate_from_existing** - Generate documentation based on existing docs in the knowledge base
   - Synthesizes information from multiple sources
   - Multiple styles: technical, tutorial, reference, overview
   - Automatically cites source documents

4. **list_documents** - List all documents in the knowledge base

5. **reset_conversation** - Reset the chatbot's conversation history

## Installation

1. **Install MCP dependencies:**
```powershell
pip install -r requirements.txt
```

2. **Ensure your environment is configured:**
   - Set `GROQ_API_KEY` in your `.env` file
   - Ensure documents are in `data/docs/readmes/`
   - Vector store should be initialized (run `python main.py` once)

## Running the MCP Server

### Standalone Mode

Run the server directly:
```powershell
python -m src.mcp_server.server
```

### Claude Desktop Integration

Add to your Claude Desktop configuration file:

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "contextbot": {
      "command": "python",
      "args": [
        "-m",
        "src.mcp_server.server"
      ],
      "cwd": "C:\\Users\\matuc\\OneDrive\\Desktop\\Challenge\\ContextBot\\agent",
      "env": {
        "GROQ_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

**Note:** Update the `cwd` path to match your actual project location.

### With Virtual Environment

If using a virtual environment:

```json
{
  "mcpServers": {
    "contextbot": {
      "command": "C:\\Users\\matuc\\OneDrive\\Desktop\\Challenge\\ContextBot\\agent\\.venv\\Scripts\\python.exe",
      "args": [
        "-m",
        "src.mcp_server.server"
      ],
      "cwd": "C:\\Users\\matuc\\OneDrive\\Desktop\\Challenge\\ContextBot\\agent"
    }
  }
}
```

## Usage Examples

### Querying the Chatbot

```
Use the query_chatbot tool to ask:
"What is the recruiting metrics API?"
```

### Generating Documentation from Context

```
Use generate_documentation with:
- Topic: "API Authentication Guide"
- Context: "Our API uses JWT tokens. Users must include the token in the Authorization header as 'Bearer <token>'. Tokens expire after 24 hours."
- Output path: "auth_guide.md"
```

This will create `data/generated/auth_guide.md` with formatted documentation.

### Generating from Existing Docs

```
Use generate_from_existing with:
- Topic: "Complete Recruiting Platform Overview"
- Reference topics: ["recruiting metrics", "LinkedIn searcher", "API"]
- Style: "overview"
```

This will synthesize information from multiple existing documents.

## Output

Generated documentation is saved to:
```
data/generated/
```

Each file includes:
- Metadata header (as HTML comment)
- Generation timestamp
- Source references (if generated from existing docs)
- Properly formatted markdown content

## Architecture

```
src/mcp_server/
├── __init__.py           # Package exports
├── server.py             # Main MCP server implementation
└── doc_generator.py      # Documentation generation logic
```

### Key Components

- **ContextBotMCPServer**: Main server class that handles MCP protocol
- **DocumentationGenerator**: Generates markdown documentation using the LLM
- Integration with existing ContextBot components (query engine, vector store, knowledge graph)

## Troubleshooting

### Server won't start
- Ensure `GROQ_API_KEY` is set in environment or `.env` file
- Check that all dependencies are installed: `pip install -r requirements.txt`
- Verify the vector store exists (run `python main.py` once to initialize)

### Documentation generation fails
- Check that the output directory `data/generated/` is writable
- Verify the LLM is properly configured in `config/config.yaml`
- Ensure there's content in the knowledge base

### Claude Desktop integration issues
- Verify the `cwd` path in config matches your project location
- Check Claude Desktop logs: `%APPDATA%\Claude\logs`
- Ensure Python path is correct (use absolute path to python.exe)
- Restart Claude Desktop after configuration changes

## Development

### Adding New Tools

To add a new tool to the MCP server:

1. Add the tool definition in `_register_handlers()` under `@self.server.list_tools()`
2. Implement the handler method in the server class
3. Add the tool call in `@self.server.call_tool()`

### Extending Documentation Generation

The `DocumentationGenerator` class can be extended with new methods for different documentation types:

```python
async def generate_custom_doc(self, params):
    # Your custom generation logic
    pass
```

## Related Files

- [main.py](../../../main.py) - Main chatbot application
- [config.yaml](../../../config/config.yaml) - Configuration
- [README.md](../../../README.md) - Main project documentation
