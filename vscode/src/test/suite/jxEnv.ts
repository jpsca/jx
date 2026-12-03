import * as cp from "child_process";
import * as path from "path";

/**
 * Find a Python interpreter with a jx that has the commands the extension
 * uses, so the tests exercise the real library rather than the fallbacks.
 *
 * The probe asks for the subcommand rather than just `import jx`: a jx
 * without `parse` imports fine and then rejects it, which would silently send
 * every test down the fallback path.
 *
 * Set `JX_PYTHON` to point at an interpreter explicitly. Otherwise the venv of
 * the jx checkout this folder is in is tried, then `python3`.
 */
export function findPythonWithJx(): string | undefined {
  const here = path.resolve(__dirname, "../../..");
  const candidates = [
    process.env.JX_PYTHON,
    path.join(path.dirname(here), ".venv", "bin", "python3"),
    "python3",
  ].filter((c): c is string => Boolean(c));

  for (const python of candidates) {
    const result = cp.spawnSync(python, ["-m", "jx", "parse", "--help"], {
      encoding: "utf-8",
    });
    if (result.status === 0) {
      return python;
    }
  }
  return undefined;
}

let cached: string | undefined | null = null;

/** The interpreter to use, probed once. */
export function jxPython(): string | undefined {
  if (cached === null) {
    cached = findPythonWithJx();
  }
  return cached;
}
