"""Resolve Hikyuu demo calls from the editor buffer without executing user code."""
import ast
import json
import re
import sys
from pathlib import Path

# Match definitions by signature, never by line number. Some constructors are inline.
TARGETS = {
    "KRecord": ("KRecord.h", "KRecord(const Datetime& date,"),
    "Query": ("KQuery.h", "KQuery(int64_t start,"),
    "MA": ("indicator/imp/IMa.cpp", "IMa::_calculate("),
    "REF": ("indicator/imp/IRef.cpp", "IRef::_calculate("),
    "PRICELIST": ("indicator/imp/IPriceList.cpp", "IPriceList::_calculate("),
    "CLOSE": ("indicator/imp/IKData.cpp", "HKU_API CLOSE()"),
    "SYS_Simple": ("trade_sys/system/imp/SYS_Simple.cpp", "HKU_API SYS_Simple("),
    "SG_Bool": ("trade_sys/signal/imp/BoolSignal.cpp", "HKU_API SG_Bool("),
    "MM_FixedCount": ("trade_sys/moneymanager/imp/FixedCountMoneyManager.cpp", "HKU_API MM_FixedCount("),
    "crtTM": ("trade_manage/crtTM.cpp", "HKU_API crtTM("),
    "TC_Zero": ("trade_manage/tradecost/imp/ZeroTradeCost.cpp", "HKU_API TC_Zero("),
    "SYS_Simple.set_param": ("utilities/Parameter.h", "void setParam(const string& name, const ValueType&"),
    "SYS_Simple.run": ("trade_sys/system/System.cpp", "System::run(const KData&"),
    "SYS_Simple.sg.get_buy_signal": ("trade_sys/signal/SignalBase.cpp", "SignalBase::getBuySignal("),
    "SYS_Simple.sg.get_sell_signal": ("trade_sys/signal/SignalBase.cpp", "SignalBase::getSellSignal("),
    "crtTM.get_trade_list": ("trade_manage/TradeManager.cpp", "TradeManager::getTradeList("),
}


def signature(root, key, args, identify):
    if key == "Stock":
        pattern = {0: "Stock::Stock()", 1: "Stock::Stock(const Stock&",
                   3: "Stock::Stock(const string& market, const string& code, const string& name)"}
        return "Stock.cpp", pattern.get(len(args))
    if key == "Datetime" and args:
        arg = args[0]
        string = (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                  or isinstance(arg, ast.Call) and getattr(arg.func, "attr", "") == "strftime")
        return "utilities/datetime/Datetime.cpp", "Datetime::Datetime(" + (
            "const std::string" if string else "unsigned long long")
    if key == "Stock.set_krecord_list" and args:
        # _Stock.cpp moves the vector created from a Python sequence into Stock.
        kind = identify(args[0])
        if kind in ("KRecordList", "sequence"):
            param = "const KRecordList&" if kind == "KRecordList" else "KRecordList&&"
            return "Stock.cpp", "Stock::setKRecordList(" + param
        return None
    if key.startswith("Stock."):
        bindings = (root / "hikyuu_pywrap/_Stock.cpp").read_text()
        match = re.search(r'\.def\(\s*"' + re.escape(key[6:]) + r'",\s*&Stock::(\w+)', bindings)
        if match:
            return "Stock.cpp", "Stock::" + match[1] + "("
    return TARGETS.get(key)


def resolve(root, text, word, line, column):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    # VS Code counts UTF-16 code units, Python AST offsets count UTF-8 bytes.
    prefix = text.splitlines()[line - 1].encode("utf-16-le")[:column * 2]
    end = len((prefix.decode("utf-16-le") + word).encode())
    call = next((n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, (ast.Attribute, ast.Name))
                 and (n.func.end_lineno, n.func.end_col_offset) == (line, end)), None)
    if not call:
        return None
    names = {}

    def identify(expr):
        if isinstance(expr, ast.Name):
            return names.get(expr.id, "")
        if isinstance(expr, ast.Call):
            return identify(expr.func)
        if isinstance(expr, ast.Attribute):
            owner = identify(expr.value)
            return expr.attr if owner == "hikyuu" else owner + "." + expr.attr
        if isinstance(expr, (ast.List, ast.ListComp, ast.Tuple)):
            return "sequence"
        return ""

    def collect(body):
        for node in body:
            if node.lineno > line:
                break
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.end_lineno >= line:
                for arg in node.args.args:
                    names[arg.arg] = identify(arg.annotation)
                collect(node.body)
                return
            if node.end_lineno >= line:
                continue
            if isinstance(node, ast.Import):
                for entry in node.names:
                    names[entry.asname or entry.name] = "hikyuu" if entry.name == "hikyuu" else ""
            elif isinstance(node, ast.ImportFrom):
                for entry in node.names:
                    names[entry.asname or entry.name] = entry.name if node.module == "hikyuu" else ""
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                for dest in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(dest, ast.Name):
                        names[dest.id] = identify(node.value)

    collect(tree.body)
    key = identify(call.func)
    target = signature(root, key, call.args, identify)
    if not target or not target[1]:
        return None
    file = root / "hikyuu_cpp/hikyuu" / target[0]
    if not file.is_file():
        return None
    lines = file.read_text().splitlines()
    start = 0
    if key == "SYS_Simple.set_param":
        start = next((i for i, s in enumerate(lines) if s.startswith("#define PARAMETER_SUPPORT_WITH_CHECK")), len(lines))
    for index, content in enumerate(lines[start:], start):
        if target[1] in content and not content.lstrip().startswith("//"):
            return str(file), index, content.index(target[1])
    return None


if __name__ == "__main__":
    result = resolve(Path(sys.argv[1]), sys.stdin.read(), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    if result:
        print(json.dumps(result))
