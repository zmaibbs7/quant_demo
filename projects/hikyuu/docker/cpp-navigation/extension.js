const vscode = require("vscode");
const { execFile } = require("node:child_process");
const path = require("node:path");

function target(document, position, token) {
    const word = document.getWordRangeAtPosition(position);
    if (!word || !document.getText().includes("hikyuu")) return;
    const args = ["-IB", path.join(__dirname, "resolve.py"), "/workspace/src/hikyuu",
        document.getText(word), String(word.start.line + 1), String(word.start.character)];
    return new Promise(resolve => {
        const child = execFile("/opt/venv/bin/python", args, {timeout: 3000}, (err, output) => {
            if (err || !output || token?.isCancellationRequested) return resolve();
            const [file, line, col] = JSON.parse(output);
            resolve(new vscode.Location(vscode.Uri.file(file), new vscode.Position(line, col)));
        });
        child.stdin.on("error", () => resolve());
        child.stdin.end(document.getText());
    });
}

exports.activate = function (context) {
    const selector = {scheme: "file", language: "python"};
    context.subscriptions.push(
        vscode.languages.registerDefinitionProvider(selector, {provideDefinition: target}),
        vscode.languages.registerImplementationProvider(selector, {provideImplementation: target}),
        vscode.commands.registerTextEditorCommand("hikyuu.openCpp", async editor => {
            const location = await target(editor.document, editor.selection.active);
            if (!location) return vscode.window.showInformationMessage("未识别到对应的 Hikyuu C++ 实现。");
            await vscode.window.showTextDocument(location.uri, {selection: location.range});
        })
    );
};
