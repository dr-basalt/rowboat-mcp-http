#!/usr/bin/env node

/**
 * Example test script for the rowboat-mcp-http server
 * 
 * This script demonstrates how to interact with the MCP server
 * by sending JSON-RPC messages via stdin/stdout.
 */

import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Start the server process
const serverPath = join(__dirname, '../dist/index.js');
const server = spawn('node', [serverPath], {
  stdio: ['pipe', 'pipe', 'pipe']
});

let responseBuffer = '';

server.stdout.on('data', (data) => {
  responseBuffer += data.toString();
  const lines = responseBuffer.split('\n');
  
  // Process complete JSON-RPC messages
  for (let i = 0; i < lines.length - 1; i++) {
    const line = lines[i].trim();
    if (line && line.startsWith('{')) {
      try {
        const message = JSON.parse(line);
        console.log('Received:', JSON.stringify(message, null, 2));
      } catch (e) {
        // Not a complete JSON message yet
      }
    }
  }
  
  responseBuffer = lines[lines.length - 1];
});

server.stderr.on('data', (data) => {
  console.error('Server log:', data.toString());
});

server.on('close', (code) => {
  console.log(`Server exited with code ${code}`);
});

// Send messages to the server
function send(message) {
  console.log('Sending:', JSON.stringify(message, null, 2));
  server.stdin.write(JSON.stringify(message) + '\n');
}

// Initialize the connection
send({
  jsonrpc: '2.0',
  id: 1,
  method: 'initialize',
  params: {
    protocolVersion: '2024-11-05',
    capabilities: {},
    clientInfo: {
      name: 'example-client',
      version: '1.0.0'
    }
  }
});

// Wait a bit, then list tools
setTimeout(() => {
  send({
    jsonrpc: '2.0',
    id: 2,
    method: 'tools/list',
    params: {}
  });
}, 1000);

// Wait a bit more, then make a test HTTP request
// Note: This example uses a public test API
setTimeout(() => {
  send({
    jsonrpc: '2.0',
    id: 3,
    method: 'tools/call',
    params: {
      name: 'http_request',
      arguments: {
        url: 'https://httpbin.org/get',
        method: 'GET',
        headers: {
          'User-Agent': 'rowboat-mcp-http-example/1.0'
        }
      }
    }
  });
}, 2000);

// Clean up after 5 seconds
setTimeout(() => {
  server.kill();
  process.exit(0);
}, 5000);
