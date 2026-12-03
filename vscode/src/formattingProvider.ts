import * as vscode from "vscode";

export class JxFormattingProvider
  implements vscode.DocumentFormattingEditProvider
{
  async provideDocumentFormattingEdits(
    document: vscode.TextDocument,
    options: vscode.FormattingOptions,
    _token: vscode.CancellationToken
  ): Promise<vscode.TextEdit[]> {
    // Create a virtual HTML document with the same content
    const htmlDoc = await vscode.workspace.openTextDocument({
      content: document.getText(),
      language: "html",
    });

    // Delegate to the HTML formatter
    const edits = await vscode.commands.executeCommand<vscode.TextEdit[]>(
      "vscode.executeFormatDocumentProvider",
      htmlDoc.uri,
      options
    );

    return edits ?? [];
  }
}
