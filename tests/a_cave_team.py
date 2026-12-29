"""a_cave_team.py: a team made with cave-teams' own package and started from a folder, as the Cave Teamwizard starts one; its members
answer by themselves and ask no model. cave-teams tells the gallery that `CAVE_TEAMS_GALLERY_URL` names, which every agent of a
PromptWorld is given."""
import tempfile

from cave_teams.algebra import par
from cave_teams.runner import Proposal, run_team
from cave_teams.team import Team
from cave_teams.telling import teller_for
from cave_teams.wiring import AgentRef


class Bakery(Team):
    op = "bakery"

    def build(self):
        return par(AgentRef("baker"), AgentRef("taster"))


class Member:
    def __init__(self, answer):
        self.answer = answer

    async def run(self, prompt):
        return self.answer


async def leader(ctx, steps=iter((Proposal(to="baker", prompt="Bake a loaf."), Proposal(to="taster", prompt="Taste it."), None))):
    if ctx["in_flight"]:
        return Proposal(wait=True)
    return next(steps) or Proposal(end=True, report="The loaf is good.")

tell = teller_for("bakery")
tell({"kind": "team", "data": {"leader": "leader", "members": ["baker", "taster"], "task": "a loaf"}})
ended = run_team(Bakery({}), "a loaf", leader, {"baker": Member("a loaf stands here"), "taster": Member("it sounds hollow")},
                 tempfile.mkdtemp(), on_event=tell)
print("ok" if ended["ok"] else ended)
