import ReactMarkdown from "react-markdown";

/** Markdown — a text of the tome's as a page. HTML in it is shown as text; a link opens beside this page, except one that
 *  `within` takes, which leads to another part of what is being read. */
export function Markdown({ text, within }: { text: string; within?: (href: string) => (() => void) | null }) {
  return (
    <div className="prose-page">
      <ReactMarkdown
        components={{
          a: ({ href = "", children }) => {
            const go = within?.(href);
            return go ? <button className="prose-link" onClick={go}>{children}</button> : <a href={href} target="_blank" rel="noreferrer">{children}</a>;
          },
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
