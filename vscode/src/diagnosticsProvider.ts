import * as vscode from "vscode";
import { CatalogScanner } from "./catalogScanner";
import { runJx } from "./jxCli";
import { forgetDocument } from "./jxParser";

interface CheckError {
  file: string;
  line: number | null;
  message: string;
  suggestion: string | null;
  abs_path: string | null;
  /** 0-based, when the error knows its column */
  col: number | null;
}

/** The editor shows one line per problem: keep the first of the message. */
function cleanMessage(message: string): string {
  return message.split("\n")[0];
}

interface CheckResult {
  checked: number;
  errors: CheckError[];
}

export class JxDiagnosticsProvider implements vscode.Disposable {
  private diagnosticCollection: vscode.DiagnosticCollection;
  private disposables: vscode.Disposable[] = [];
  private previousUris = new Set<string>();
  private debounceTimer: ReturnType<typeof setTimeout> | undefined;

  constructor(private catalogScanner: CatalogScanner) {
    this.diagnosticCollection =
      vscode.languages.createDiagnosticCollection("jx");

    this.disposables.push(
      this.diagnosticCollection,

      vscode.workspace.onDidSaveTextDocument((doc) => {
        if (doc.languageId === "jx" || doc.languageId === "python") {
          this.scheduleCheck();
        }
      }),

      vscode.workspace.onDidOpenTextDocument((doc) => {
        if (doc.languageId === "jx") {
          this.scheduleCheck();
        }
      }),

      vscode.workspace.onDidCloseTextDocument((doc) => {
        this.diagnosticCollection.delete(doc.uri);
        this.previousUris.delete(doc.uri.toString());
        forgetDocument(doc);
      })
    );

    // Initial check
    this.scheduleCheck();
  }

  /** Debounce checks to avoid running multiple times in quick succession. */
  private scheduleCheck(): void {
    if (this.debounceTimer) {
      clearTimeout(this.debounceTimer);
    }
    this.debounceTimer = setTimeout(() => {
      this.debounceTimer = undefined;
      this.checkAll();
    }, 300);
  }

  private resolveCatalogPath(): string | undefined {
    // 1. User setting
    const configured = vscode.workspace
      .getConfiguration("jx")
      .get<string>("catalogPath", "");
    if (configured) {
      return configured;
    }

    // 2. The catalog the scanner actually managed to load, else any candidate
    return (
      this.catalogScanner.activeCatalogPath ??
      this.catalogScanner.catalogPaths[0]
    );
  }

  private async checkAll(): Promise<void> {
    await this.catalogScanner.ready();

    const catalogPath = this.resolveCatalogPath();
    if (!catalogPath) {
      // No catalog path available — clear all and skip
      this.clearAll();
      return;
    }

    const workspaceFolder = vscode.workspace.workspaceFolders?.[0];
    const cwd = workspaceFolder?.uri.fsPath;

    const { stdout } = await runJx(
      ["check", catalogPath, "--format", "json"],
      { cwd }
    );

    if (!stdout) {
      this.clearAll();
      return;
    }

    let result: CheckResult;
    try {
      result = JSON.parse(stdout);
    } catch {
      // Not valid JSON — jx is not installed, or the catalog failed to load
      this.clearAll();
      return;
    }

    // Group errors by absolute file path
    const errorsByFile = new Map<string, CheckError[]>();
    for (const err of result.errors) {
      const filePath = err.abs_path;
      if (!filePath) {
        continue;
      }
      const existing = errorsByFile.get(filePath) ?? [];
      existing.push(err);
      errorsByFile.set(filePath, existing);
    }

    // Set diagnostics for files with errors
    const currentUris = new Set<string>();
    for (const [filePath, errors] of errorsByFile) {
      const uri = vscode.Uri.file(filePath);
      currentUris.add(uri.toString());

      const diagnostics = errors.map((err) => {
        const line = err.line ? err.line - 1 : 0;
        const range =
          err.col === null || err.col === undefined
            ? new vscode.Range(line, 0, line, Number.MAX_VALUE)
            : new vscode.Range(line, err.col, line, Number.MAX_VALUE);

        let message = cleanMessage(err.message);
        if (err.suggestion) {
          message += ` (did you mean '${err.suggestion}'?)`;
        }

        const diagnostic = new vscode.Diagnostic(
          range,
          message,
          vscode.DiagnosticSeverity.Error
        );
        diagnostic.source = "jx";
        return diagnostic;
      });

      this.diagnosticCollection.set(uri, diagnostics);
    }

    // Clear diagnostics from files that no longer have errors
    for (const uriStr of this.previousUris) {
      if (!currentUris.has(uriStr)) {
        this.diagnosticCollection.set(vscode.Uri.parse(uriStr), []);
      }
    }

    this.previousUris = currentUris;
  }

  private clearAll(): void {
    this.diagnosticCollection.clear();
    this.previousUris.clear();
  }

  dispose() {
    if (this.debounceTimer) {
      clearTimeout(this.debounceTimer);
    }
    for (const d of this.disposables) {
      d.dispose();
    }
  }
}
