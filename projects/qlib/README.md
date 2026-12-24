# Qlib 源码学习工作区

Qlib 是面向 AI 量化研究的平台，覆盖数据处理、模型训练与预测、策略和回测，并提供工作流管理。本工作区从 [Qlib Releases](https://github.com/microsoft/qlib/releases) 获取最新正式版源码，用于阅读源码和运行学习示例。

## 学习资料

- [官方文档](https://qlib.readthedocs.io/en/latest/)：快速入门、数据接口、模型、工作流和回测；`latest` 可能与固定版本存在差异。
- [官方 README](https://github.com/microsoft/qlib)：安装、框架介绍及示例入口；本地的 `src/qlib/README.md` 和 `src/qlib/docs/` 与下载版本一致。
- [官方示例](https://github.com/microsoft/qlib/tree/main/examples)：数据、模型、工作流和策略等示例，本地对应 `src/qlib/examples/`。
- [GitHub Issues](https://github.com/microsoft/qlib/issues)：搜索已有问题或提问；[Gitter 社区](https://gitter.im/Microsoft/qlib)：官方 README 列出的交流渠道。

## 本工作区目录

```text
projects/qlib/
├── src/
│   ├── qlib/             # 下载的 Qlib 官方源码，不提交到本仓库
│   └── demo/             # 我们编写的策略与环境检查示例
│       └── 01_getting_started/  # 环境与源码导入检查
├── .devcontainer/        # VS Code Dev Containers 配置
├── .vscode/              # Python 解释器、任务和调试配置
├── docker/               # VS Code 与命令行共用的 Dockerfile
├── scripts/              # 镜像构建、容器入口、源码下载与安装脚本
├── data/                 # 本地数据，生成内容不提交
├── outputs/              # 本地运行结果，生成内容不提交
├── notes/                # 学习笔记
├── Makefile              # 构建、进入容器与检查入口
└── constraints.txt       # 参考官方 CI 的依赖约束
```

## Qlib 源码导览

以下路径均相对于 `src/qlib/`：

```text
src/qlib/
├── qlib/                 # 框架主体 Python 包
│   ├── data/             # 数据访问、表达式、数据集和处理
│   ├── model/            # 模型接口与训练、预测相关抽象
│   ├── strategy/         # 策略接口与交易决策
│   ├── backtest/         # 回测、执行与交易相关组件
│   ├── workflow/         # 任务、实验与记录管理
│   ├── contrib/          # 可直接参考的模型、策略和其他扩展
│   ├── rl/               # 强化学习相关组件
│   └── cli/              # 命令行入口
├── examples/             # 官方示例及基准配置
├── docs/                 # 官方文档源码
├── scripts/              # 数据准备等辅助脚本
└── tests/                # 上游测试
```

建议从 `qlib/__init__.py` 的 `init` 入手，结合官方文档阅读 `data/` 与 `workflow/`，再参考 `examples/` 跟踪模型和回测流程。

## 策略 Demo

以下示例使用 Qlib 数据表达式与回测执行器，默认生成固定随机种子的虚拟日线数据，不需要下载行情：

- [双均线金叉死叉](src/demo/02_ma_crossover/README.md)：单标的趋势交易。
- [横截面动量因子](src/demo/03_momentum_factor/README.md)：20 日动量与 Qlib TopK-Drop 组合。
- [布林带均值回归](src/demo/04_bollinger_reversion/README.md)：价格跌破下轨入场、回到中轨退出。

每个 demo 目录只包含自己的 `main.py` 和说明，可直接从文件顶部读到回测结果输出。在容器内运行对应 `main.py`，或在本目录依次使用 `make demo-ma`、`make demo-momentum`、`make demo-bollinger`。每日账户、实际成交、统计和 K 线图（`chart.png`，含买卖点标记）输出到 `outputs/` 的对应目录。交易基于前一交易日收盘信号、下一交易日开盘成交；合成数据和结果仅用于学习，不能作为策略有效性的依据。

## 初始化与运行

安装 Docker 和 VS Code 的 **Dev Containers** 扩展，并确保宿主机可使用 `code` 命令、`curl` 和 `unzip`。在 `projects/qlib` 目录运行：

```sh
./scripts/run_container.sh  # 或 make vscode：直接在 VS Code 中打开 Dev Container
```

脚本只在 `src/qlib/` 不存在时下载最新正式版；已有源码时直接使用，不会自动更新或覆盖。容器以非 root 用户 `develop`（UID/GID 1000，内置 `/opt/venv`）运行，工作区为 `/workspace`，仅挂载 `src/`、`data/`、`outputs/`、`notes/` 与 `.vscode/`（不暴露 `docker/`、`scripts/`、`Makefile` 等基建文件），并复用命名卷 `qlib-vscode-extensions` 缓存扩展。启动后可展开 `src/qlib/` 浏览源码，在调试面板运行 **Qlib: 环境检查**；示例用途和检查内容见 [Demo 说明](src/demo/01_getting_started/README.md)。

命令行同样使用该 Docker 环境：

```sh
make build  # 构建镜像；仅在源码目录不存在时首次下载
make shell  # 进入命令行容器
make check  # 检查源码、Cython 扩展与 Qlib 导入
```

**主动更新源码**才需要运行 `make fetch`。该命令会先删除 `src/qlib/`，再下载并解压最新正式版，旧源码、本地修改和编译产物都会丢失；请先停止使用该目录的容器并备份修改。更新后重新运行 `make build`，并在 VS Code 执行 **Dev Containers: Rebuild Container**。

环境使用 Python 3.11 和 `linux/amd64`；ARM 主机需要 Docker 支持 AMD64 仿真。容器启动时会对挂载的源码执行可编辑安装并编译 Cython 扩展。下载版本记录在 `src/qlib/.qlib-release.json`；依赖未完全锁定，较新版本可能需要调整。
