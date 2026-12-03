import * as vscode from "vscode";
import * as path from "path";
import { parseDocument, JxImportRanges } from "./jxParser";
import { CatalogScanner } from "./catalogScanner";

export class JxDefinitionProvider implements vscode.DefinitionProvider {
  constructor(private catalogScanner: CatalogScanner) {}

  async provideDefinition(
    document: vscode.TextDocument,
    position: vscode.Position,
    _token: vscode.CancellationToken
  ): Promise<vscode.Definition | undefined> {
    const { imports, tags, tagsAreComplete } = await parseDocument(
      document,
      this.catalogScanner.tags
    );

    // Case 1 & 2: cursor on the import path, or on the name after `as`
    for (const imp of imports) {
      if (
        imp.pathRange.contains(position) ||
        imp.nameRange?.contains(position)
      ) {
        return this.resolveImportPath(imp.path, document.uri);
      }
    }

    // Case 3: cursor inside a component tag. These come from the parser, so a
    // tag inside a comment or a `{% raw %}` block is not one.
    const tag = tags.find((t) => t.range.contains(position));
    if (tag) {
      const imp = imports.find((i) => i.name === tag.name);
      return imp ? this.resolveImportPath(imp.path, document.uri) : undefined;
    }

    // jx knew every tag in the file and the cursor is not in one of them —
    // so there is nothing here to go to, whatever the text looks like.
    if (tagsAreComplete) {
      return undefined;
    }

    return this.fallbackTagAtPosition(document, position, imports);
  }

  /**
   * Used when `jx parse` reported no tags — either jx is unavailable, or the
   * file does not currently parse. Falls back to recognising a tag by shape.
   */
  private async fallbackTagAtPosition(
    document: vscode.TextDocument,
    position: vscode.Position,
    imports: JxImportRanges[]
  ): Promise<vscode.Location | undefined> {
    // The characters jx accepts in the name of a component tag
    const wordRange = document.getWordRangeAtPosition(
      position,
      /[A-Z][0-9A-Za-z_.:$-]*/
    );
    if (!wordRange) {
      return undefined;
    }

    const lineText = document.lineAt(position.line).text;
    const beforeWord = lineText.substring(0, wordRange.start.character);
    if (!/<\/?$/.test(beforeWord)) {
      return undefined;
    }

    const word = document.getText(wordRange);
    const imp = imports.find((i) => i.name === word);
    if (!imp) {
      return undefined;
    }
    return this.resolveImportPath(imp.path, document.uri);
  }

  private async resolveImportPath(
    importPath: string,
    currentFileUri: vscode.Uri
  ): Promise<vscode.Location | undefined> {
    // Relative path: resolve from current file's directory
    if (importPath.startsWith("./") || importPath.startsWith("../")) {
      const currentDir = path.dirname(currentFileUri.fsPath);
      const resolved = path.resolve(currentDir, importPath);
      return this.locationIfExists(resolved);
    }

    // Path from a folder of the catalog: the first folder that has it wins,
    // as in jx
    for (const folder of this.catalogScanner.folders) {
      const resolved = path.join(folder.path, importPath);
      const loc = await this.locationIfExists(resolved);
      if (loc) {
        return loc;
      }
    }

    // Fallback: workspace glob search
    return this.workspaceSearch(importPath);
  }

  private async locationIfExists(
    absPath: string
  ): Promise<vscode.Location | undefined> {
    const uri = vscode.Uri.file(absPath);
    try {
      await vscode.workspace.fs.stat(uri);
      return new vscode.Location(uri, new vscode.Position(0, 0));
    } catch {
      return undefined;
    }
  }

  private async workspaceSearch(
    searchPath: string
  ): Promise<vscode.Location | undefined> {
    const files = await vscode.workspace.findFiles(
      `**/${searchPath}`,
      "**/node_modules/**",
      1
    );
    if (files.length > 0) {
      return new vscode.Location(files[0], new vscode.Position(0, 0));
    }
    return undefined;
  }
}
