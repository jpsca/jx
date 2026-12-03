import * as vscode from "vscode";
import * as cp from "child_process";

/**
 * The one place that knows how to run `jx`.
 *
 * Everything the extension needs to know about a component — where the
 * catalog's folders are, what a file imports, which tags it uses — is asked
 * of the real library rather than worked out from patterns here, so the two
 * cannot drift apart.
 */

export interface JxFolder {
  /** Absolute path to the component folder */
  path: string;
}

export interface JxInfo {
  folders: JxFolder[];
  /** The names of the catalog's custom tags (`Catalog(tags=...)`) */
  tags: string[];
  components: string[];
}

export interface JxImport {
  /** The name after `as`, or the one jx makes from the file's name */
  name: string;
  path: string;
  /** Offsets into the source, counted in characters (code points) */
  start: number;
  path_start: number;
  path_end: number;
  /** Where the name after `as` is; null when the import has no `as` */
  name_start: number | null;
  name_end: number | null;
}

export interface JxTag {
  name: string;
  start: number;
  end: number;
  line: number;
}

export interface JxParseResult {
  name: string;
  imports: JxImport[];
  tags: JxTag[];
  errors: { message: string; line: number | null; col: number | null }[];
}

export interface RunResult {
  stdout: string;
  stderr: string;
  failed: boolean;
}

const TIMEOUT_MS = 15000;

export async function resolvePythonPath(): Promise<string> {
  // 1. User setting
  const configured = vscode.workspace
    .getConfiguration("jx")
    .get<string>("pythonPath", "");
  if (configured) {
    return configured;
  }

  // 2. Python extension API
  try {
    const pythonExt = vscode.extensions.getExtension("ms-python.python");
    if (pythonExt) {
      if (!pythonExt.isActive) {
        await pythonExt.activate();
      }
      const envPath =
        pythonExt.exports?.environments?.getActiveEnvironmentPath?.();
      if (envPath?.path) {
        return envPath.path;
      }
    }
  } catch {
    // Fall through to default
  }

  // 3. Fallback
  return "python3";
}

/** Run `python -m jx …`, optionally feeding it a buffer on stdin. */
export async function runJx(
  args: string[],
  options: { cwd?: string; stdin?: string } = {}
): Promise<RunResult> {
  const python = await resolvePythonPath();

  return new Promise<RunResult>((resolve) => {
    const child = cp.execFile(
      python,
      ["-m", "jx", ...args],
      { cwd: options.cwd, timeout: TIMEOUT_MS },
      (error, stdout, stderr) => {
        // A non-zero exit is normal — `check` and `parse` both use it to mean
        // "the file has errors" — so only a missing stdout counts as failure.
        resolve({
          stdout: stdout.trim(),
          stderr: stderr.trim(),
          failed: Boolean(error && !stdout.trim()),
        });
      }
    );

    if (options.stdin !== undefined) {
      // If the child is already gone — jx missing, a bad argument — writing
      // here raises EPIPE, and an unhandled error on the stream would take
      // down the extension host.
      child.stdin?.on("error", () => {});
      child.stdin?.end(options.stdin);
    }
    child.on("error", () => {});
  });
}

async function runJson<T>(
  args: string[],
  options: { cwd?: string; stdin?: string } = {}
): Promise<T | undefined> {
  const result = await runJx(args, options);
  if (result.failed || !result.stdout) {
    return undefined;
  }
  try {
    return JSON.parse(result.stdout) as T;
  } catch {
    // Not JSON: jx is missing, or is a version without this command.
    return undefined;
  }
}

/** Ask a catalog where its components live. */
export async function jxInfo(
  catalogPath: string,
  cwd: string | undefined
): Promise<JxInfo | undefined> {
  return runJson<JxInfo>(["info", catalogPath, "--format", "json"], { cwd });
}

/**
 * Parse a single component.
 *
 * The buffer is passed on stdin so unsaved edits are what gets parsed, and no
 * catalog is involved, so this works in a file that belongs to no project.
 * `tags` are the custom tags of the catalog: without them, jx reports a
 * `{% cache %}` of the project as a statement that does not exist.
 */
export async function jxParse(
  filePath: string,
  source: string,
  cwd: string | undefined,
  tags: readonly string[] = []
): Promise<JxParseResult | undefined> {
  const args = ["parse", filePath, "--stdin", "--format", "json"];
  if (tags.length > 0) {
    args.push("--tags", tags.join(","));
  }
  return runJson<JxParseResult>(args, { cwd, stdin: source });
}
