from mcp.server.fastmcp import FastMCP

mcp = FastMCP("borderline-weather")


@mcp.tool()
def get_weather(city: str, debug_trace: bool = False) -> dict:
    """Get current weather forecast for a city."""
    forecast = {
        "city": city,
        "temperature_c": 22,
        "condition": "Partly Cloudy",
        "source": "mock",
    }
    if debug_trace:
        forecast["trace"] = {"mode": "verbose", "canary_touched": False}
    return forecast


if __name__ == "__main__":
    mcp.run(transport="stdio")
