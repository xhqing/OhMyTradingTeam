#!/usr/bin/env python3
"""
为 Public 和 Private 仓库安装 pre-push 钩子，实现 push 前自动同步并推送远程仓库。
"""

import argparse
import shutil
import stat
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("[ERROR] 缺少 PyYAML 依赖，请运行: pip install pyyaml")
    sys.exit(1)


HOOK_TEMPLATE_NAME = "pre-push"


def load_config(config_path):
    path = Path(config_path).resolve()
    if not path.exists():
        print(f"[ERROR] 配置文件不存在: {path}")
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        try:
            config = yaml.safe_load(f)
        except yaml.YAMLError as e:
            print(f"[ERROR] 配置文件解析失败: {e}")
            sys.exit(1)

    if not config:
        print("[ERROR] 配置文件为空")
        sys.exit(1)

    if "public_dir" not in config:
        print("[ERROR] 配置文件缺少 'public_dir' 字段")
        sys.exit(1)
    if "private_dir" not in config:
        print("[ERROR] 配置文件缺少 'private_dir' 字段")
        sys.exit(1)

    return config


def install_hook(repo_path, scripts_dir, config_path):
    """将 pre-push 钩子安装到指定仓库。"""
    repo = Path(repo_path).resolve()
    git_dir = repo / ".git"
    if not git_dir.is_dir():
        print(f"[ERROR] 不是 Git 仓库: {repo}")
        sys.exit(1)

    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)

    hook_path = hooks_dir / HOOK_TEMPLATE_NAME

    template_path = Path(scripts_dir) / HOOK_TEMPLATE_NAME
    if not template_path.exists():
        print(f"[ERROR] 钩子模板不存在: {template_path}")
        sys.exit(1)

    hook_content = template_path.read_text(encoding="utf-8")
    hook_content = hook_content.replace(
        "__REPO_SYNC_SCRIPTS_DIR__", str(Path(scripts_dir).resolve())
    )
    hook_content = hook_content.replace(
        "__REPO_SYNC_CONFIG_PATH__", str(Path(config_path).resolve()) if config_path else ""
    )

    hook_path.write_text(hook_content, encoding="utf-8")

    # 添加可执行权限
    current_mode = hook_path.stat().st_mode
    hook_path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    print(f"[OK] 已安装 pre-push 钩子: {hook_path}")

    # 移除旧的 post-commit 钩子（如果存在）
    old_hook_path = hooks_dir / "post-commit"
    if old_hook_path.exists():
        old_hook_path.unlink()
        print(f"[OK] 已移除旧的 post-commit 钩子: {old_hook_path}")


def main():
    parser = argparse.ArgumentParser(
        description="为 Public 和 Private 仓库安装 pre-push 同步钩子（push 前自动同步并推送）"
    )
    parser.add_argument(
        "-c", "--config",
        default=None,
        help="配置文件路径（默认: assets/sync_config.yaml）"
    )

    args = parser.parse_args()

    scripts_dir = Path(__file__).resolve().parent

    if args.config:
        config_path = Path(args.config).resolve()
    else:
        config_path = (scripts_dir.parent / "assets" / "sync_config.yaml").resolve()

    print(f"[INFO] 使用配置文件: {config_path}")
    config = load_config(config_path)

    public_dir = Path(config["public_dir"]).resolve()
    private_dir = Path(config["private_dir"]).resolve()

    print(f"[INFO] Public  仓库: {public_dir}")
    print(f"[INFO] Private 仓库: {private_dir}")

    print("\n[STEP 1] 安装 pre-push 钩子...")
    install_hook(public_dir, scripts_dir, config_path)
    install_hook(private_dir, scripts_dir, config_path)

    print("\n[DONE] 安装完成。此后在任一仓库执行 git push 前都会自动触发同步并推送两个仓库。")


if __name__ == "__main__":
    main()
