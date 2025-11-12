#!/usr/bin/env node

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  Tool,
} from "@modelcontextprotocol/sdk/types.js";

/**
 * HTTP request options
 */
interface HttpRequestOptions {
  url: string;
  method?: "GET" | "POST" | "PUT" | "DELETE" | "PATCH";
  headers?: Record<string, string>;
  body?: string;
  timeout?: number;
}

/**
 * HTTP response
 */
interface HttpResponse {
  status: number;
  statusText: string;
  headers: Record<string, string>;
  body: string;
}

/**
 * Make an HTTP request
 */
async function makeHttpRequest(
  options: HttpRequestOptions
): Promise<HttpResponse> {
  const { url, method = "GET", headers = {}, body, timeout = 30000 } = options;

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(url, {
      method,
      headers: {
        "User-Agent": "rowboat-mcp-http/0.1.0",
        ...headers,
      },
      body: body,
      signal: controller.signal,
    });

    const responseBody = await response.text();
    const responseHeaders: Record<string, string> = {};
    response.headers.forEach((value, key) => {
      responseHeaders[key] = value;
    });

    return {
      status: response.status,
      statusText: response.statusText,
      headers: responseHeaders,
      body: responseBody,
    };
  } finally {
    clearTimeout(timeoutId);
  }
}

/**
 * Validate URL
 */
function isValidUrl(urlString: string): boolean {
  try {
    new URL(urlString);
    return true;
  } catch {
    return false;
  }
}

/**
 * Main server implementation
 */
const server = new Server(
  {
    name: "rowboat-mcp-http",
    version: "0.1.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

/**
 * List available tools
 */
server.setRequestHandler(ListToolsRequestSchema, async () => {
  const tools: Tool[] = [
    {
      name: "http_request",
      description:
        "Make an HTTP request to a URL. Supports GET, POST, PUT, DELETE, and PATCH methods. Returns the response status, headers, and body.",
      inputSchema: {
        type: "object",
        properties: {
          url: {
            type: "string",
            description: "The URL to request",
          },
          method: {
            type: "string",
            enum: ["GET", "POST", "PUT", "DELETE", "PATCH"],
            description: "The HTTP method to use (default: GET)",
            default: "GET",
          },
          headers: {
            type: "object",
            description:
              "Optional HTTP headers as key-value pairs",
            additionalProperties: {
              type: "string",
            },
          },
          body: {
            type: "string",
            description:
              "Optional request body (for POST, PUT, PATCH requests)",
          },
          timeout: {
            type: "number",
            description: "Request timeout in milliseconds (default: 30000)",
            default: 30000,
          },
        },
        required: ["url"],
      },
    },
  ];

  return { tools };
});

/**
 * Handle tool calls
 */
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  if (request.params.name === "http_request") {
    const args = request.params.arguments as any;

    // Validate URL
    if (!args.url || typeof args.url !== "string") {
      throw new Error("URL is required and must be a string");
    }

    if (!isValidUrl(args.url)) {
      throw new Error("Invalid URL format");
    }

    // Validate method
    const validMethods = ["GET", "POST", "PUT", "DELETE", "PATCH"];
    const method = (args.method || "GET").toUpperCase();
    if (!validMethods.includes(method)) {
      throw new Error(
        `Invalid HTTP method. Must be one of: ${validMethods.join(", ")}`
      );
    }

    // Validate headers
    let headers: Record<string, string> = {};
    if (args.headers) {
      if (typeof args.headers !== "object" || Array.isArray(args.headers)) {
        throw new Error("Headers must be an object");
      }
      headers = args.headers;
    }

    // Validate body
    let body: string | undefined;
    if (args.body !== undefined) {
      if (typeof args.body !== "string") {
        throw new Error("Body must be a string");
      }
      body = args.body;
    }

    // Validate timeout
    let timeout = 30000;
    if (args.timeout !== undefined) {
      if (typeof args.timeout !== "number" || args.timeout <= 0) {
        throw new Error("Timeout must be a positive number");
      }
      timeout = args.timeout;
    }

    try {
      const response = await makeHttpRequest({
        url: args.url,
        method: method as any,
        headers,
        body,
        timeout,
      });

      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(response, null, 2),
          },
        ],
      };
    } catch (error) {
      if (error instanceof Error) {
        if (error.name === "AbortError") {
          throw new Error(`Request timeout after ${timeout}ms`);
        }
        throw new Error(`HTTP request failed: ${error.message}`);
      }
      throw new Error("HTTP request failed with unknown error");
    }
  }

  throw new Error(`Unknown tool: ${request.params.name}`);
});

/**
 * Start the server
 */
async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Rowboat MCP HTTP server running on stdio");
}

main().catch((error) => {
  console.error("Fatal error:", error);
  process.exit(1);
});
