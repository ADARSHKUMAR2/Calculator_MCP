# mcp_client.py
import asyncio
import json
import os
from mcp.client.stdio import stdio_client
from mcp import StdioServerParameters, ClientSession
from openai import AsyncOpenAI

async def main():
    # 1. Define how to boot the MCP server
    # We use 'python' to run the script we just made
    server_params = StdioServerParameters(
        command="python", 
        args=["calculator_server.py"], 
        env=None
    )

    print("🔌 Connecting to MCP Server...")
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            # 2. Ask the server what tools it has
            mcp_tools_response = await session.list_tools()
            
            # 3. Translate the MCP tools into OpenAI's native format
            openai_tools = []
            for tool in mcp_tools_response.tools:
                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                })

            print("🧠 Asking OpenAI a math question...")
            client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            # We setup our raw conversation history
            messages = [{"role": "user", "content": "What is 7483 multiplied by 921?"}]

            # 4. Make the first raw OpenAI call
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=openai_tools
            )

            # OpenAI's response (which should be a request to use the tool)
            ai_message = response.choices[0].message
            messages.append(ai_message)

            # 5. Handle the Tool Call manually
            if ai_message.tool_calls:
                for tool_call in ai_message.tool_calls:
                    print(f"🛠️  OpenAI requested tool: {tool_call.function.name}")
                    
                    # Parse the arguments the AI generated
                    args = json.loads(tool_call.function.arguments)
                    print(f"📦 Arguments: {args}")

                    # 6. Actually run the tool via the MCP connection!
                    mcp_result = await session.call_tool(tool_call.function.name, args)
                    
                    # Extract the text answer from the MCP result
                    answer_text = mcp_result.content[0].text
                    print(f"✅ MCP Server calculated: {answer_text}")

                    # 7. Add the result back to the conversation history
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": answer_text
                    })

                # 8. Send the history back to OpenAI for the final English response
                print("\n✍️  Asking OpenAI to summarize the final answer...")
                final_response = await client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages
                )
                
                print("\n🤖 Final Output:")
                print(final_response.choices[0].message.content)

if __name__ == "__main__":
    asyncio.run(main())