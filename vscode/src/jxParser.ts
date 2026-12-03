import * as vscode from "vscode";
import { jxParse, JxImport, JxParseResult } from "./jxCli";

export interface JxImportRanges {
  name: string;
  path: string;
  pathRange: vscode.Range;
  /** Where the name after `as` is. An import without `as` has none. */
  nameRange?: vscode.Range;
}

export interface JxTagRange {
  name: string;
  range: vscode.Range;
}

export interface JxDocumentStructure {
  imports: JxImportRanges[];
  tags: JxTagRange[];
  /**
   * Whether `tags` is the whole truth. False when jx could not be run, or when
   * the file does not currently parse — then an empty `tags` means "unknown",
   * not "none", and the caller should fall back to recognising tags by shape.
   */
  tagsAreComplete: boolean;
}

/**
 * Fallback only. `jx parse` is the source of truth; this stands in when jx is
 * not installed, so go-to-definition keeps working instead of silently doing
 * nothing.
 */
const RX_IMPORT =
  /\{#-?\s*import\s+"([^"]+)"(?:\s+as\s+([A-Z][0-9A-Za-z]*))?\s*-?#\}/g;

/**
 * The name a component is imported with when its import gives none:
 * `"ui/close-btn.jx"` is `CloseBtn`. Empty if the file's name cannot be one.
 *
 * Must match `relpath_to_tag` in jx's `tools.py`.
 */
export function importName(importPath: string): string {
  const fileName = importPath.split("/").pop() ?? "";
  const name = fileName.split(".")[0]
    .split(/[-_]+/)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join("");
  return /^[A-Z][A-Za-z0-9]*$/.test(name) ? name : "";
}

/** Cache one parse per document version: a Ctrl+click should not re-spawn. */
const cache = new Map<
  string,
  { version: number; tags: string; value: JxDocumentStructure }
>();

/**
 * The imports and the component tags of a document. `customTags` are the
 * custom tags of the project's catalog.
 */
export async function parseDocument(
  document: vscode.TextDocument,
  customTags: readonly string[] = []
): Promise<JxDocumentStructure> {
  const key = document.uri.toString();
  const tags = customTags.join(",");
  const cached = cache.get(key);
  if (cached && cached.version === document.version && cached.tags === tags) {
    return cached.value;
  }

  const value = await parseUncached(document, customTags);
  cache.set(key, { version: document.version, tags, value });
  return value;
}

export function forgetDocument(document: vscode.TextDocument): void {
  cache.delete(document.uri.toString());
}

async function parseUncached(
  document: vscode.TextDocument,
  customTags: readonly string[]
): Promise<JxDocumentStructure> {
  const source = document.getText();
  const cwd = vscode.workspace.getWorkspaceFolder(document.uri)?.uri.fsPath;

  const parsed = await jxParse(document.uri.fsPath, source, cwd, customTags);
  if (parsed) {
    return fromJx(document, source, parsed);
  }
  return {
    imports: parseImportsWithRegex(document),
    tags: [],
    tagsAreComplete: false,
  };
}

/**
 * jx counts characters, and the editor counts UTF-16 units: they differ after
 * a character like an emoji, that is one for jx and two for the editor.
 * Returns the function that turns an offset of jx into one of the editor.
 */
function offsetConverter(source: string): (offset: number) => number {
  // Only ASCII and other one-unit characters: the offsets are the same
  if (!/[\uD800-\uDBFF]/.test(source)) {
    return (offset) => offset;
  }
  const units: number[] = [];
  let unit = 0;
  for (const char of source) {
    units.push(unit);
    unit += char.length;
  }
  units.push(unit);
  return (offset) => units[Math.min(offset, units.length - 1)];
}

function fromJx(
  document: vscode.TextDocument,
  source: string,
  parsed: JxParseResult
): JxDocumentStructure {
  const unit = offsetConverter(source);
  const range = (start: number, end: number) =>
    new vscode.Range(
      document.positionAt(unit(start)),
      document.positionAt(unit(end))
    );

  return {
    imports: parsed.imports.map((imp: JxImport) => ({
      name: imp.name,
      path: imp.path,
      pathRange: range(imp.path_start, imp.path_end),
      nameRange:
        imp.name_start === null || imp.name_end === null
          ? undefined
          : range(imp.name_start, imp.name_end),
    })),
    tags: parsed.tags.map((tag) => ({
      name: tag.name,
      range: range(tag.start, tag.end),
    })),
    // A file that did not parse has no tag list, only an error.
    tagsAreComplete: parsed.errors.length === 0,
  };
}

/** Exported for the fallback path and its tests. */
export function parseImportsWithRegex(
  document: vscode.TextDocument
): JxImportRanges[] {
  const text = document.getText();
  const results: JxImportRanges[] = [];

  let match: RegExpExecArray | null;
  RX_IMPORT.lastIndex = 0;

  while ((match = RX_IMPORT.exec(text)) !== null) {
    const fullMatchStart = match.index;
    const fullMatch = match[0];

    const pathValue = match[1];
    const nameValue: string | undefined = match[2];

    // The quoted path
    const pathQuoteOffset = fullMatch.indexOf('"');
    const pathStart = fullMatchStart + pathQuoteOffset + 1; // after opening quote
    const pathEnd = pathStart + pathValue.length;

    let nameRange: vscode.Range | undefined;
    if (nameValue) {
      // The name is the last thing before the closing `#}`
      const nameStart = fullMatchStart + fullMatch.lastIndexOf(nameValue);
      nameRange = new vscode.Range(
        document.positionAt(nameStart),
        document.positionAt(nameStart + nameValue.length)
      );
    }

    const name = nameValue ?? importName(pathValue);
    if (!name) {
      continue;
    }

    results.push({
      name,
      path: pathValue,
      pathRange: new vscode.Range(
        document.positionAt(pathStart),
        document.positionAt(pathEnd)
      ),
      nameRange,
    });
  }

  return results;
}
