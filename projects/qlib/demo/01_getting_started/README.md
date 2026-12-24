# Demo 01：Qlib 开发环境检查

此示例用于确认 Docker 开发环境能使用当前下载的 Qlib 源码，为后续学习数据处理、模型与回测做准备。示例代码中的注释和说明使用中文。

检查内容：

- 读取源码目录的 Release 版本，确认 Qlib 实际导入版本一致。
- 确认 Qlib 和它的 Cython 扩展均从工作区 `src/qlib/` 加载。
- 检查 LightGBM 可以导入，并输出 Python、Qlib 和 LightGBM 版本。

在 `projects/qlib/` 目录下运行：

```sh
make fetch  # 首次运行，或需要更新到最新正式版时执行
make build
make test
```

也可以在 VS Code 中打开此项目，进入开发容器后运行 **Qlib: 环境检查**调试配置，在 `environment_info.py` 或 Qlib 源码中设置断点。检查成功时程序退出码为 0；失败时显示相应错误并返回非零退出码。本示例不需要行情数据，不进行模型训练或回测。
