/**
 * socket — the page's line to /ws, taken up again when it breaks: a server that starts anew, or a machine that slept, would
 * otherwise leave the windows still with nothing to say so. `onAgain` is called each time it is taken up again, since what
 * was said meanwhile was not heard. Returns what ends it.
 */
export function listen(onMessage: (message: any) => void, onAgain: () => void = () => {}): () => void {
  let ws: WebSocket | null = null;
  let over = false;
  let broke = false;
  let again: ReturnType<typeof setTimeout> | undefined;

  const open = () => {
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${proto}://${window.location.host}/ws`);
    ws.onmessage = (e: MessageEvent) => {
      let message: any;
      try {
        message = JSON.parse(e.data);
      } catch {
        return;
      }
      onMessage(message);
    };
    ws.onopen = () => {
      if (broke) onAgain();
      broke = false;
    };
    ws.onclose = () => {
      broke = true;
      if (!over) again = setTimeout(open, 2000);
    };
  };

  open();
  return () => {
    over = true;
    clearTimeout(again);
    ws?.close();
  };
}
