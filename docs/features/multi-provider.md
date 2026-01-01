# Multi-Provider Implementation

This document describes the multi-provider architecture implemented in `auto-code`, enabling support for different LLM providers through a unified interface.

## Overview

The system uses a provider abstraction layer to decouple the core agent logic from provider-specific SDKs. Currently, two providers are supported:

1.  **Claude**: Uses the [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk).
2.  **Google**: Uses the [Google Agent Development Kit (ADK)](https://github.com/google-gemini/google-adk).

## Provider Architecture

All providers implement the `BaseProvider` abstract class (`src/autonomous_coding/providers/base.py`), which defines a standard interface for:

*   Authentication validation
*   Session initialization
*   Prompt execution (streaming events)
*   Resource cleanup (MCP servers, connections)

## Google ADK Challenges & Implementation

Implementing the Google provider presented several significant challenges compared to the Claude Agent SDK:

### 1. Lack of Built-in File Tools
Unlike the Claude Agent SDK, which provides high-quality built-in tools for file operations (Read, Write, Edit, etc.) that are already optimized for agentic use, the Google ADK requires manual implementation of all tools.

*   **Impact**: We had to implement a complete set of file system and bash tools specifically for the Google provider (`src/autonomous_coding/providers/tools/`).
*   **Maintenance**: Any improvement to the Claude SDK's built-in tools must be manually ported to our custom implementations for Google.

### 2. Complex Event Structure
The Google ADK's event stream structure is significantly more complex and nested than the Claude SDK. Handling text chunks, tool calls, and tool results requires deep traversal of response objects (`event.content.parts[]`).

### 3. Versioned Signature Variations
The Google ADK's `before_tool_callback` (used for security validation) has changed its signature across versions. We had to implement a flexible callback that handles multiple parameter sets (`args` vs `tool_input`, `callback_context` vs `tool_context`) to ensure compatibility.

### 4. Import Path Instability
Several ADK components moved between versions (e.g., `StdioServerParameters`, `FunctionTool`). This required trial-and-error to find the correct stable import paths for the current version.

### 5. Subprocess Execution Conflicts
The Google ADK's internal execution model occasionally conflicts with high-frequency tool calls when using async subprocesses. We had to switch the Bash tool to synchronous execution within the provider to maintain stability.

## Provider Limitations

### Google Provider (Gemini via ADK)
*   **No 'Thinking' Mode**: Unlike Claude 3.7 Sonnet, Gemini models via ADK do not currently support an explicit extended thinking/reasoning block in the streaming response.
*   **Tool Overhead**: Because tools are custom-implemented rather than native to the SDK, they lack some of the sophisticated "self-correction" behaviors found in Claude's built-in tools.
*   **MCP Maturity**: MCP support in ADK is implemented through `McpToolset`, which is less mature than the Claude SDK's native MCP integration.
*   **Security Gaps**: Google ADK does not yet have an equivalent to the Claude SDK's OS-level bash sandbox. Security relies entirely on our custom `bash_security_hook`.

### Claude Provider
*   **SDK Dependency**: The Claude provider is tightly coupled to the Claude Agent SDK. While this provides great features, it means we are dependent on their release cycle for bug fixes in built-in tools.

## Future Roadmap
*   Add support for OpenAI Swarm or other provider frameworks.
*   Standardize "Thinking" output across all providers that support it.
*   Implement a shared tool-calling layer to reduce duplication between providers.
