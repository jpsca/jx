import * as path from "path";
import * as Mocha from "mocha";
import { glob } from "glob";
import * as vscode from "vscode";
import { jxPython } from "./jxEnv";

export async function run(): Promise<void> {
  const mocha = new Mocha({ ui: "tdd", timeout: 10000 });

  // Point the extension at an interpreter that has jx, once for the whole run.
  // Doing this per-suite races: one suite's teardown clears it while another is
  // still using it, and those tests then silently exercise the fallback.
  const python = jxPython();
  if (python) {
    await vscode.workspace
      .getConfiguration("jx")
      .update("pythonPath", python, vscode.ConfigurationTarget.Global);
  } else {
    console.warn(
      "\nNo Python with jx was found: the tests that use the real jx are " +
        "skipped. Set JX_PYTHON to the interpreter that has it.\n"
    );
  }

  const testsRoot = path.resolve(__dirname, ".");
  const files = await glob("**/**.test.js", { cwd: testsRoot });
  for (const f of files) {
    mocha.addFile(path.resolve(testsRoot, f));
  }

  return new Promise<void>((resolve, reject) => {
    mocha.run((failures: number) => {
      if (failures > 0) {
        reject(new Error(`${failures} tests failed.`));
      } else {
        resolve();
      }
    });
  });
}
