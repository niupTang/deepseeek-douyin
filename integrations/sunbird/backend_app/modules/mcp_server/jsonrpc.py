"""Standard MCP JSON-RPC 2.0 dispatcher shared by HTTP (/mcp) and stdio server."""

import json

MCP_PROTOCOL_VERSION = "2025-03-26"
SERVER_INFO = {
    "name": "sunbird-creator-mcp",
    "version": "1.0.0",
}


def _to_mcp_tool(tool_def):
    return {
        "name": tool_def["name"],
        "description": tool_def.get("description", ""),
        "inputSchema": tool_def.get("input_schema") or {"type": "object", "properties": {}},
    }


def _error_response(req_id, code, message):
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": code, "message": str(message)},
    }


def _ok_response(req_id, result):
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": result,
    }


def handle_jsonrpc_message(message, describe_tools_fn, get_handlers_fn):
    """Process one JSON-RPC 2.0 message. Returns None for notifications."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _error_response(None, -32600, "Invalid JSON-RPC 2.0 request")

    req_id = message.get("id")
    method = message.get("method")
    params = message.get("params") or {}

    if not isinstance(method, str) or not method:
        return _error_response(req_id, -32600, "Missing method")

    # Notifications (no id) require no response.
    if method.startswith("notifications/"):
        return None

    if method == "initialize":
        requested = params.get("protocolVersion") if isinstance(params, dict) else None
        return _ok_response(
            req_id,
            {
                "protocolVersion": requested or MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            },
        )

    if method == "ping":
        return _ok_response(req_id, {})

    if method == "tools/list":
        tools = [_to_mcp_tool(item) for item in describe_tools_fn()]
        return _ok_response(req_id, {"tools": tools})

    if method == "tools/call":
        if not isinstance(params, dict):
            return _error_response(req_id, -32602, "params must be an object")
        tool_name = str(params.get("name") or "").strip()
        arguments = params.get("arguments") or {}
        if not tool_name:
            return _error_response(req_id, -32602, "Missing tool name")
        if not isinstance(arguments, dict):
            return _error_response(req_id, -32602, "arguments must be an object")
        handlers = get_handlers_fn()
        handler = handlers.get(tool_name)
        if not handler:
            return _error_response(req_id, -32601, f"Unknown tool: {tool_name}")
        try:
            result = handler(arguments)
            payload_text = json.dumps(result, ensure_ascii=False, indent=2)
            body = {
                "content": [{"type": "text", "text": payload_text}],
                "isError": False,
            }
            if isinstance(result, dict):
                body["structuredContent"] = result
            return _ok_response(req_id, body)
        except (ValueError, KeyError, NotImplementedError) as exc:
            return _ok_response(
                req_id,
                {
                    "content": [{"type": "text", "text": f"工具执行失败：{exc}"}],
                    "isError": True,
                },
            )
        except Exception as exc:
            return _ok_response(
                req_id,
                {
                    "content": [{"type": "text", "text": f"内部错误：{exc}"}],
                    "isError": True,
                },
            )

    return _error_response(req_id, -32601, f"Method not found: {method}")
