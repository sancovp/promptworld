"""oven — a tool server that turns a recipe's oven settings from one scale to another.

Start it with `python3 server.py`. It needs one package: `pip install mcp`.
"""
from mcp.server.fastmcp import FastMCP

app = FastMCP("oven")


@app.tool()
def to_celsius(fahrenheit: float) -> float:
    """Turns an oven's degrees Fahrenheit into Celsius. Gives back the degrees, rounded to a whole five."""
    return round((fahrenheit - 32) * 5 / 9 / 5) * 5.0


@app.tool()
def for_a_fan_oven(celsius: float) -> float:
    """Turns the degrees of an oven without a fan into those of one with a fan. Gives back the degrees Celsius, twenty lower."""
    return celsius - 20


if __name__ == "__main__":
    app.run()
