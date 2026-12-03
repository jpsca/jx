import * as assert from "assert";
import * as path from "path";
import * as vscode from "vscode";
import { CatalogScanner } from "../../catalogScanner";
import { JxDefinitionProvider } from "../../definitionProvider";
import { JxDiagnosticsProvider } from "../../diagnosticsProvider";
import { jxPython } from "./jxEnv";

/**
 * A small project with a real catalog (`fixtures/project/app.py`), to test
 * what the extension asks of it: `jx info`, `jx parse` and `jx check`.
 */
const projectPath = path.resolve(
  __dirname,
  "../../../src/test/fixtures/project"
);
const componentsPath = path.join(projectPath, "components");

function component(name: string): vscode.Uri {
  return vscode.Uri.file(path.join(componentsPath, name));
}

async function definitionAt(
  provider: JxDefinitionProvider,
  name: string,
  line: number,
  character: number
): Promise<vscode.Location | undefined> {
  const doc = await vscode.workspace.openTextDocument(component(name));
  const result = await provider.provideDefinition(
    doc,
    new vscode.Position(line, character),
    new vscode.CancellationTokenSource().token
  );
  return result as vscode.Location | undefined;
}

/** Wait until `jx check` has reported something for the file. */
async function jxDiagnostics(uri: vscode.Uri): Promise<vscode.Diagnostic[]> {
  for (let i = 0; i < 80; i++) {
    const found = vscode.languages
      .getDiagnostics(uri)
      .filter((d) => d.source === "jx");
    if (found.length > 0) {
      return found;
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  return [];
}

suite("A project with a catalog (real jx)", function () {
  let scanner: CatalogScanner;
  let provider: JxDefinitionProvider;

  suiteSetup(async function () {
    if (!jxPython()) {
      this.skip();
    }
    scanner = new CatalogScanner();
    provider = new JxDefinitionProvider(scanner);
    await scanner.ready();
  });

  suiteTeardown(() => {
    scanner?.dispose();
  });

  test("finds the catalog and asks it for its folders and tags", () => {
    assert.ok(
      scanner.activeCatalogPath?.endsWith("app.py:catalog"),
      `Expected app.py:catalog, got ${scanner.activeCatalogPath}`
    );
    assert.deepStrictEqual(
      scanner.folders.map((f) => f.path),
      [componentsPath]
    );
    assert.deepStrictEqual([...scanner.tags], ["cache"]);
  });

  test("resolves an import by its path in a folder of the catalog", async () => {
    // On the path in `{#import "ui/card.jx" #}`
    const loc = await definitionAt(provider, "page.jx", 0, 12);
    assert.strictEqual(loc?.uri.fsPath, component("ui/card.jx").fsPath);
  });

  test("resolves a tag inside a custom tag of the catalog", async () => {
    // On "Card" in `  <Card title="Hi">😀</Card>`, inside `{% cache %}`
    const loc = await definitionAt(provider, "page.jx", 3, 4);
    assert.strictEqual(loc?.uri.fsPath, component("ui/card.jx").fsPath);
  });

  test("resolves a tag by its shape when the file does not parse", async () => {
    // `<Card>` is never closed, so jx reports an error and no tags
    const loc = await definitionAt(provider, "unclosed.jx", 3, 4);
    assert.strictEqual(loc?.uri.fsPath, component("ui/card.jx").fsPath);
  });

  test("does not resolve a tag that was not imported", async () => {
    // On "Crad" in `<Crad title="Hi" />`
    const loc = await definitionAt(provider, "typo.jx", 3, 2);
    assert.strictEqual(loc, undefined);
  });

  test("shows the mistakes `jx check` finds, where they are", async () => {
    const diagnosticsProvider = new JxDiagnosticsProvider(scanner);
    try {
      const typo = await jxDiagnostics(component("typo.jx"));
      const notImported = typo.find((d) => d.message.includes("Crad"));
      assert.ok(
        notImported,
        `Expected a mistake about Crad, got: ${typo.map((d) => d.message)}`
      );
      assert.ok(notImported.message.includes("is not imported"));
      assert.ok(notImported.message.endsWith("(did you mean 'Card'?)"));
      assert.strictEqual(notImported.severity, vscode.DiagnosticSeverity.Error);
      assert.strictEqual(notImported.range.start.line, 3);
      assert.strictEqual(notImported.range.start.character, 0);

      const unclosed = await jxDiagnostics(component("unclosed.jx"));
      assert.ok(unclosed.length > 0, "Expected a mistake in unclosed.jx");

      // Files without mistakes have none
      const page = vscode.languages
        .getDiagnostics(component("page.jx"))
        .filter((d) => d.source === "jx");
      assert.deepStrictEqual(page, []);
    } finally {
      diagnosticsProvider.dispose();
    }
  });
});
