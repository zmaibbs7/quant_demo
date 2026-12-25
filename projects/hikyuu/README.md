# Hikyuu 源码学习与联合调试

在 macOS 上启动 Docker，安装 VS Code、Dev Containers 扩展并启用命令行工具 `code`。在本目录运行：

```sh
make vscode
```

首次启动会下载 [Hikyuu 3.0.3](https://github.com/fasiondog/hikyuu/tree/3.0.3)，打开以 `/workspace` 为根目录的容器，安装扩展并执行 [首次构建](scripts/build_core.sh)。首次拉取 C++ 依赖、编译和索引需要时间。等待 Dev Containers 创建日志中的构建完成，再按 F5。首次导入 Hikyuu 还可能联网初始化策略仓库。本机首次初始化时出现过 `PG_NoGoal` 注册错误，重启 Python 后未再出现，MA 示例不依赖该组件。

| 宿主机命令 | 用途 |
| --- | --- |
| `make fetch` | 只下载源码到 `src/hikyuu`。已有源码保留，不自动更新。 |
| `make build` | 预先构建工具链镜像，缺少源码时自动获取。 |
| `make vscode` | 日常入口。Dev Containers 使用相同 Dockerfile 和构建缓存，在挂载后编译本地扩展。 |

## 启动 HikyuuTDX

HikyuuTDX 使用图形窗口。macOS 首次使用需要安装 XQuartz：

```sh
brew install --cask xquartz
open -a XQuartz
```

在 XQuartz 的 **Settings → Security** 中启用 **Allow connections from network clients**。完全退出并重新启动 XQuartz，使设置生效。首次安装后若无法启动，退出 macOS 账户再重新登录。然后在 Mac 终端执行：

```sh
/opt/X11/bin/xhost +localhost
```

确认 OrbStack 或 Docker 已启动。在 Mac 终端进入 Hikyuu 项目目录，首次修改容器配置后重建一次 Dev Container，再打开工作区：

```sh
cd /Users/zmf/Project/quant_demo/projects/hikyuu
make vscode
```

在打开的 **Hikyuu development** 容器终端启动：

```sh
python -m hikyuu.gui.HikyuuTDX
```

首次在窗口中配置数据源并保存。默认行情目录 `/root/stock` 对应项目的 `data/`，配置保存在 Docker 卷 `hikyuu-config`，重建容器后保留。XQuartz 需保持运行，之后打开 GUI 前在 Mac 终端执行一次 `/opt/X11/bin/xhost +localhost`。

若提示找不到 `hikyuu`，检查当前打开的是否为 Hikyuu 容器。若提示无法连接 `host.docker.internal:0`，确认 XQuartz 允许网络连接，并在更改设置后完整退出、重新启动，然后再次运行 `xhost`。这一配置允许本机授权的 X11 连接，使用完可执行 `/opt/X11/bin/xhost -localhost` 撤销授权。

## 工作区和三个独立示例

容器的 `/workspace` 仅挂载 `src`、`.vscode`、`data`、`outputs` 和 `notes`。旧容器需要执行一次 **Dev Containers: Rebuild Container** 才能更新挂载。宿主机的构建脚本以只读方式挂载在 `/opt/hikyuu-tools`。

在容器的 `/workspace` 下任选一个示例运行。三个示例均自带数据，不读取其他示例的文件。

| 示例 | 命令 | 结果 |
| --- | --- | --- |
| [指标入门](src/demo/01_getting_started/README.md) | `python src/demo/01_getting_started/main.py` | MA2 与调试 PID |
| [双均线图](src/demo/02_ma_crossover/README.md) | `python src/demo/02_ma_crossover/main.py` | 用宿主机浏览器打开 `outputs/ma_crossover.html` |
| [七日回测](src/demo/03_backtest/README.md) | `python src/demo/03_backtest/main.py` | 两笔成交与期末现金 |

## 跟踪一次均线计算

1. 打开 [main.py](src/demo/01_getting_started/main.py)，在标注的计算行和输出行设 Python 断点。打开 [IMa.cpp](src/hikyuu/hikyuu_cpp/hikyuu/indicator/imp/IMa.cpp)，在 `IMa::_calculate` 中的 `int n = getParam<int>("n");` 设 C++ 断点。
2. 在“运行和调试”中选 **1. Python: MA**，按 F5。等待停在计算行。终端会打印包路径、原生扩展路径和 Python PID。两条路径均应在 `/workspace/src/hikyuu` 下。
3. 保持 Python 暂停，用调试下拉框选择 **2. C++: attach to Python PID**，点击绿色启动按钮，选择刚打印的 PID。若 GDB 初始暂停，先继续 GDB。切回 Python 会话并继续。
4. 在 C++ 断点检查调用栈和 `total`（7），单步后看 `n`（2）。继续 GDB，Python 会停在输出行，检查 `values[-1]`（10）。两个调试器连接的是同一进程。结束时继续 Python 让脚本退出。

## 源码跳转和重编译

- Python 使用 Pylance。在 [上游示例](src/hikyuu/hikyuu/test/tools/multimarket_acceptance.py) 中找到 `hikyuu.load_hikyuu`，用 F12 查看其在 `hikyuu/__init__.py` 中的定义。
- 在 [02 示例](src/demo/02_ma_crossover/main.py) 中把光标放在 `set_krecord_list` 上，按 **Ctrl+Alt+F12**（Mac 为 **Control+Option+F12**，可按需加 Fn），或右键选 **Hikyuu: 跳转到 C++ 实现**。普通 F12 可能同时显示 Pylance 的类型声明和 C++ 候选。首次构建使用上游推荐的 `pybind11-stubgen` 生成 `hikyuu/cpp/core312.pyi`。
- [导航扩展](docker/cpp-navigation/resolve.py) 读取当前 Python 编辑缓冲区，通过调用对象和签名定位本地实现。支持三个示例的常用调用，包括 `Stock`、`get_kdata`、`MA` 和 `system.run`。需要语法完整的 Python 文件，动态类型、复杂别名或未适配的接口可能无法直接定位。
- 在示例中 `bars` 是 Python 列表，[绑定层](src/hikyuu/hikyuu_pywrap/_Stock.cpp#L275) 转换后调用 [Stock.cpp 的右值重载](src/hikyuu/hikyuu_cpp/hikyuu/Stock.cpp#L1507)。如果传入 `h.KRecordList()`，会走 [const 引用重载](src/hikyuu/hikyuu_cpp/hikyuu/Stock.cpp#L1476)。修改 C++ 绑定后重新运行构建脚本即可刷新类型声明。
- 以 MA 为例，在 [pybind11 注册文件](src/hikyuu/hikyuu_pywrap/indicator/_build_in.cpp) 搜索 `"MA"`，再看 [IMa.h](src/hikyuu/hikyuu_cpp/hikyuu/indicator/imp/IMa.h) 中的 `IMa()` 构造函数声明，待索引完成后用 F12 跳到实现。`_calculate` 声明由宏展开，F12 可能定位到基类，直接在 IMa.cpp 中搜索 `IMa::_calculate` 即可。
- C++ 使用 clangd 和上游 Xmake 生成的 `compile_commands.json`。C/C++ 扩展负责 GDB 调试，关闭其重复的 IntelliSense 索引。修改 C++ 后重启 Python 调试，启动前会增量构建。新增文件、改变构建选项或首次构建中断时，在容器内执行 `bash /opt/hikyuu-tools/build_core.sh`。
- 容器终端可执行 `python src/demo/01_getting_started/main.py` 独立检查路径与结果。若断点灰色，先检查扩展路径和所选 PID。容器启用 `SYS_PTRACE` 允许 GDB 附加，只在可信的开发环境使用。

## 上游依据

[Dockerfile](docker/Dockerfile) 沿用 [Dockerfile_dev](https://github.com/fasiondog/hikyuu/blob/3.0.3/docker/Dockerfile_dev) 的 Ubuntu 24.04 和系统依赖。为避免另行克隆默认分支及自动接受 Conda 条款，采用 [Ubuntu CI](https://github.com/fasiondog/hikyuu/blob/3.0.3/.github/workflows/ubuntu.yml) 的 Xmake 3.0.8 和上游 requirements.txt，使用 Python 3.12 虚拟环境。按[上游构建说明](https://github.com/fasiondog/hikyuu/blob/3.0.3/AGENTS.md) 编译 Debug 版 core。Xmake 包和 build 目录缓存在 Docker 卷中。

在 notes 下保存自己的练习。src/hikyuu 整个下载目录被外层 Git 忽略，源码改动需自行备份。
