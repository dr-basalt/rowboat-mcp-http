# rowboat-mcp-http

A Model Context Protocol (MCP) server that provides HTTP request capabilities for AI assistants like Claude, enabling them to make HTTP requests to external APIs and web services.

## Features

- **HTTP Request Tool**: Make HTTP requests with support for GET, POST, PUT, DELETE, and PATCH methods
- **Custom Headers**: Add custom HTTP headers to requests
- **Request Body**: Send data in request bodies for POST/PUT/PATCH operations
- **Timeout Control**: Configure request timeouts
- **Error Handling**: Robust error handling with descriptive messages
- **Response Details**: Get full response including status, headers, and body

## Installation

```bash
npm install
npm run build
```

## Usage

### With Claude Desktop

Add this to your Claude Desktop configuration file:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "rowboat-http": {
      "command": "node",
      "args": ["/path/to/rowboat-mcp-http/dist/index.js"]
    }
  }
}
```

### With MCP Inspector

```bash
npx @modelcontextprotocol/inspector node dist/index.js
```

## Available Tools

### http_request

Make an HTTP request to a URL.

**Parameters:**

- `url` (string, required): The URL to request
- `method` (string, optional): HTTP method - GET, POST, PUT, DELETE, or PATCH (default: GET)
- `headers` (object, optional): Custom HTTP headers as key-value pairs
- `body` (string, optional): Request body for POST/PUT/PATCH requests
- `timeout` (number, optional): Request timeout in milliseconds (default: 30000)

**Example:**

```json
{
  "url": "https://api.example.com/data",
  "method": "GET",
  "headers": {
    "Authorization": "Bearer token123",
    "Content-Type": "application/json"
  }
}
```

**Response:**

Returns a JSON object with:
- `status`: HTTP status code
- `statusText`: HTTP status message
- `headers`: Response headers
- `body`: Response body as text

## Development

### Build

```bash
npm run build
```

### Watch Mode

```bash
npm run watch
```

## Security Considerations

- This server can make requests to any URL, which could be a security risk if used with untrusted input
- Be cautious about exposing sensitive data in headers or request bodies
- Consider implementing allow/deny lists for URLs in production use
- The server includes a timeout mechanism to prevent hanging requests

## License

MIT