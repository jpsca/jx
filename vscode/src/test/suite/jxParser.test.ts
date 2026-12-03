import * as assert from "assert";
import * as vscode from "vscode";
import {
  parseDocument,
  parseImportsWithRegex,
  importName,
  forgetDocument,
} from "../../jxParser";
import { jxPython } from "./jxEnv";

async function jxDoc(content: string): Promise<vscode.TextDocument> {
  return vscode.workspace.openTextDocument({ language: "jx", content });
}

suite("jxParser (real jx)", function () {
  const python = jxPython();

  suiteSetup(function () {
    if (!python) {
      // Nothing to test against; the fallback suite below still runs.
      this.skip();
    }
  });

  test("reports imports with ranges over the real source", async () => {
    const doc = await jxDoc('{# import "./button.jx" as Button #}\n<div/>');
    forgetDocument(doc);
    const { imports } = await parseDocument(doc);

    assert.strictEqual(imports.length, 1);
    assert.strictEqual(imports[0].name, "Button");
    assert.strictEqual(imports[0].path, "./button.jx");
    assert.strictEqual(doc.getText(imports[0].pathRange), "./button.jx");
    assert.strictEqual(doc.getText(imports[0].nameRange!), "Button");
  });

  test("names an import without `as` after its file", async () => {
    const doc = await jxDoc('{# import "ui/close-btn.jx" #}\n<CloseBtn />');
    forgetDocument(doc);
    const { imports, tags } = await parseDocument(doc);

    assert.strictEqual(imports.length, 1);
    assert.strictEqual(imports[0].name, "CloseBtn");
    assert.strictEqual(doc.getText(imports[0].pathRange), "ui/close-btn.jx");
    assert.strictEqual(imports[0].nameRange, undefined);
    assert.deepStrictEqual(
      tags.map((t) => t.name),
      ["CloseBtn"]
    );
  });

  test("ranges are right after a character the editor counts as two", async () => {
    const doc = await jxDoc(
      '{# import "./button.jx" #}\n<p>😀 é</p>\n<Button label="Hi" />\n'
    );
    forgetDocument(doc);
    const { tags } = await parseDocument(doc);

    assert.strictEqual(doc.getText(tags[0].range), '<Button label="Hi" />');
  });

  test("knows the custom tags of the catalog", async () => {
    const source = '{# import "./button.jx" #}\n{% cache "k" %}<Button />{% endcache %}';
    const doc = await jxDoc(source);
    forgetDocument(doc);

    const without = await parseDocument(doc);
    assert.strictEqual(without.tagsAreComplete, false);

    const withTags = await parseDocument(doc, ["cache"]);
    assert.strictEqual(withTags.tagsAreComplete, true);
    assert.deepStrictEqual(
      withTags.tags.map((t) => t.name),
      ["Button"]
    );
  });

  test("reports component tags with ranges", async () => {
    const doc = await jxDoc(
      '{# import "./button.jx" as Button #}\n<Button label="Hi" />\n'
    );
    forgetDocument(doc);
    const { tags } = await parseDocument(doc);

    assert.deepStrictEqual(
      tags.map((t) => t.name),
      ["Button"]
    );
    assert.strictEqual(doc.getText(tags[0].range), '<Button label="Hi" />');
  });

  test("does not treat a tag in a raw block or comment as a tag", async () => {
    const doc = await jxDoc(
      "<Real />\n{% raw %}<Fake />{% endraw %}\n{# <AlsoFake /> #}\n"
    );
    forgetDocument(doc);
    const { tags } = await parseDocument(doc);

    assert.deepStrictEqual(
      tags.map((t) => t.name),
      ["Real"]
    );
  });

  test("still reports header imports when the body does not parse", async () => {
    const doc = await jxDoc('{# import "./a.jx" as A #}\n<div>\n  <A>\n</div>');
    forgetDocument(doc);
    const { imports, tags } = await parseDocument(doc);

    assert.deepStrictEqual(
      imports.map((i) => i.name),
      ["A"]
    );
    assert.deepStrictEqual(tags, []);
  });

  test("ignores a declaration that is not in the header", async () => {
    // jx only reads the run of comments a file starts with, so this import
    // does not exist as far as the library is concerned.
    const doc = await jxDoc('<div>\n{# import "./a.jx" as A #}\n</div>');
    forgetDocument(doc);
    const { imports } = await parseDocument(doc);

    assert.deepStrictEqual(imports, []);
  });

  test("caches by document version", async () => {
    const doc = await jxDoc('{# import "./a.jx" as A #}\n');
    forgetDocument(doc);
    const first = await parseDocument(doc);
    const second = await parseDocument(doc);
    assert.strictEqual(first, second, "same version should not re-parse");
  });
});

suite("jxParser (regex fallback)", () => {
  test("parses a standard import", async () => {
    const doc = await jxDoc('{# import "./button.jx" as Button #}');
    const imports = parseImportsWithRegex(doc);
    assert.strictEqual(imports.length, 1);
    assert.strictEqual(imports[0].name, "Button");
    assert.strictEqual(imports[0].path, "./button.jx");
  });

  test("parses whitespace-trimming variants", async () => {
    const doc = await jxDoc('{#- import "./card.jx" as Card -#}');
    const imports = parseImportsWithRegex(doc);
    assert.strictEqual(imports.length, 1);
    assert.strictEqual(imports[0].name, "Card");
    assert.strictEqual(imports[0].path, "./card.jx");
  });

  test("parses multiple imports", async () => {
    const doc = await jxDoc(
      ['{# import "./button.jx" as Button #}', '{# import "./card.jx" as Card #}'].join(
        "\n"
      )
    );
    const imports = parseImportsWithRegex(doc);
    assert.strictEqual(imports.length, 2);
    assert.strictEqual(imports[0].name, "Button");
    assert.strictEqual(imports[1].name, "Card");
  });

  test("parses an import without `as`", async () => {
    const doc = await jxDoc('{#import "forms/user_card.jx" #}');
    const imports = parseImportsWithRegex(doc);
    assert.strictEqual(imports.length, 1);
    assert.strictEqual(imports[0].name, "UserCard");
    assert.strictEqual(doc.getText(imports[0].pathRange), "forms/user_card.jx");
    assert.strictEqual(imports[0].nameRange, undefined);
  });

  test("skips an import whose file cannot give a name", async () => {
    const doc = await jxDoc('{#import "2fa.jx" #}\n{#import "2fa.jx" as TwoFa #}');
    const imports = parseImportsWithRegex(doc);
    assert.deepStrictEqual(
      imports.map((i) => i.name),
      ["TwoFa"]
    );
  });

  test("names a component as jx does", () => {
    assert.strictEqual(importName("button.jx"), "Button");
    assert.strictEqual(importName("ui/close-btn.jx"), "CloseBtn");
    assert.strictEqual(importName("./form_input.jx"), "FormInput");
    assert.strictEqual(importName("sitemap.xml.jx"), "Sitemap");
    assert.strictEqual(importName("2fa.jx"), "");
  });

  test("returns empty array for no imports", async () => {
    const doc = await jxDoc("<div>Hello</div>");
    assert.strictEqual(parseImportsWithRegex(doc).length, 0);
  });

  test("calculates correct ranges", async () => {
    const doc = await jxDoc('{# import "./button.jx" as Button #}');
    const imports = parseImportsWithRegex(doc);
    assert.strictEqual(doc.getText(imports[0].pathRange), "./button.jx");
    assert.strictEqual(doc.getText(imports[0].nameRange!), "Button");
  });
});
