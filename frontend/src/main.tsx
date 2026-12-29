import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./monacoSetup"; // where the editor loads itself from, set before anything draws one
import { loadRoster } from "./agents";
import "./index.css"; // Tailwind base/utilities + shadcn theme vars (powers the shadcn editor workbench)
import "@assistant-ui/react-ui/styles/index.css"; // PREBUILT assistant-ui chat theme (styled Thread + markdown)
import "./styles.css"; // our layout (panes/gallery/explorer/terminal) — last (composes on top)

// assistant-ui's theme ships its dark palette under a `.dark` ancestor (shadcn convention). Our app
// is dark, so opt in explicitly (don't rely on the browser's prefers-color-scheme).
document.documentElement.classList.add("dark");

const root = createRoot(document.getElementById("root")!);

// The roster first: which windows there are is the instance's, and the page is drawn from it.
loadRoster()
  .then(() => import("./App"))
  .then(({ default: App }) =>
    root.render(
      <StrictMode>
        <App />
      </StrictMode>,
    ),
  )
  .catch((e: Error) => root.render(<p style={{ margin: "3em" }}>PromptWorld could not start: {e.message}. Is the server running?</p>));
