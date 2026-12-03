import * as vscode from "vscode";
import * as path from "path";
import { jxInfo, JxFolder } from "./jxCli";

const EXCLUDE_PATTERN =
  "{**/node_modules,**/.venv,**/venv,**/__pycache__,**/.git}/**";

/**
 * `variable = Catalog(...)`, with an optional annotation or module prefix.
 *
 * Finding *which* Python object is the catalog means reading Python source;
 * there is nothing in jx that can answer it. But that is all this pattern is
 * for — once a candidate is found, the catalog itself is asked where its
 * folders are, so `Catalog(Path(__file__).parent / "ui")` and every other
 * spelling works without this file having to understand it.
 */
const RX_CATALOG_VAR =
  /^\s*(\w+)\s*(?::\s*[^=\n]+)?=\s*[\w.]*Catalog\s*\(/gm;

/** Loading a catalog imports the user's app, so coalesce bursts of saves. */
const DEBOUNCE_MS = 500;

export class CatalogScanner implements vscode.Disposable {
  private _folders: JxFolder[] = [];
  private _catalogPaths: string[] = [];
  private _activeCatalogPath: string | undefined;
  private _tags: string[] = [];
  private _disposables: vscode.Disposable[] = [];
  private _scanPromise: Promise<void>;
  private _debounceTimer: ReturnType<typeof setTimeout> | undefined;

  /** Component folders, as reported by the catalog itself */
  get folders(): readonly JxFolder[] {
    return this._folders;
  }

  /** Catalog paths in file.py:attr format */
  get catalogPaths(): readonly string[] {
    return this._catalogPaths;
  }

  /** The catalog path that actually loaded, if any */
  get activeCatalogPath(): string | undefined {
    return this._activeCatalogPath;
  }

  /** The names of the catalog's custom tags, e.g. `cache` */
  get tags(): readonly string[] {
    return this._tags;
  }

  constructor() {
    const watcher = vscode.workspace.createFileSystemWatcher("**/*.py");
    watcher.onDidChange(() => this.scheduleScan());
    watcher.onDidCreate(() => this.scheduleScan());
    watcher.onDidDelete(() => this.scheduleScan());
    this._disposables.push(watcher);

    this._scanPromise = this.doScan();
  }

  /** Wait for the initial (or latest) scan to complete. */
  async ready(): Promise<void> {
    await this._scanPromise;
  }

  scheduleScan(): void {
    if (this._debounceTimer) {
      clearTimeout(this._debounceTimer);
    }
    this._debounceTimer = setTimeout(() => {
      this._debounceTimer = undefined;
      this._scanPromise = this.doScan();
    }, DEBOUNCE_MS);
  }

  /** Rescan now, without waiting out the debounce. */
  async scan(): Promise<void> {
    this._scanPromise = this.doScan();
    return this._scanPromise;
  }

  private async doScan(): Promise<void> {
    const catalogPaths = await this.findCatalogPaths();
    const cwd = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
    this._catalogPaths = catalogPaths;

    // The one that worked last time goes first: normally it answers, and no
    // other candidate has to be loaded at all.
    const ordered = this._activeCatalogPath
      ? [
          this._activeCatalogPath,
          ...catalogPaths.filter((p) => p !== this._activeCatalogPath),
        ]
      : catalogPaths;

    // Ask each candidate where its components live. A catalog that loads but
    // has no folders is not the one we want, so keep looking.
    for (const catalogPath of ordered) {
      const info = await jxInfo(catalogPath, cwd);
      if (!info) {
        continue;
      }
      if (info.folders.length > 0) {
        this._folders = info.folders;
        this._tags = info.tags ?? [];
        this._activeCatalogPath = catalogPath;
        return;
      }
    }

    this._activeCatalogPath = undefined;
    this._tags = [];
    this._folders = await this.guessFolders();
  }

  /** Candidate `file.py:attr` paths, in workspace order. */
  private async findCatalogPaths(): Promise<string[]> {
    const configured = vscode.workspace
      .getConfiguration("jx")
      .get<string>("catalogPath", "");
    if (configured) {
      return [configured];
    }

    const pyFiles = await vscode.workspace.findFiles(
      "**/*.py",
      EXCLUDE_PATTERN,
      50 // reasonable cap
    );

    const found: string[] = [];
    for (const uri of pyFiles) {
      const bytes = await vscode.workspace.fs.readFile(uri);
      const text = Buffer.from(bytes).toString("utf-8");
      if (!text.includes("Catalog")) {
        continue;
      }

      RX_CATALOG_VAR.lastIndex = 0;
      let match: RegExpExecArray | null;
      while ((match = RX_CATALOG_VAR.exec(text)) !== null) {
        found.push(`${uri.fsPath}:${match[1]}`);
      }
    }
    return found;
  }

  /**
   * Last resort, when no catalog could be loaded: well-known folder names that
   * contain component files.
   */
  private async guessFolders(): Promise<JxFolder[]> {
    const knownNames = ["views", "components", "templates"];
    const componentFiles = await vscode.workspace.findFiles(
      "**/*.jx",
      EXCLUDE_PATTERN,
      100
    );

    const folders: JxFolder[] = [];
    const seen = new Set<string>();
    for (const uri of componentFiles) {
      let dir = path.dirname(uri.fsPath);
      // Walk up to find a parent whose basename matches a known name
      while (dir !== path.dirname(dir)) {
        const base = path.basename(dir);
        if (knownNames.includes(base) && !seen.has(dir)) {
          seen.add(dir);
          folders.push({ path: dir });
        }
        dir = path.dirname(dir);
      }
    }
    return folders;
  }

  dispose(): void {
    if (this._debounceTimer) {
      clearTimeout(this._debounceTimer);
    }
    for (const d of this._disposables) {
      d.dispose();
    }
  }
}
