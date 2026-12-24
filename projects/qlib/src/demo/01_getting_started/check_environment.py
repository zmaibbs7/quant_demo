"""检查 Qlib 开发环境，不下载行情数据。"""

from environment_info import describe_environment


def main() -> None:
    """输出环境信息，并在检查失败时让程序报错退出。"""
    print(describe_environment())
    print("Qlib 和 LightGBM 导入成功，本检查不需要行情数据。")


if __name__ == "__main__":
    main()
