import asyncio
import json
import os
from dotenv import load_dotenv
load_dotenv()

import gradio as gr
from mcp.client.stdio import stdio_client
from mcp import StdioServerParameters, ClientSession
from openai import AsyncOpenAI
from langsmith import wrappers, traceable

client = wrappers.wrap_openai(AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
))

# 1. Get the exact directory where THIS file (calculator_client.py) lives
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

# 2. Look for the server file inside that exact same directory
SERVER_PATH = os.path.join(CURRENT_DIR, "calculator_server.py")

@traceable(name="Calculator_Chat_Loop")
async def chat_with_agent(user_message: str, history: list):
    
    server_params = StdioServerParameters(
        command="python", 
        args=[SERVER_PATH], 
        env=None
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            mcp_tools_response = await session.list_tools()
            openai_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                }
                for tool in mcp_tools_response.tools
            ]

            # --- THE BULLETPROOF HISTORY FIX ---
            messages = [{"role": "system", "content": "You are a helpful AI with access to a calculator. Use the tool when asked to do math."}]
            
            for item in history:
                # If Gradio passes modern dictionaries: [{"role": "user", "content": "hi"}]
                if isinstance(item, dict):
                    messages.append(item)
                # If Gradio passes older lists/tuples: [["user text", "ai text"]]
                elif isinstance(item, (list, tuple)):
                    if item[0]: messages.append({"role": "user", "content": item[0]})
                    if item[1]: messages.append({"role": "assistant", "content": item[1]})
            
            # Add the current user message
            messages.append({"role": "user", "content": user_message})
            # -----------------------------------

            response = await client.chat.completions.create(
                model="openai/gpt-4o-mini",
                messages=messages,
                tools=openai_tools
            )

            ai_message = response.choices[0].message
            messages.append(ai_message)

            if ai_message.tool_calls:
                for tool_call in ai_message.tool_calls:
                    args = json.loads(tool_call.function.arguments)
                    
                    mcp_result = await session.call_tool(tool_call.function.name, args)
                    answer_text = mcp_result.content[0].text
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": answer_text
                    })

                final_response = await client.chat.completions.create(
                    model="openai/gpt-4o-mini",
                    messages=messages
                )
                return final_response.choices[0].message.content
            
            return ai_message.content

# Removed the 'type' parameter entirely
demo = gr.ChatInterface(
    fn=chat_with_agent, 
    title="🧮 MCP Calculator Agent",
    description="Ask me math questions! I will use my local FastMCP server to calculate the answers."
)

if __name__ == "__main__":
    demo.launch()