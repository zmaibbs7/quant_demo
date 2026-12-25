# AGENTS.md — Hikyuu 项目 AI 开发指南

> 本文件为 AI 编程代理（以及新加入的开发者）提供在 hikyuu 仓库中开展工作的核心上下文：项目结构、构建/测试命令、代码约定以及常见注意事项。**在修改任何代码之前，请先阅读本文件。**

## 1. 项目概述

- **Hikyuu** 是一个基于 **C++/Python** 的开源超高速量化交易研究框架，专注于策略分析、回测和实盘交易能力扩展（深度适配中国国内 A 股市场）。
- 核心能力：交易模型开发、超高速计算引擎、高效回测系统以及实盘交易扩展。
- 项目组成：**高性能 C++ 核心库**（`hikyuu_cpp`）+ **pybind11 绑定层**（`hikyuu_pywrap`）+ **Python 接口层**（`hikyuu` 包）+ **交互式探索工具**（`hikyuu.interactive`）。
- 许可证：Apache License 2.0；默认分支为 `master`，另有 `release`、`bugfix` 和 `feature/*` 分支。
- 项目文档：[https://hikyuu.readthedocs.io/zh-cn/latest/index.html](https://hikyuu.readthedocs.io/zh-cn/latest/index.html)（Sphinx，以中文为主）。

## 2. 仓库结构

```
hikyuu/
├── xmake.lua                 # 顶层构建脚本（xmake 项目，定义全局选项/依赖）
├── copy_dependents.lua       # 复制第三方依赖头文件/库的任务
├── requirements.txt          # Python 端依赖
├── setup.py / sub_setup.py   # Python 包安装脚本
├── hikyuu_cpp/               # C++ 核心引擎库
│   ├── hikyuu/               #   核心代码：Stock/KData/Indicator/StockManager...
│   │   ├── data_driver/      #   数据驱动引擎（HDF5/MySQL/SQLite/TDX）
│   │   ├── trade_sys/        #   交易系统组件（SG/MM/ST/CN/EV/PG/SP/PF/SE/AF/MF）
│   │   ├── trade_manage/     #   交易管理（TradeManager/OrderBroker）
│   │   ├── indicator/        #   指标库（包括 indicator_talib）
│   │   ├── strategy/         #   策略上下文
│   │   ├── factor/           #   多因子
│   │   ├── utilities/        #   基础工具（日志/配置/网络等）
│   │   └── xmake.lua         #   核心 target("hikyuu") 定义
│   ├── unit_test/            # C++ 单元测试（doctest），目标：unit-test / small-test / real-test
│   └── demo/                 # C++ 示例
├── hikyuu_pywrap/            # pybind11 绑定（目标 "core" → core.so / core.pyd）
│   ├── main.cpp              # 绑定注册入口
│   ├── indicator/ trade_sys/ trade_manage/ data_driver/ ...   # 各模块的绑定
│   └── xmake.lua
├── hikyuu/                   # Python 接口包
│   ├── __init__.py           # 包入口：加载编译好的 core.so 和依赖库
│   ├── core.py / extend.py   # 核心对象导入与扩展
│   ├── indicator/            # Python 端指标扩展（实现）
│   ├── trade_sys/ trade_manage/ analysis/ data/ draw/ util/
│   ├── fetcher/ gui/ strategy/ interactive.py / hub.py
│   ├── plugin/               # 运行时插件（数据导入、行情数据等）
│   ├── cpp/                  # 编译产物目录：core310~core313.so、lib*.dylib 等（已加入 gitignore）
│   ├── test/                 # Python 测试（test.py 为入口）
│   └── examples/             # 示例和 notebook 教程
├── docs/                     # Sphinx 文档（双源：docs/zh 中文 + docs/en 英文；docs/make.sh 构建）
├── test_data/                # C++ 测试数据（运行测试时自动复制）
├── i18n/                     # 国际化/语言文件
├── docker/                   # 容器化配置
└── .github/workflows/        # CI：ubuntu.yml / windows.yml / macosx.yml
```

## 3. 构建系统（xmake）

- 构建工具：**xmake**（顶层设置 `set_xmakever("3.0.0")`，CI 使用 3.0.8）。C++ 标准为 **C++20**；Windows 使用 clang-cl。
- 所有第三方依赖都通过 xmake 包管理（`add_requires`）拉取：boost、hdf5、mysql、fmt、spdlog、sqlite3、flatbuffers、nng、nlohmann_json、eigen、xxhash、utf8proc、ta-lib、mimalloc、pybind11、doctest 等；外部仓库为 `hikyuu-extern-libs`（github/gitee）。
- 关键配置项（`xmake f` 选项）：`mysql`、`hdf5`、`sqlite`、`tdx`、`ta_lib`、`low_precision`、`omp`、`serialize`、`leak_check`、`stacktrace`、`log_level`、`async_log`、`feedback`、`spend_time` 等。
- 产物输出到 `build/{mode}/{plat}/{arch}/lib`；Python 包运行时所需的 `core.so` 和依赖库必须复制到 `hikyuu/cpp/`（参见下方工作流程）。

### 常用命令

```bash
# 配置（首次，或更改依赖/选项后）
xmake f -k shared -y -vD

# 构建 C++ 核心库
xmake -b core

# 构建并运行 C++ 单元测试（doctest；small-test 不依赖真实数据）
xmake r small-test

# 运行完整单元测试（覆盖 indicator/trade_sys 等大多数模块）
xmake r unit-test

# 真实数据测试（需要 HKU_USE_REAL_DATA_TEST 和真实行情数据；通常只在 CI 中运行，或在本地有数据时运行）
xmake r real-test

# 调试/覆盖率模式
xmake f -m debug -y          # 调试
xmake f -m coverage -y       # 覆盖率（生成 lcov/genhtml 报告）
```

> 注意：运行 `xmake r` 系列测试时，构建系统会自动把 `test_data`、`hikyuu/plugin` 和 `i18n` 复制到可执行文件所在目录（参见 `hikyuu_cpp/unit_test/xmake.lua` 中的 `prepare_run`）。

### IDE / LSP 索引（clangd）

`hikyuu_cpp/hikyuu/` 下的源码通常使用 `#include "hikyuu/xxx.h"`（依赖各 target 的 `add_includedirs("..")`，即以 `hikyuu_cpp` 为 include 根目录），而 `hikyuu_pywrap/` 使用 `#include <hikyuu/xxx.h>`（依赖 `add_includedirs("../hikyuu_cpp")`）。因此，**clangd 必须获得编译数据库**，否则会降级使用回退参数（编译目录 = 文件自身所在目录），对新建文件报告大量 `Unknown type name 'XXX'` 和 `'hikyuu/xxx.h' file not found`——这些错误是**索引问题，而不是代码问题**；不要试图通过修改代码来“修复”它们。

```bash
# 在项目根目录生成 compile_commands.json（clangd 原生发现的位置）
xmake project -k compile_commands --lsp=clangd
```

- 在新增/删除源文件或更改 `xmake f` 选项（依赖/开关）后需要重新运行；生成产物已被 gitignore（`.vscode` 和 `.clangd` 都在忽略列表中），不要提交。
- 不要用 `.clangd` 的 `-I.` 替代编译数据库：相对路径会相对于编译目录解析，对于回退命令，它们指向的是源文件所在目录，而不是 include 根目录——**已验证无效**。
- 如果你仍想把编译数据库放到 `.vscode/` 或其他子目录，可以用 `clangd.arguments: --compile-commands-dir=<dir>` 指定该目录。
- 手动编辑 `hikyuu_cpp/hikyuu/config.h` 和 `version.h` 没有效果（二者都在构建时由 `add_configfiles` 根据 `config.h.in`/`version.h.in` 生成，且已被 gitignore）；clangd 对 `HKU_*` 条件编译宏的识别也依赖编译数据库中携带的 `-D` 定义，因此更改这些宏后必须重新生成 `compile_commands.json`。

## 4. 测试

### Python 测试（`hikyuu/test/`）

```bash
export PYTHONPATH=.
python3 hikyuu/test/test.py     # CI 使用的入口
```

- 各模块的独立测试文件：`Indicator.py`、`KData.py`、`Signal.py`、`MoneyManager.py`、`Stoploss.py`、`AllocateFunds.py`、`Datetime.py`、`Parameter.py` 等，可以单独运行（例如 `python3 hikyuu/test/Indicator.py`）。
- 新增的 Python 功能应在 `hikyuu/test/` 下添加对应测试。

### C++ 测试（`hikyuu_cpp/unit_test/`）

基于 **doctest**，目录结构与核心库模块一一对应。测试项目的组织必须遵循以下原则：

#### 组织原则

1. **物理隔离、结构平行**：测试工程与源码工程物理隔离，使用完全独立的平行目录（`hikyuu_cpp/unit_test/hikyuu/…` 对应 `hikyuu_cpp/hikyuu/…`），内部目录结构保持一致。
2. **一个模块一个套件**：针对一个模块（通常是一个类）建立一个测试套件，命名为 `test_<module>_suite`，全部小写，例如 `test_iniparser_suite`。在文件顶部使用 `@defgroup` / `@ingroup` 声明测试套件，参见现有文件如 `test_iniparser.cpp` 和 `test_Stock.cpp`。
3. **一个套件一个文件**：每个测试套件使用独立的测试文件，命名为 `test_<module>.cpp`，例如 `test_iniparser.cpp` 和 `test_Stock.cpp`。
4. **一个函数/方法一个用例**：为每个函数或类成员方法建立独立的测试用例（`TEST_CASE`），命名为 `test_<function_name>` 或 `test_<class_name>_<method_name>`。名称冲突时，可以在后面加上 `_case` 或其他标识来区分。
5. **尽可能覆盖公共接口**：公共接口应尽可能补充测试；必须通过 mock 模拟的场景可以跳过。
6. **用 `@arg` 标记测试点**：在每个测试用例中，用 `/** @arg … */` 注释清楚标记每个测试点，便于代码审查和快速定位。示例：

```cpp
TEST_CASE("test_IniParser_hasSection") {
    IniParser ini_parser;
    // …准备数据…
    /** @arg 指定的节存在 */
    CHECK_UNARY(ini_parser.hasSection("test1"));
    /** @arg 指定的节不存在 */
    CHECK_UNARY(!ini_parser.hasSection("test2"));
}
```

7. **必须覆盖边界条件**：在每个函数/方法的测试中都必须覆盖边界条件，尤其注意：

   - **循环边界**：0 次、1 次、恰好 N 次、N-1 次、N+1 次迭代（例如空容器、单元素、多元素）。
   - **极值边界**：最小值/最大值、空字符串、空范围、`Null<T>()`、越界索引、零、负值（如果允许）。
   - **分支边界**：`if/else` 和 `switch` 的每个分支、三目表达式的两侧，以及提前 `return` / `break` / `continue` 的路径。
   - **错误/异常路径**：非法输入、文件缺失、格式错误等，应触发异常。
8. **覆盖率要求**：总体上以分支覆盖为目标，行覆盖是最低要求。**必须通过 mock 模拟的代码路径可以豁免**（例如只有网络、数据库、实盘交易连接等外部依赖才能触发的分支）。可用 `xmake f -m coverage -y` 生成 lcov 覆盖率报告进行自查。

#### 运行目标

- `unit-test`：完整的单元测试集，覆盖大多数模块。
- `small-test`：最小回归集，CI 默认使用。
- `real-test`：需要真实行情数据，与 `HKU_USE_REAL_DATA_TEST` 配合使用。

## 5. 代码约定

| 语言 | 约定 | 要点 |
| -------- | -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| C++ | `.clang-format`（以 Google 风格为基础） | 4 空格缩进、列宽 100、大括号紧跟；`-Wno-sign-compare` 等警告开关在 `xmake.lua` 中 |
| Python | `autopep8` + `.flake8`（+ 根目录 `.editorconfig`） | 4 空格缩进，列宽 120（flake8 的 `max-line-length=120`，`.editorconfig` 中与此保持一致） |
| Lua | `.lua-format` | 格式化构建脚本 |

- 提交前用 `clang-format` / `autopep8` 格式化修改过的文件，避免偏离现有风格。Python 用法：`autopep8 --in-place --max-line-length=120 <file>`（autopep8 只修复 PEP8 问题；它不会重排多行 import，也不会统一字符串引号，这与仓库的实际风格一致）。不要对下文规则 11 列出的生成文件运行它。
- 新增公共 API 必须同步更新文档（`docs/zh/` 和 `docs/en/`；两棵目录树必须成对更新，结构保持一致）。
- 代码注释应简洁、不要空话：用尽可能少的文字说明意图，不要复述代码已经表达的内容，也不要过度解释背景。能用一行短注释就不要写成一段。

### 命名约定（C++）

以下约定总结自 `hikyuu_cpp/hikyuu/` 现有代码；新增/修改的代码必须遵循：

| 标识符类别 | 约定 | 示例 |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 命名空间 | 全小写 | `namespace hku;` |
| 类 / 结构体 | `PascalCase`，采用业务领域 + 核心概念；导出的类需带有 `HKU_API` 宏 | `class HKU_API StockManager`、`class SignalBase`、`struct ParamItemRecord` |
| 公共成员函数 | `camelCase`，以动词开头（`should/get/set/is/has/reload…`） | `shouldBuy()`、`getBuyValue()`、`reloadWith()`、`isIpcClientMode()`、`setTO()`、`nextTimeShouldBuy()` |
| 受保护/私有成员函数 | `_` 前缀 + `camelCase`（子类需要覆写的钩子函数以 `_` 开头） | `_calculate()`、`_reset()`、`_clone()`、`_addBuySignal()`、`_testingSetIpcClientMode()` |
| 成员变量 | `m_` 前缀 + `camelCase` | `m_name`、`m_kdata`、`m_is_python_object`、`m_buySig`、`m_cycle_start`、`m_ipc_client_mode` |
| 类静态成员变量 | `ms_` 前缀 + `camelCase`（区别于非静态的 `m_`） | `ms_sm`、`ms_init_mutex`、`ms_stockDict`（注意：`StockManager` 的旧代码仍使用 `m_sm`/`m_init_mutex`/`m_stockDict`，属于历史遗留；所有新增静态成员都使用 `ms_`） |
| 全局变量 / 文件作用域静态变量 | `g_` 前缀 + `camelCase` | `g_load_event`、`g_shm_server_role`、`g_all_base_ktype`、`g_ktype2min`、`g_log_level` |
| 函数内静态局部变量 | `g_` 前缀 + `camelCase`（与全局变量保持一致，便于看出是长生命周期存储） | `static std::once_flag g_tz_set;`、`static long int g_timezone;` |
| 类型别名 / 智能指针别名 | 业务对象名 + `Ptr`（`typedef shared_ptr<T> XPtr;`） | `typedef shared_ptr<SignalBase> SignalPtr;` |
| 枚举类型 / 枚举值 | 枚举类型使用 `PascalCase`；枚举值使用全大写 + 下划线 | `KQuery::QueryType { INDEX, DATE, INVALID }` |
| 宏 / 编译开关 / 常量 | 全大写 + 下划线；`constexpr`/`const` 常量（文件作用域和类内静态常量均如此）遵循同一规则——**不要使用 `k` 前缀（`kCamelCase`）风格** | `HKU_API`、`HKU_SUPPORT_SERIALIZATION`、`HKU_ENABLE_NODE`、`IND_EQ_THRESHOLD`、`TWEPOCH`、`WORKER_ID_BITS`、`DEFAULT_MAX_RESPONSE_SIZE`、`BUFFER_SIZE` |
| 函数参数 | `camelCase` 或 `snake_case`（两者均可） | `baseInfoParam`、`kdataParam`、`datetime`、`context` |
| 命名参数键（`setParam`/`getParam`，Python 的 `set_param`/`get_param`） | 全小写 + 下划线（`snake_case`）；**绝不使用连字符** | `auto_checkin`、`max_stock`、`out_extreme`、`nsigma`、`max_loss`、`risk` |
| 局部变量 | `camelCase` 或 `snake_case`（两者均可；绑定到局部变量的 lambda 也遵循同一规则） | `lastDatetime`、`d_ends`、`price_table` |
| 头文件/源文件名 | `PascalCase`；每个文件只放一个 `class`（类名与文件名一致）；扁平的 `struct`/POD/小型工具类型可以共存于同一文件 | `StockManager.h`、`SignalBase.h`；`SG_Cross.h`、`MM_FixedPercent.h`、`ST_FixedPercent.h`、`SP_Normal.h` |
| 派生实现文件 | `PascalCase`，放入对应模块的 `imp/` 子目录 | `imp/CrossSignal.h`、`imp/FixedPercentMoneyManager.h` |

> 注：`hku` 是整个 C++ 核心库唯一的顶层命名空间；新增公共类必须带有 `HKU_API` 导出宏；工厂构造函数集中放在各模块的 `crt/` 子目录中，派生实现集中放在 `imp/` 子目录中。
>
> **命名参数键约定**：命名参数系统（`Parameter` / `setParam` / `getParam` 以及 Python 的 `set_param` / `get_param`）的字符串键必须为小写加下划线，绝不能使用连字符。重命名现有键（例如 `auto-checkin` → `auto_checkin`）属于破坏性变更：需在 `baseCheckParam` / `_checkParam` 中拦截旧名称，使设置旧名称时抛出异常，而不是静默注册一个不会生效的键。
>
> **常量命名补充**：`constexpr`/`const` 常量与宏遵循同一规则（全大写 + 下划线），例如 `TWEPOCH`、`WORKER_ID_BITS`（`snowflake.h`）、`DEFAULT_MAX_RESPONSE_SIZE`、`BUFFER_SIZE`（`AsioHttpClient`）；**不要**使用 Google 风格的 `kCamelCase`（如 `kMaxInitialBuffer`）。`HKU_` 前缀保留给导出宏和编译开关；文件内局部常量不要带此前缀。
>
> **文件内辅助函数：优先使用 `static`，而不是匿名命名空间**：文件作用域辅助函数（以及仅供它们使用的小型 POD 结构体）应声明为 `static`，并紧邻其调用位置上方放置，而不是用匿名命名空间 `namespace { }` 包裹。匿名命名空间在 unity 构建中会让每个合并后的翻译单元都拥有每个实体各自的副本，也会让文件作用域不够直观；`static` 可以实现同样的内部链接，同时让人一眼看出辅助函数所在的局部范围（与现有 `System.cpp` 的约定相同）。现有匿名命名空间作为历史遗留可以容忍；不要新增。
>
> **文件组织约束**：每个 `class` 都必须独占一个头文件/源文件（文件名与类名一致）；只有扁平的 `struct`、POD、小型工具结构、枚举和 typedef 别名等轻量定义可以与其他类型共存于同一文件。例如 `struct ParamItemRecord` 与 `class Parameter` 共存于 `Parameter.h` 是合规的例外，但 `class StockManager` 和 `class SignalBase` 等核心业务类必须各自位于独立文件。

### 命名约定（Python）

以下约定总结自 `hikyuu/` 包的现有代码（不包括 `cpp/` 编译产物和 `test/`）：

| 标识符类别 | 约定 | 示例 |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| 包/模块文件名 | `snake_case` | `indicator/`、`trade_manage/`、`trade_sys/`、`util/singleton.py`、`draw/drawplot/matplotlib_draw.py` |
| 类 | `PascalCase` | `class Spot`、`class OrderBrokerWrap`、`class SingletonType`、`class System` |
| 公共函数/方法 | `snake_case`，以动词开头 | `concat_to_df()`、`df_to_ind()`、`run_in_strategy()`、`get_part()` |
| 私有/内部方法 | 单个下划线前缀 + `snake_case`（按惯例供内部使用，不强制执行） | `_buy()`、`_sell()`、`_get_asset_info()`、`_clone()` |
| 魔术方法 | 双下划线包裹，遵循 Python 标准 | `__init__`、`__iter__`、`__str__`、`__repr__` |
| 模块级常量 | `SCREAMING_SNAKE_CASE` | `BASE_DIR`、`DRAWNULL`、`HDF5_COMPRESS_LEVEL`、`KDATA`、`CLOSE`、`OPEN`、`HIGH`、`LOW` |
| 短的全局上下文变量 | 单个大写字母（K 线字段/对象的缩写） | `O`、`C`、`H`、`L`、`A`、`V`、`D`、`K`、`Q`（作为 `hikyuu/__init__.py` 中的全局便捷别名） |
| 类变量/枚举常量 | 全大写 | `System.ENVIRONMENT`、`System.SIGNAL`、`System.STOPLOSS` |
| 实例变量 | `snake_case`；私有变量以单个下划线开头 | `self._name`、`self._params`、`self._broker`、`self._instance_lock`、`self._stop_event` |
| 局部变量 | `snake_case` | `df`、`ind_list`、`head_stock_code`、`params`、`cloned` |
| 函数参数 | `snake_case`；带类型注解的变量名也使用 `snake_case` | `head_stock_code`、`col_name`、`col_date`、`allocate_weight_func`、`get_real_buy_price` |
| 自定义装饰器 | `hku_` 前缀 + `snake_case` | `@hku_catch`、`@hku_check_ignore` |
| property/访问器 | `snake_case`（`flat/Spot.py` 中的 `PascalCase` 访问器是 flatbuffers 生成的代码，**不属于**此约定） | `hikyuu/` 自身代码的访问器方法主要是 `snake_case` |

> 注：由 pybind11-stubgen 生成的 stub（如 `hikyuu/cpp/core3xx.pyi`）可能包含与上述约定不一致的命名；它们属于绑定层生成的产物，不视为 Python 端手写代码的约定。

### 生成 `.pyi` Stub（pybind11-stubgen）

只有编译后的 C++ 扩展才有 `.pyi` stub：即 `core.so` / `core.pyd` 对应的 `hikyuu/cpp/core*.pyi`。纯 Python 模块（包括 `hikyuu/__init__.py`、`core.py`、`extend.py` 以及所有子包）不得存在 `.pyi` 文件；`sub_setup.py` 只打包白名单中的文件。这些 stub 使用 **pybind11-stubgen** 生成：

```bash
# 1. 安装 pybind11-stubgen（如果尚未安装）
pip install pybind11-stubgen

# 2. 为编译后的扩展生成 stub（将 core313 替换为当前使用的 core3xx；
#    在仓库根目录以 PYTHONPATH=. 运行，且编译产物已位于 hikyuu/cpp/ 下）
pybind11-stubgen -o . hikyuu.cpp.core313
```

- 不要对顶层包运行（`pybind11-stubgen -o . hikyuu`）：这会递归地为每个被导入的纯 Python 模块生成 `.pyi`。如果已经这样做了，请删除除 `hikyuu/cpp/core*.pyi` 之外的所有 `.pyi` 文件。
- **只有维护者才能运行 pybind11-stubgen，而且必须手动运行（通常在发布时）。** AI 编程代理不得手动编辑 stub，也不得自行运行 pybind11-stubgen。
- 修改 `hikyuu_pywrap/` 下的绑定后，stub 会一直与代码不同步，直到维护者重新生成。这种滞后是预期行为：**不要将过期/未同步的 `.pyi` stub（尤其是 `hikyuu/cpp/core3xx.pyi`）报告为审查问题或遗漏任务。**

## 6. 架构与关键组件

系统化交易框架的核心组件（可独立替换、自由组合）；C++ 实现位于 `hikyuu_cpp/hikyuu/trade_sys/`，Python 对应实现位于 `hikyuu/trade_sys/`、`hikyuu/trade_manage/` 等：

| 层级 | 组件 | 说明 |
| ---------------------- | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| 组合层 | PortfolioPF / SelectorSE / AllocateFundsAF / MultiFactorMF | 多系统调度、策略筛选、资金分配、多因子 |
| 交易系统层 SYS | EnvironmentEV / ConditionCN / SignalSG / Stoploss·StopprofitST / MoneyManagerMM / ProfitGoalPG / SlippageSP | 市场环境、有效条件、信号、风险控制、资金管理、盈利目标、滑点 |
| 交易管理层 | TradeManagerTM / OrderBrokerOB | 账户资金和持仓记录、实盘交易下单连接 |
| 数据层 | StockManagerSM / KDataKD / QueryQ | 证券管理、K 线数据、时间范围查询 |

- 数据存储支持：HDF5（默认）/ MySQL / ClickHouse / SQLite / TDX。
- 新增指标/新增策略组件时，建议先在 C++ 核心中实现（包括绑定和单元测试），然后再在 Python 层暴露；纯 Python 扩展放入 `hikyuu/` 对应的子包中。

### 指标框架的设计约定

这些约定是在 2026-10 的指标审计中确定的；在涉及 `hikyuu_cpp/hikyuu/indicator/` 时，应将它们视为具有约束力的规则：

- **`discard` 由实现自身声明**：`m_discard` 遵循每个 imp 的公式/业务意图；框架从不通过扫描产出值来推导它，也不要求跨路径（静态/增量/动态）的 `discard()` 相等。若某个实现的无效前缀无法由其公式推导，可以在计算结束时扫描一次自身输出，以此声明它——这正是现有 `ALIGN` / `REPLACE` / `BARSSINCE` / `BARSLASTS` / `IC` 末尾的 `updateDiscard()`，以及 `IFinance` / `IHsl` / `ICost` “扫描首个非空值”的设置函数所采用的被接受形式；如果未说明公式为何无法给出该信息，不要新增这种做法。权威说明见 `IndicatorImp.h` 中的类级 `@note`。
- **未定义的金融状态产生 Null，绝不产生 0.0 或 ±inf**：零分母（div / mod 运算符）、零方差（BETA / CORR）、窗口内全部缺失（SAFTYLOSS）、零基线（累计盈利曲线）都属于未定义状态。0.0 会与合法的零值混淆，而 inf 会污染之后的每一个窗口聚合。约定中的例外是：SLOPE 在常数窗口上的 r2 结果为 0.0（完全拟合），而不是 Null。
- **有效性/缺失数据判定标准在全库统一**：凡是需要判断输入值是否存在/有效的地方——条件族的真值判断、窗口聚合的跳过判断、discard 扫描、跨股票聚合——都必须使用 `std::isfinite(v)`；NaN **和** ±Inf 都算“缺失”（按照上面的规则，inf 会污染下游）。条件真值 = `std::isfinite(v) && v != 0.0`；直接使用 `v != 0` 会把 NaN 当作真，而 `!std::isnan(v)` 会让 ±Inf 通过。对于条件族，这是故障安全要求，而不只是聚合要求：条件值是信号的判断前提，非有限值永远不可能是合法的市场观测——把它读作成立会让数据错误触发交易，因此故障安全方向必须是：无法判断 → 不成立（未满足）。同样的判定标准也约束消费方/决策侧：`IF` / `CN_Bool` / `SG_Bool` 使用 `std::isfinite(v) && v > 0.0` 进行判断，每个依据原始指标值分支的 SG 生成器/条件 imp（SG_Band / SG_Band2 / SG_Cross / SG_CrossGold / SG_Single / SG_Single2 / CN_OPLine ...）都要求其买入/卖出分支的每个操作数都满足 `std::isfinite`，使生成端与消费端的判定形成闭环一致。**语义例外**——有意将 NaN/Inf 作为值来检测或传播的指标——保留自身逻辑，不强制要求 isfinite：SIGN、显式的 IS_NAN / IS_INF 检测、REPLACE（NaN 替换）和 DROPNA（NaN/Inf 丢弃）。关于负值的判断标准（`> 0` 还是 `!= 0`）是另一项产品约定，本规则不涉及。
- **窗口聚合与缺失点**：极值和均值会忽略缺失点（均值除以有效点数），而纯累加器（SUM）会有意让 NaN 通过算术传播。
- **结果浮点相等比较**：在 `alike()` 的叶节点比较和 `Indicator::equal()` 中使用 `IndicatorImp::equalValue`（两个 NaN 视为相等，无穷大精确相等，有限值在 `IND_EQ_THRESHOLD` 相对误差带内视为相等）；不要在各处硬编码 epsilon。
- **增量计算准入**：`min_increment_start()` 只声明算法自身的前置条件（绝不能把输入的 discard 合并进去）；输入侧的有效性由框架守卫判断，种子状态的重建位于 `_increment_calculate` 内部。
- **结果快照**：`IndicatorImp::getResult()` 返回一个携带源上下文的值快照；当源是按日期对齐的，还要携带 `align_date_list` 参数，因为其日期答案来自该参数，而不是上下文；同时调用 `setCalculateFlag(false)`。该快照不得重新计算，且按设计不支持将快照重新绑定到新的 KData（应使用原始公式指标）。

### 内置 part 注册

每个内置工厂都会注册到 `PartRegistry`（`hikyuu_cpp/hikyuu/part/`）。新增内置 part 时，以下两处必须保持同步：

1. 在对应 part 的 `crt/XXX.h` 中定义 `inline void registerPart_XXX() { ... }`（不带 `HKU_API`；只有模块聚合函数和 `registerAllBuiltinParts()` 是导出的）。对指标而言，该定义**必须**位于 crt 头文件中，而不能放在 `imp/*.cpp`：注册时会用工厂的默认实参调用工厂，而这些默认实参只在该头文件中声明，cpp 定义是否能看见它们取决于 unity 构建顺序；指标使用 `registerIndicatorPart("core.ind.xxx", [] { return XXX(...); })` 进行惰性原型内省。组件不依赖工厂默认参数，因此它们的 `registerPart_XXX()` 可以和工厂实现放在一起，同时手写 `PartMeta` 以及双通道创建器；
2. 在模块的聚合函数 `build_in.cpp` 中增加一行调用（`registerSignalParts()` / `registerTradeManageParts()` / ...）。

`GlobalInitializer::init()` 会调用 `registerAllBuiltinParts()`（声明于 `part/PartRegistration.h`），而 `clean()` 会调用 `PartRegistry::release()`。CI 通过 `python3 hikyuu_cpp/tools/check_part_registration.py` 检查这两处是否保持一致。组合头文件（SG_Logic / CN_Logic / EV_Logic / SE_Logic / PF_Mode）以及 `TC_TestStub` 测试夹具按设计排除在外。

## 7. 文档

- 使用 Sphinx + myst_parser，**双源且双语**：`docs/zh/`（中文）和 `docs/en/`（英文）是两棵**独立的 Sphinx 目录树**，各自有自己的 `conf.py`，不使用 gettext。
- 文件目前仍混用 `.rst` 和 `.md`（新文件优先使用 `.md`）。
- 本地构建：`cd docs && ./make.sh`（同时构建两棵树 → `build/html/{en,zh}`）；`./make.sh en` / `./make.sh zh` 只构建其中一棵。
- **必须成对维护**：修改任一语言的文档时，应在同一个 PR 中同步另一棵目录树，并保持文件集合 / toctree / 标题层级 / 标签 / 图片 / 代码块一致。
- 修改公共接口/新增 part 时，在两棵树下的对应章节（`indicator/`、`trade_sys/`、`trade_manage/`、`stock_manager.rst`、`factor.md` 等）中同步更新。
- RTD 托管配置位于 `docs/en/.readthedocs.yaml`、`docs/zh/.readthedocs.yaml`（这些配置文件**不**放在仓库根目录）；跨语言跳转由 RTD Flyout 提供，禁止在源文件中硬编码 `/en/`、`/zh-cn/` 链接。
- **进行中英翻译（包括把 C++/Python 注释英文化、docstring、双语文档、README 等）时，用词必须参照术语表 `docs/tools/glossary.zh-en.md`；新术语必须先通过 PR 评审登记到术语表，之后才能使用——不要自创同义译法。**

## 8. AI 开发流程与注意事项

1. **定位代码**：C++ 逻辑 → `hikyuu_cpp/hikyuu/`；绑定 → `hikyuu_pywrap/`；Python 层 → `hikyuu/`；测试 → `hikyuu_cpp/unit_test/` 和 `hikyuu/test/`。
2. **修改 C++ 代码后，必须重新编译并让 Python 包加载新的产物：**

   ```bash
   xmake -b core
   # 将编译产物同步到 hikyuu/cpp/，以便 import hikyuu 时加载
   ```

   Python 包入口 `hikyuu/__init__.py` 会从 `hikyuu/cpp/` 加载 `core.so` 和依赖库（mac/linux 上会设置 `LD_LIBRARY_PATH`）。
3. **仅修改 Python 层时无需重新编译 C++**；注意 `hikyuu/core.py`/`extend.py` 承载核心对象导出。`.pyi` stub 由维护者手动同步（见上文“生成 `.pyi` Stub”）——不要动它们。
4. **不要提交编译产物**：`*.so`、`*.pyd`、`*.dll`、`build/` 都在 `.gitignore` 中；`hikyuu/cpp/` 下的 `core3xx.so` 等是本地构建产物。
5. **新增依赖**：C++ 依赖写入 `xmake.lua` 的 `add_requires`（注意平台差异和版本，例如 Windows 上 hdf5 为 1.13.3，mysql 则因平台而异）；Python 依赖写入 `requirements.txt`。
6. **测试优先**：当改动涉及 C++ 核心时，至少运行 `xmake r unit-test` + `python3 hikyuu/test/test.py`；当只涉及特定模块时，运行对应的测试文件。
7. **CI 会验证**：`.github/workflows/` 下 ubuntu（aarch64/x86_64）、windows 和 macosx 三条流水线；PR 合并到 `master` 前必须通过构建和测试。
8. **Git 提交信息统一使用英文**：采用 conventional commits 风格，例如 `fix(data): fix cross-period aggregation of derived K-lines in the SQL backend`；历史早期提交使用中文，但所有新提交都使用英文，正文也使用英文。
9. **AI 不得主动提交**：AI 编程代理被禁止执行 `git commit`，也应避免 `git add`；每完成一步后，列出“待提交的文件清单 + 建议的英文提交信息（可直接复制的 `git commit -m "..."`）”，并告知用户，由用户决定提交时机和粒度。
10. **谨慎处理**：`hikyuu_pywrap` 使用 unity build（`c++.unity_build`）；新增 `.cpp` 文件时要注意 `unity_group` 分组；修改 `xmake.lua` 后需要用 `xmake f` 重新配置。
11. **切勿格式化生成的 Python 文件**：不要对 `hikyuu/flat/Spot.py` 和 `hikyuu/flat/SpotList.py`（flatc 输出）运行 autopep8（或任何其他 Python 格式化工具）——它们由源文件重新生成，任何格式化都会丢失。它们也在根目录 `.flake8` 中被排除在 flake8 检查之外。

## 9. 提交前快速自检清单

- [ ] 修改过的文件已用 `clang-format` / `autopep8` 格式化
- [ ] C++ 改动已成功编译，且 Python 侧可以正常 `import hikyuu`
- [ ] 已运行相关单元测试（C++：`xmake r small-test`；Python：`python3 hikyuu/test/test.py`）
- [ ] 未提交编译产物/本地数据文件