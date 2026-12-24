# Qlib 开发环境

## Done

- **`CARD-01` 建立 Qlib 工作区骨架** `[tier: low | route: single | scope: README.md,.gitignore,kanban,projects/qlib | depends: none]`：创建工作区和项目索引。AC：项目 README 和工作区目录可访问。

- **`CARD-02` 配置 Qlib 镜像与命令行入口** `[tier: medium | route: single | scope: projects/qlib | depends: CARD-01]`：固定依赖并验证镜像。AC：`make build && make test` 成功。

- **`CARD-04` 接入 Qlib v0.9.8 源码** `[tier: medium | route: single | scope: projects/qlib,.gitmodules,README.md | depends: CARD-02]`：接入上游源码并使用可编辑安装（后续已改为压缩包下载）。AC：`make build && make test` 成功，Qlib 从工作区源码导入。

- **`CARD-05` 下载 Release 源码并完善 Demo 说明** `[tier: medium | route: single | scope: projects/qlib,README.md,.gitignore | depends: CARD-04]`：获取最新正式版压缩包，替换源码并提供中文说明。AC：`make fetch && make build && make test` 成功。

- **`CARD-06` 迁移 demo 目录并更新镜像与启动脚本** `[tier: medium | route: single | scope: projects/qlib/src/demo,projects/qlib/docker,projects/qlib/scripts | depends: CARD-05]`：已完成 `git mv demo src/demo`，按 `develop` + `/opt/venv` + `/opt/qlib-tools/` 改造 `Dockerfile`、`setup_source.sh` 与 CLI 脚本。AC：`make build` 成功且容器 `id=1000(develop)`、`/opt/venv/bin/python`、`/workspace` 精准挂载均已验证通过。

- **`CARD-07` 更新 VS Code 配置、测试路径与文档** `[tier: low | route: single | scope: projects/qlib/.devcontainer,projects/qlib/.vscode,projects/qlib/src/demo,projects/qlib/README.md | depends: CARD-06]`：已完成 `devcontainer.json`、`.vscode/*.json`、`environment_info.py`、`strategy_lab.py`、`test_workspace_scripts.py` 与 README 更新。AC：`make test && make demo-ma` 全部通过，无 `/workspace/qlib` 残留路径。

## In Progress

- **`CARD-03` 配置 VS Code 开发容器** `[tier: medium | route: single | scope: projects/qlib | depends: CARD-02]`：已配置解释器与调试入口；等待人工验证。AC：容器内 demo 跳转和断点调试可用。

## Blocked

无。

## 人工里程碑

检查镜像构建结果，以及 VS Code 中的代码跳转和调试体验。
