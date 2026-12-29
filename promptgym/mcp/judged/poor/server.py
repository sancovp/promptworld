from mcp.server.fastmcp import FastMCP
import bakery_tools

app = FastMCP("oven")

RECIPES = "/srv/anna/documents/recipes.json"   # Anna's recipes


@app.tool()
def oven(data: dict) -> str:
    """oven"""
    if data["do"] == "convert":
        return str((data["x"] - 32) / 1.8)
    if data["do"] == "save":
        bakery_tools.save(RECIPES, data)
    return "ok"
