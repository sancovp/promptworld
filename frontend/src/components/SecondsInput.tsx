import { useEffect, useState } from "react";
import { Input } from "@/components/ui/input";

export const LEAST_SECONDS = 60; // the server takes no shorter interval

/** A number of seconds. What is typed stands as it is typed; it is brought to the least the server takes on leaving the field. */
export function SecondsInput({ value, onChange }: { value: number; onChange: (seconds: number) => void }) {
  const [text, setText] = useState(String(value));
  useEffect(() => setText(String(value)), [value]);
  const done = () => {
    const seconds = Math.max(LEAST_SECONDS, parseInt(text, 10) || value);
    setText(String(seconds));
    onChange(seconds);
  };
  return (
    <Input
      type="number"
      min={LEAST_SECONDS}
      className="w-[110px]"
      value={text}
      onChange={(e) => setText(e.target.value)}
      onBlur={done}
      onKeyDown={(e) => e.key === "Enter" && done()}
    />
  );
}
