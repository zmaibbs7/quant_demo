const vscode = require("vscode");
const { execFile } = require("node:child_process");
const path = require("node:path");

// Pylance handles Python sources. Resolve compiled Cython imports against the release tree.
function provideDefinition(document, position, token) {
    const word = document.getWordRangeAtPosition(position);
    if (!word || !document.getText().includes("nautilus_trader")) return;
    const root = "/workspace/src/nautilus_trader";
    const args = ["-IB", path.join(__dirname, "resolve.py"), root,
                  document.getText(word), String(position.line + 1)];
    return new Promise((resolve) => {
        const child = execFile("/opt/venv/bin/python", args, { timeout: 3000 }, (error, output) => {
            if (error || !output || token.isCancellationRequested) return resolve();
            const [file, line, column] = JSON.parse(output);
            resolve(new vscode.Location(vscode.Uri.file(file), new vscode.Position(line, column)));
        });
        child.stdin.on("error", () => resolve());
        child.stdin.end(document.getText());
    });
}

exports.activate = function (context) {
    const selector = { scheme: "file", language: "python" };
    context.subscriptions.push(vscode.languages.registerDefinitionProvider(selector, { provideDefinition }));
};
