# Example Claude Desktop Configuration

This file shows how to configure the rowboat-mcp-http server with Claude Desktop.

## Configuration Location

- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%/Claude/claude_desktop_config.json`

## Example Configuration

```json
{
  "mcpServers": {
    "rowboat-http": {
      "command": "node",
      "args": ["/absolute/path/to/rowboat-mcp-http/dist/index.js"]
    }
  }
}
```

Replace `/absolute/path/to/rowboat-mcp-http` with the actual path where you cloned this repository.

## Example Usage in Claude

Once configured, you can ask Claude to make HTTP requests like:

- "Can you fetch the data from https://api.example.com/users?"
- "Please POST this JSON data to https://api.example.com/create"
- "Get the weather data from the API with this API key in the headers"

## Testing with MCP Inspector

For testing and debugging, you can use the MCP Inspector:

```bash
npx @modelcontextprotocol/inspector node dist/index.js
```

This will open a web interface where you can interact with the server and test the HTTP request tool.
