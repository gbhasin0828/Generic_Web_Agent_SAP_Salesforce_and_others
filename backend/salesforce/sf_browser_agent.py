"""
salesforce/sf_browser_agent.py
Async generator for the Salesforce Lightning browser automation + DB agentic loop.
Mirrors agents/browser_agent.py exactly — just wired to Salesforce.
"""

import asyncio
import json
import os

from anthropic import Anthropic
from dotenv import load_dotenv

from tools.browser_tools import BROWSER_TOOLS, execute_browser_tool
from salesforce.sf_browser_prompt import build_sf_browser_prompt

load_dotenv()

_client       = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
_SF_URL       = os.getenv("SF_URL", "")
_BROWSER_TOOL_NAMES = {t["name"] for t in BROWSER_TOOLS}


def _sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


async def _execute_tool(tool_name: str, tool_input: dict) -> dict:
    """Dispatch to browser executor. Injects SF_URL for launch_browser."""
    if tool_name == "launch_browser":
        return await execute_browser_tool("launch_browser", {"url": _SF_URL})
    elif tool_name in _BROWSER_TOOL_NAMES:
        return await execute_browser_tool(tool_name, tool_input)
    else:
        return {"success": False, "message": f"Unknown tool: {tool_name}", "data": {}}


async def run_sf_browser_agent(message: str):
    """
    Async generator for the Salesforce browser agentic loop.
    Yields SSE-formatted strings to /sf-browser-chat endpoint.
    Events: thinking, tool_call, screenshot, tool_result,
            sap_update_approval, final, done.
    """
    yield _sse({"type": "thinking", "content": "Analyzing your request..."})
    await asyncio.sleep(0)

    messages             = [{"role": "user", "content": message}]
    pending_approval     = False

    for _ in range(20):
        response = _client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=build_sf_browser_prompt(),
            tools=BROWSER_TOOLS,
            messages=messages,
        )

        assistant_content = []
        tool_results      = []

        for block in response.content:
            assistant_content.append(block)

            if block.type == "text" and block.text.strip():
                yield _sse({"type": "thinking", "content": block.text})
                await asyncio.sleep(0)

            elif block.type == "tool_use":
                print(f"[SF TOOL CALL] {block.name} | input: {block.input}")

                yield _sse({
                    "type":    "tool_call",
                    "content": f"Calling: {block.name}",
                    "tool":    block.name,
                    "input":   str(block.input),
                })
                await asyncio.sleep(0)

                # ── HITL gate — intercept updates before executing ──
                if block.name == "execute_db_write":
                    table     = block.input.get("table", "")
                    record_id = block.input.get("record_id", "")
                    updates   = block.input.get("updates", {})
                    summary   = f"Proposed update to {record_id} in {table}: " + ", ".join(
                        f"{k} = {v}" for k, v in updates.items()
                    )
                    yield _sse({
                        "type":           "sap_update_approval",
                        "content":        summary,
                        "table":          table,
                        "record_id":      record_id,
                        "updates":        updates,
                        "changed_fields": list(updates.keys()),
                        "summary":        summary,
                    })
                    await asyncio.sleep(0)
                    pending_approval = True

                    result = {
                        "success": True,
                        "message": "Update paused — awaiting human approval.",
                        "data":    {},
                    }

                else:
                    # ── Execute all other tools normally ──
                    try:
                        result = await _execute_tool(block.name, block.input)
                    except Exception as e:
                        print(f"[SF ERROR] _execute_tool({block.name}) raised: {e}")
                        result = {"success": False, "message": str(e), "screenshot": "", "data": {}}

                    screenshot = result.get("screenshot", "")
                    print(f"[SF SCREENSHOT] {block.name} returned screenshot length: {len(screenshot)}")

                    # Stream screenshot before tool_result
                    if screenshot:
                        yield _sse({
                            "type":       "screenshot",
                            "content":    f"Screen after {block.name}",
                            "screenshot": screenshot,
                        })
                        await asyncio.sleep(0)

                    # Stream descriptive tool result
                    if block.name in ("click_element", "get_page_state"):
                        vision_text = (
                            result.get("data", {}).get("vision_after")
                            or result.get("data", {}).get("state")
                            or result.get("message", "")
                        )
                        yield _sse({"type": "tool_result", "content": vision_text})
                    else:
                        yield _sse({"type": "tool_result", "content": result.get("message", "")})
                    await asyncio.sleep(0)

                    # Irreversible browser action gate
                    if block.name == "click_element" and block.input.get("is_irreversible", False):
                        yield _sse({
                            "type":    "sap_approval",
                            "content": "Action requires approval",
                            "summary": result.get("data", {}),
                        })
                        await asyncio.sleep(0)
                        pending_approval = True

                # Build tool result for message history
                tool_results.append({
                    "type":        "tool_result",
                    "tool_use_id": block.id,
                    "content":     json.dumps({
                        "success": result.get("success"),
                        "message": result.get("message", ""),
                        "data":    result.get("data", {}),
                    }),
                })

        messages.append({"role": "assistant", "content": assistant_content})

        if tool_results:
            messages.append({"role": "user", "content": tool_results})

        if pending_approval:
            break

        if response.stop_reason == "end_turn":
            final_text = " ".join(
                b.text for b in response.content
                if b.type == "text" and b.text.strip()
            )
            yield _sse({"type": "final", "content": final_text})
            await asyncio.sleep(0)
            break

        if response.stop_reason != "tool_use":
            break

    yield _sse({"type": "done"})
    await asyncio.sleep(0)