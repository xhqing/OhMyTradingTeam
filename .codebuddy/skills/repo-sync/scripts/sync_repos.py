#!/usr/bin/env python3
"""
Repository Sync Script
双向同步 Public 和 Private 仓库，以最新 Git 提交的仓库为源进行同步。
支持通过 -d 参数手动指定同步方向，并支持 --push 将同步后的变更推送到远程仓库。
"""

import os
import sys
import subprocess
import shutil
import argparse
from pathlib import Path
from datetime import datetime

try:
    import yaml
except ImportError:
    print("[ERROR] 缺少 PyYAML 依赖，请运行: pip install pyyaml")
    sys.exit(1)


def run_git(repo_path, *args, env=None):
    """在指定仓库路径执行 git 命令，返回 (returncode, stdout, stderr)。"""
    run_env = os.environ.copy()
    if env:
        run_env.update(env)
    result = subprocess.run(
        ["git", "-C", str(repo_path)] + list(args),
        capture_output=True, text=True, env=run_env
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def run_git_raw(*args):
    """执行 git 命令（不指定 -C 目录），返回 (returncode, stdout, stderr)。"""
    result = subprocess.run(
        ["git"] + list(args),
        capture_output=True, text=True
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def is_git_repo(repo_path):
    """检查目录是否是一个 Git 仓库（包含 .git 目录或文件）。"""
    git_dir = Path(repo_path) / ".git"
    return git_dir.exists()


def has_commits(repo_path):
    """检查 Git 仓库是否已有提交记录。"""
    code, _, _ = run_git(repo_path, "log", "-1", "--oneline")
    return code == 0


def init_git_repo(repo_path):
    """将目录初始化为 Git 仓库。"""
    print(f"  [INFO] 初始化 Git 仓库: {repo_path}")
    code, _, stderr = run_git(repo_path, "init")
    if code != 0:
        print(f"  [ERROR] git init 失败: {repo_path}\n{stderr}")
        sys.exit(1)


def create_initial_commit(repo_path, message="init: auto-initialized by repo-sync"):
    """在指定仓库创建初始提交；如果没有可提交文件则创建空提交。"""
    print(f"  [INFO] 创建初始提交: {repo_path}")
    # 使用默认 author/committer，避免依赖全局 git config
    env = {
        "GIT_AUTHOR_NAME": "repo-sync",
        "GIT_AUTHOR_EMAIL": "repo-sync@local",
        "GIT_COMMITTER_NAME": "repo-sync",
        "GIT_COMMITTER_EMAIL": "repo-sync@local",
    }

    code, _, stderr = run_git(repo_path, "add", "-A")
    if code != 0:
        print(f"  [ERROR] git add 失败: {repo_path}\n{stderr}")
        sys.exit(1)

    # 检查是否有已暂存的变更
    code, _, _ = run_git(repo_path, "diff", "--cached", "--quiet")
    if code == 0:
        # 没有可提交内容，创建空提交
        code, _, stderr = run_git(repo_path, "commit", "--allow-empty", "-m", message, env=env)
    else:
        code, _, stderr = run_git(repo_path, "commit", "-m", message, env=env)

    if code != 0:
        print(f"  [ERROR] 初始提交失败: {repo_path}\n{stderr}")
        sys.exit(1)
    print(f"  [OK] 初始提交完成")


def is_repo_clean(repo_path):
    """检查仓库是否干净（没有未暂存和未提交的变更）。非 Git 目录视为干净。"""
    if not is_git_repo(repo_path):
        return True
    code, stdout, stderr = run_git(repo_path, "status", "--porcelain")
    if code != 0:
        print(f"[ERROR] 无法检查仓库状态: {repo_path}\n{stderr}")
        sys.exit(1)
    return stdout == ""


def get_latest_commit_time(repo_path, branch=None):
    """
    获取仓库最新提交的时间戳。
    返回 datetime 对象，或在没有提交/非 Git 目录时返回 datetime.min。
    """
    if not is_git_repo(repo_path):
        return datetime.min

    args = ["log", "-1", "--format=%ct"]
    if branch:
        args.append(branch)

    code, stdout, stderr = run_git(repo_path, *args)
    if code != 0:
        if "does not have any commits" in stderr.lower():
            return datetime.min
        print(f"[ERROR] 获取最新提交失败: {repo_path}\n{stderr}")
        sys.exit(1)
    if not stdout:
        return datetime.min
    return datetime.fromtimestamp(int(stdout))


def get_head_hash(repo_path):
    """获取仓库 HEAD 的完整 commit hash。非 Git 目录返回 None。"""
    if not is_git_repo(repo_path):
        return None
    code, stdout, stderr = run_git(repo_path, "rev-parse", "HEAD")
    if code != 0:
        print(f"[ERROR] 获取 HEAD 失败: {repo_path}\n{stderr}")
        sys.exit(1)
    return stdout


def push_repo(repo_path, remote, branch):
    """将指定仓库推送到远程分支。非 Git 目录会自动初始化，无提交时会自动创建初始提交。"""
    if not is_git_repo(repo_path):
        init_git_repo(repo_path)

    if not has_commits(repo_path):
        create_initial_commit(repo_path)

    print(f"  推送 {repo_path} -> {remote}/{branch} ...")
    code, stdout, stderr = run_git(repo_path, "push", remote, branch)
    if code != 0:
        print(f"  [ERROR] 推送失败: {repo_path}\n{stderr}")
        sys.exit(1)
    if stdout:
        print(f"  {stdout}")
    print(f"  [OK] 推送成功")


def get_actual_diff_files(source_repo, target_repo, exclude_files=None):
    """
    获取源仓库和目标仓库之间实际有差异的文件列表。
    使用 git diff 比较两个目录（工作区级别的文件内容差异）。
    """
    _, diff_output, _ = run_git_raw(
        "diff", "--name-only", str(source_repo), str(target_repo)
    )
    if not diff_output:
        return set()

    files = set(diff_output.split("\n"))
    if exclude_files:
        files = {f for f in files
                 if not any(Path(f).match(p) for p in exclude_files)}
    return files


def check_sync_safety(source_repo, target_repo, exclude_files=None):
    """
    验证两个仓库之间的文件差异仅限于源仓库最新提交引入的变更。

    策略：
    1. 尝试通过 git merge-base 找到两个仓库的共同祖先
    2. 如果找到，则获取从共同祖先到源仓库 HEAD 之间的文件变更集合（预期差异）
    3. 如果未找到，回退到仅取源仓库最近一次提交的变更（预期差异）
    4. 比较实际差异文件集合与预期差异文件集合
    5. 如果存在额外的差异文件，则视为不安全，返回警告

    返回: (is_safe: bool, message: str, extra_files: list)
    """
    source = Path(source_repo)
    target = Path(target_repo)

    # Step A: 获取实际差异文件（源和目标之间的文件级差异）
    actual_diff = get_actual_diff_files(source, target, exclude_files)

    if not actual_diff:
        return True, "两个仓库无文件差异，无需同步", []

    # Step B: 尝试找到共同祖先，获取预期差异文件集合
    code, merge_base, _ = run_git(source, "merge-base", str(target))
    expected_changed = set()

    if code == 0 and merge_base:
        # 可以追溯历史：获取从共同祖先到源 HEAD 的所有变更文件
        _, src_changed, _ = run_git(
            source, "diff", "--name-only", merge_base, "HEAD"
        )
        if src_changed:
            expected_changed = set(src_changed.split("\n"))
        ref_desc = f"共同祖先 ({merge_base[:7]}) 到源 HEAD 之间的变更"
    else:
        # 无法追溯历史：仅取源仓库最近一次提交的变更
        _, latest_changed, _ = run_git(
            source, "diff", "--name-only", "HEAD~1", "HEAD"
        )
        if latest_changed:
            expected_changed = set(latest_changed.split("\n"))
        ref_desc = "源仓库最近一次提交 (HEAD) 的变更"

    # Step C: 比较实际差异和预期差异
    extra_files = actual_diff - expected_changed

    if extra_files:
        msg = (
            f"检测到非最新提交引入的额外差异文件！\n"
            f"  参考基准: {ref_desc}\n"
            f"  预期变更文件数: {len(expected_changed)}\n"
            f"  实际差异文件数: {len(actual_diff)}\n"
            f"  额外差异文件数: {len(extra_files)}"
        )
        return False, msg, sorted(extra_files)

    return True, f"差异验证通过（预期 {len(expected_changed)} 个文件，实际 {len(actual_diff)} 个文件）", []


def sync_repos(source_dir, target_dir, exclude_files=None):
    """
    将 source_dir 同步到 target_dir。

    同步策略：
    - 使用 rsync 如果可用，否则回退到 shutil.copytree + 手动删除
    - 排除 exclude_files 中指定的文件列表
    """
    source = Path(source_dir).resolve()
    target = Path(target_dir).resolve()

    if not source.exists():
        print(f"[ERROR] 源目录不存在: {source}")
        sys.exit(1)
    if not target.exists():
        print(f"[ERROR] 目标目录不存在: {target}")
        sys.exit(1)

    # 构建 rsync 命令
    rsync_cmd = ["rsync", "-av", "--delete"]
    # 始终排除 .git 目录，避免把 Git 元数据同步到目标
    rsync_cmd.extend(["--exclude", ".git"])
    if exclude_files:
        for pattern in exclude_files:
            rsync_cmd.extend(["--exclude", pattern])

    # 确保源路径以 / 结尾（同步内容而非目录本身）
    rsync_cmd.append(f"{source}/")
    rsync_cmd.append(f"{target}/")

    try:
        result = subprocess.run(rsync_cmd, capture_output=True, text=True, errors='replace')
        if result.returncode != 0:
            print(f"[ERROR] rsync 执行失败:\n{result.stderr}")
            sys.exit(1)
        print(f"[OK] rsync 同步完成")
    except FileNotFoundError:
        # rsync 不可用，回退到纯 Python 实现
        print("[WARN] rsync 不可用，使用 Python 回退方案")
        _sync_with_python(source, target, exclude_files)


def _sync_with_python(source, target, exclude_files=None):
    """
    使用 Python 标准库实现类似 rsync 的功能。
    """
    exclude_patterns = exclude_files or []

    def should_exclude(rel_path):
        if rel_path == ".git" or rel_path.startswith(".git/"):
            return True
        for pattern in exclude_patterns:
            if Path(rel_path).match(pattern):
                return True
        return False

    # 收集源文件
    source_files = set()
    for item in source.rglob("*"):
        rel = item.relative_to(source)
        rel_str = str(rel)
        if should_exclude(rel_str):
            continue
        if item.is_file():
            source_files.add(rel)

    # 收集目标文件
    target_files = set()
    for item in target.rglob("*"):
        rel = item.relative_to(target)
        if should_exclude(str(rel)):
            continue
        if item.is_file():
            target_files.add(rel)

    # 删除目标中多余的（排除受保护的文件）
    for rel in target_files - source_files:
        target_file = target / rel
        target_file.unlink()
        print(f"  [DEL] {rel}")

    # 复制/更新文件
    for rel in source_files:
        src_file = source / rel
        dst_file = target / rel
        dst_file.parent.mkdir(parents=True, exist_ok=True)

        if not dst_file.exists() or os.path.getmtime(src_file) > os.path.getmtime(dst_file):
            shutil.copy2(src_file, dst_file)
            print(f"  [CP]  {rel}")

    # 清理目标空目录（排除受保护的）
    for item in sorted(target.rglob("*"), reverse=True):
        if item.is_dir():
            rel = item.relative_to(target)
            rel_str = str(rel)
            if should_exclude(rel_str):
                continue
            try:
                item.rmdir()
                print(f"  [RM]  {rel_str}/")
            except OSError:
                pass

    print("[OK] Python 同步完成")


def load_config(config_path):
    """加载 YAML 配置文件，返回项目配置字典。"""
    path = Path(config_path)
    if not path.exists():
        print(f"[ERROR] 配置文件不存在: {config_path}")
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


def main():
    parser = argparse.ArgumentParser(
        description="双向同步 Public 和 Private 仓库"
    )
    parser.add_argument(
        "-c", "--config",
        default=None,
        help="配置文件路径（默认: assets/sync_config.yaml）"
    )
    parser.add_argument(
        "-d", "--direction",
        choices=["auto", "public-to-private", "private-to-public"],
        default="auto",
        help="同步方向: auto（默认，以最新提交为准）、public-to-private、private-to-public"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅显示将要执行的操作，不实际同步"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="强制同步，跳过差异安全检查"
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="本地同步完成后，将 Public 和 Private 仓库推送到各自的远程仓库"
    )

    args = parser.parse_args()

    # 确定配置文件路径
    if args.config:
        config_path = args.config
    else:
        script_dir = Path(__file__).resolve().parent
        config_path = script_dir.parent / "assets" / "sync_config.yaml"

    print(f"[INFO] 使用配置文件: {config_path}")
    config = load_config(config_path)

    public_dir = Path(config["public_dir"]).resolve()
    private_dir = Path(config["private_dir"]).resolve()
    private_only_files = config.get("private_only_files", [])

    public_remote = config.get("public_remote", "origin")
    private_remote = config.get("private_remote", "origin")
    public_branch = config.get("public_branch", "main")
    private_branch = config.get("private_branch", "main")

    public_is_git = is_git_repo(public_dir)
    private_is_git = is_git_repo(private_dir)

    print(f"[INFO] Public  仓库: {public_dir}")
    print(f"[INFO] Private 仓库: {private_dir}")

    # Step 1: 检查两个仓库是否干净
    print("\n[STEP 1] 检查仓库状态...")
    for label, repo_path, is_git in [
        ("Public", public_dir, public_is_git),
        ("Private", private_dir, private_is_git),
    ]:
        if not is_repo_clean(repo_path):
            print(f"[ERROR] {label} 仓库不干净，存在未暂存或未提交的变更: {repo_path}")
            print("请先提交或暂存所有变更后再执行同步。")
            sys.exit(1)
        if is_git:
            print(f"  [OK] {label} 仓库干净")
        else:
            print(f"  [OK] {label} 不是 Git 目录，视为干净")

    # Step 2: 确定同步方向
    print("\n[STEP 2] 确定同步方向...")

    public_latest = get_latest_commit_time(public_dir)
    private_latest = get_latest_commit_time(private_dir)

    print(f"  Public  最新提交: {public_latest.strftime('%Y-%m-%d %H:%M:%S') if public_latest != datetime.min else '无提交'}")
    print(f"  Private 最新提交: {private_latest.strftime('%Y-%m-%d %H:%M:%S') if private_latest != datetime.min else '无提交'}")

    if args.direction == "auto":
        if public_latest == datetime.min and private_latest == datetime.min:
            print("[ERROR] 两个仓库都没有提交记录，无法确定同步方向")
            sys.exit(1)

        if public_latest > private_latest:
            direction = "public-to-private"
            print(f"  [INFO] Public 仓库更新 → Public → Private")
        elif private_latest > public_latest:
            direction = "private-to-public"
            print(f"  [INFO] Private 仓库更新 → Private → Public")
        else:
            # 提交时间相同，进一步比对内容
            pub_head = get_head_hash(public_dir)
            pri_head = get_head_hash(private_dir)
            if pub_head == pri_head:
                print("  [INFO] 两个仓库提交时间和内容完全一致，无需同步")
                sys.exit(0)
            else:
                # 时间相同但内容不同，发出警告
                print("  [WARN] 两个仓库提交时间相同但 HEAD 不一致！")
                print(f"    Public  HEAD:  {pub_head}")
                print(f"    Private HEAD:  {pri_head}")
                print("  [INFO] 正在分析文件差异...")
                diff_files = get_actual_diff_files(public_dir, private_dir, private_only_files)
                if diff_files:
                    print(f"  差异文件 ({len(diff_files)} 个):")
                    for f in sorted(diff_files):
                        print(f"    - {f}")
                    print(
                        "\n  [ABORT] 提交时间相同但文件内容不一致，存在冲突风险。\n"
                        "  请手动检查并解决差异后重新同步。"
                    )
                else:
                    # 排除文件之外的内容一致
                    print("  [OK] 排除 private_only_files 后无实际差异")
                sys.exit(1)
    else:
        direction = args.direction

    # 根据方向确定 source / target / exclude
    if direction == "public-to-private":
        source = public_dir
        target = private_dir
        exclude = None
        source_is_git = public_is_git
        target_is_git = private_is_git
    else:
        source = private_dir
        target = public_dir
        exclude = private_only_files
        source_is_git = private_is_git
        target_is_git = public_is_git

    # Step 3: 差异安全检查
    print(f"\n[STEP 3] 差异安全检查...")

    if not args.force:
        if not source_is_git or not target_is_git:
            print("  [INFO] 源或目标不是 Git 仓库，跳过基于 Git 的差异安全检查")
        else:
            is_safe, safety_msg, extra_files = check_sync_safety(source, target, exclude)
            if is_safe:
                print(f"  [OK] {safety_msg}")
            else:
                print(f"  [WARN] {safety_msg}")
                print(f"  额外差异文件列表:")
                for f in extra_files:
                    print(f"    - {f}")
                print(
                    "\n  [ABORT] 由于存在非最新提交引入的额外差异，同步已暂停。\n"
                    "  这可能意味着仓库之间存在分支偏离或未同步的历史变更。\n"
                    "  请先手动解决差异，或使用 --force 参数强制同步。"
                )
                sys.exit(1)
    else:
        print("  [INFO] --force 模式，跳过差异安全检查")

    # Step 4: 执行同步
    print(f"\n[STEP 4] 执行同步 ({direction})...")

    if exclude:
        print(f"  排除文件: {exclude}")
    else:
        print("  排除文件: 无（全部同步）")

    if args.dry_run:
        print("\n[DRY RUN] 以下是将要执行的操作:")
        print(f"  从: {source}")
        print(f"  到: {target}")
        if exclude:
            print(f"  排除: {exclude}")
        print("  (未实际执行同步)")
    else:
        sync_repos(source, target, exclude)

    # Step 5: 同步完成后检查目标仓库状态
    print("\n[STEP 5] 同步后检查...")
    if not target_is_git:
        print(f"  [INFO] 目标不是 Git 仓库，跳过 git 状态检查")
    else:
        changed = not is_repo_clean(target)
        if changed:
            print(f"  [INFO] 目标仓库有变更，可能需要手动提交:")
            _, status_out, _ = run_git(target, "status", "--short")
            if status_out:
                print(status_out)
        else:
            print(f"  [OK] 目标仓库无变更（可能内容已一致）")

    print("\n[DONE] 本地同步完成!")

    # Step 6: 推送到远程仓库
    if args.push:
        print("\n[STEP 6] 推送到远程仓库...")
        push_repo(public_dir, public_remote, public_branch)
        push_repo(private_dir, private_remote, private_branch)
        print("\n[DONE] 远程同步完成!")


if __name__ == "__main__":
    main()
