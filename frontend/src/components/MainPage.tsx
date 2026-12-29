import { AgentWindow } from "./AgentWindow";
import { Beside } from "./Beside";
import { LEAD } from "../agents";

/** MAIN page — the lead's chat, and beside it the workspace and the lead's panels. */
export function MainPage() {
  return (
    <div className="page page-split">
      <section className="page-chat">
        <AgentWindow alias={LEAD} />
      </section>
      <section className="page-editor">
        <Beside alias={LEAD} />
      </section>
    </div>
  );
}
