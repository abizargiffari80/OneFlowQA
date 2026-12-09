import { useEffect } from "react";
import Editor, { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";

// Monaco dimuat dari paket lokal (prinsip OneFlow: lokal, tanpa CDN).
loader.config({ monaco });

export default function CodeTab({
  text,
  editable,
  onChange,
}: {
  text: string;
  editable: boolean;
  onChange?: (v: string) => void;
}) {
  useEffect(() => {
    // Register bahasa robotframework sederhana (highlighting minimal).
    monaco.languages.register({ id: "robotframework" });
    monaco.languages.setMonarchTokensProvider("robotframework", {
      tokenizer: {
        root: [
          [/^\*\*\*.*/, "keyword"],
          [/^(\s*)(\[.+\])/, ["white", "annotation"]],
          [/^\s*#.*$/, "comment"],
          [/^(\s*)(\.\.\.)/, ["white", "comment"]],
          [/\$\{[^}]*\}|@\{[^}]*\}|&\{[^}]*\}/, "variable"],
        ],
      },
    });
  }, []);

  return (
    <div className="h-full">
      <Editor
        height="100%"
        defaultLanguage="robotframework"
        language="robotframework"
        value={text}
        theme="vs-dark"
        options={{
          readOnly: !editable,
          fontSize: 13,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          renderLineHighlight: "none",
          padding: { top: 12 },
        }}
        onChange={(v) => onChange?.(v ?? "")}
      />
    </div>
  );
}
