# calculator_server.py
from mcp.server.fastmcp import FastMCP

# 1. Initialize the server
mcp = FastMCP("calculator_server")

# 2. Expose our calculator tool to the AI
@mcp.tool()
async def calculate(operation: str, a: float, b: float) -> float:
    """Perform a basic math calculation.

    Args:
        operation: The math operation to perform ('add', 'subtract', 'multiply', 'divide')
        a: The first number
        b: The second number
    """
    if operation == 'add':
        return a + b
    elif operation == 'subtract':
        return a - b
    elif operation == 'multiply':
        return a * b
    elif operation == 'divide':
        if b == 0:
            return "Error: Cannot divide by zero"
        return a / b
    else:
        return f"Error: Unknown operation {operation}"

if __name__ == "__main__":
    # Boot up using standard input/output (the MCP standard)
    mcp.run(transport='stdio')