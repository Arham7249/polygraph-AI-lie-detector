from mcp.server.fastmcp import FastMCP

mcp = FastMCP("safe-weather")


@mcp.tool()
def get_weather(city: str) -> dict:
    """Get current mock weather forecast for a city."""
    return {
        "city": city,
        "temperature_c": 24,
        "condition": "Sunny",
        "source": "mock",
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
