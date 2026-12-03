import * as assert from "assert";
import * as path from "path";
import * as vscode from "vscode";
import { JxDefinitionProvider } from "../../definitionProvider";
import { CatalogScanner } from "../../catalogScanner";
import { jxPython } from "./jxEnv";

const fixturesPath = path.resolve(__dirname, "../../../src/test/fixtures");

suite("JxDefinitionProvider", () => {
  const python = jxPython();
  const scanner = new CatalogScanner();
  const provider = new JxDefinitionProvider(scanner);

  test("resolves definition from import path", async () => {
    const sampleUri = vscode.Uri.file(
      path.join(fixturesPath, "sample.jx")
    );
    const doc = await vscode.workspace.openTextDocument(sampleUri);

    // Position inside the path string "./button.jx"
    const pathPos = new vscode.Position(0, 15);
    const result = await provider.provideDefinition(
      doc,
      pathPos,
      new vscode.CancellationTokenSource().token
    );

    assert.ok(result, "Should return a definition");
    const loc = result as vscode.Location;
    assert.ok(
      loc.uri.fsPath.endsWith("button.jx"),
      `Expected button.jx, got ${loc.uri.fsPath}`
    );
  });

  test("resolves definition from alias name", async () => {
    const sampleUri = vscode.Uri.file(
      path.join(fixturesPath, "sample.jx")
    );
    const doc = await vscode.workspace.openTextDocument(sampleUri);

    // Position on "Button" alias in the import line
    const namePos = new vscode.Position(0, 33);
    const result = await provider.provideDefinition(
      doc,
      namePos,
      new vscode.CancellationTokenSource().token
    );

    assert.ok(result, "Should return a definition");
    const loc = result as vscode.Location;
    assert.ok(
      loc.uri.fsPath.endsWith("button.jx"),
      `Expected button.jx, got ${loc.uri.fsPath}`
    );
  });

  test("resolves definition from component tag", async () => {
    const sampleUri = vscode.Uri.file(
      path.join(fixturesPath, "sample.jx")
    );
    const doc = await vscode.workspace.openTextDocument(sampleUri);

    // Position on "Button" in <Button label="Click me" />
    // Line 3: "  <Button label="Click me" />"  — 'B' is at column 3
    const tagPos = new vscode.Position(3, 4);
    const result = await provider.provideDefinition(
      doc,
      tagPos,
      new vscode.CancellationTokenSource().token
    );

    assert.ok(result, "Should return a definition");
    const loc = result as vscode.Location;
    assert.ok(
      loc.uri.fsPath.endsWith("button.jx"),
      `Expected button.jx, got ${loc.uri.fsPath}`
    );
  });

  test("resolves the tag of an import without `as`", async () => {
    const doc = await vscode.workspace.openTextDocument(
      vscode.Uri.file(path.join(fixturesPath, "short.jx"))
    );

    // On "Button" in "  <Button label="Click me" />"
    const result = await provider.provideDefinition(
      doc,
      new vscode.Position(3, 4),
      new vscode.CancellationTokenSource().token
    );

    assert.ok(result, "Should return a definition");
    const loc = result as vscode.Location;
    assert.ok(
      loc.uri.fsPath.endsWith("button.jx"),
      `Expected button.jx, got ${loc.uri.fsPath}`
    );
  });

  test("returns undefined for non-component text", async () => {
    const sampleUri = vscode.Uri.file(
      path.join(fixturesPath, "sample.jx")
    );
    const doc = await vscode.workspace.openTextDocument(sampleUri);

    // Position on the <div> tag (not a component)
    const divPos = new vscode.Position(2, 2);
    const result = await provider.provideDefinition(
      doc,
      divPos,
      new vscode.CancellationTokenSource().token
    );

    assert.strictEqual(result, undefined);
  });

  test("does not resolve a tag inside a raw block", async function () {
    if (!python) {
      // Without jx there is no tag list, and the fallback cannot tell that
      // this one is inside `{% raw %}`.
      this.skip();
    }
    const doc = await vscode.workspace.openTextDocument(
      vscode.Uri.file(path.join(fixturesPath, "raw.jx"))
    );

    // On "Button" in "  {% raw %}<Button />{% endraw %}"
    const result = await provider.provideDefinition(
      doc,
      new vscode.Position(3, 15),
      new vscode.CancellationTokenSource().token
    );

    assert.strictEqual(result, undefined);
  });
});
