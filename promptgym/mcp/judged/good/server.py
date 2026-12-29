"""oven — a tool server that turns a recipe's oven settings from one scale to another.

Start it with `python3 server.py`. It needs one package: `pip install mcp`.
"""
from mcp.server.fastmcp import FastMCP

app = FastMCP("oven")


@app.tool()
def to_celsius(fahrenheit: float) -> float:
    """Turns an oven's degrees Fahrenheit into Celsius. Gives back the degrees, rounded to a whole five."""
    if not 100 <= fahrenheit <= 600:
        raise ValueError(f"{fahrenheit} degrees Fahrenheit is no oven's: give a number from 100 to 600")
    return round((fahrenheit - 32) * 5 / 9 / 5) * 5.0


@app.tool()
def for_a_fan_oven(celsius: float) -> float:
    """Turns the degrees of an oven without a fan into those of one with a fan. Gives back the degrees Celsius, twenty lower."""
    if not 40 <= celsius <= 320:
        raise ValueError(f"{celsius} degrees Celsius is no oven's: give a number from 40 to 320")
    return celsius - 20


if __name__ == "__main__":
    app.run()
