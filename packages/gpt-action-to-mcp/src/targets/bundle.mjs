import { readFileSync } from "node:fs";

const NODE_IMPORT = /^import\s+(.+?)\s+from\s+["'](node:[^"']+)["'];?\s*$/gm;
const REL_IMPORT = /^import\s+[^;]+?\s+from\s+["'](?:\.\.?\/)[^"']+["'];?\s*$/gm;
const EXPORT_LIST = /^export\s+\{[^}]*\};?\s*$/gm;
const EXPORT_KW = /^export\s+(?=function|const|class|async)/gm;

export function bundleSources(files) {
  const imports = [];
  const seen = new Set();
  const chunks = [];
  for (const file of files) {
    let src = readFileSync(file, "utf8");
    src = src.replace(NODE_IMPORT, (_match, clause, mod) => {
      const line = `import ${clause} from "${mod}";`;
      if (!seen.has(line)) {
        seen.add(line);
        imports.push(line);
      }
      return "";
    });
    src = src.replace(REL_IMPORT, "");
    src = src.replace(EXPORT_LIST, "");
    src = src.replace(EXPORT_KW, "");
    chunks.push(src.trim());
  }
  return `${imports.join("\n")}\n\n${chunks.join("\n\n")}\n`;
}

export function jsLiteral(value) {
  const line = String.fromCharCode(0x2028);
  const para = String.fromCharCode(0x2029);
  return JSON.stringify(value).split(line).join("\\u2028").split(para).join("\\u2029");
}
