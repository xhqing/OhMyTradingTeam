---
name: repo-sync
description: 当用户需要同步同一个项目的 Public 和 Private Git 仓库时使用此技能。支持基于最新提交时间戳的双向同步（提交更新的仓库作为源）。Public 到 Private 同步所有文件，Private 到 Public 同步除可配置的排除列表之外的所有文件。同步前会验证两个仓库是否干净。当用户提及同步仓库、仓库同步、镜像 public/private 仓库或涉及两个关联 Git 仓库的类似任务时触发。本技能通过 repo-sync 提供的 post-commit Git 钩子在提交成功后自动触发同步。
---

# 仓库同步

## 概述

同步一个项目的 Public 和 Private Git 仓库。同步方向根据两个仓库最新提交的时间戳自动确定 — 提交更新的仓库作为源。执行同步前，会验证两个仓库均处于干净状态（无未提交或未暂存的变更）。

## Git 提交后自动触发

本技能通过 repo-sync 提供的 `post-commit` Git 钩子在提交成功后自动触发同步。钩子会在 `git commit` **成功完成后** 执行同步脚本，此时仓库已恢复干净状态，不会出现因仓库不干净而无限阻塞的问题。

安装方式：

```bash
python3 scripts/install_hooks.py
```

或指定自定义配置：

```bash
python3 scripts/install_hooks.py -c /path/to/sync_config.yaml
```

安装完成后，每次在 Public 或 Private 仓库中执行 `git commit` 并成功后，钩子会自动调用：

```bash
python3 scripts/sync_repos.py
```

如果当前工作目录与配置中仓库路径不匹配，静默跳过不执行任何操作。

## 工作流程

### 步骤 1：验证配置

同步脚本依赖 YAML 配置文件。当用户请求同步时，首先验证配置文件存在且字段完整：

- 默认配置路径：`assets/sync_config.yaml`（相对于技能目录）
- 备选方案：通过 `-c <path>` 指定自定义配置路径

如果配置文件不存在，帮助用户基于 `assets/sync_config.yaml` 创建一份。需要详细配置帮助时加载 `references/config_reference.md`。

必需字段：
- `public_dir` — Public 仓库路径
- `private_dir` — Private 仓库路径
- `private_only_files` —（可选）Private → Public 同步时需要排除的文件/目录

### 步骤 2：检查仓库状态

同步前确保两个仓库干净：

```bash
git -C <repo_path> status --porcelain
```

两个仓库的输出必须为空。如果任一仓库存在未提交或未暂存的变更，拒绝继续并提示用户先清理。

### 步骤 3：确定同步方向

比较两个仓库的最新提交时间戳：

- 对每个仓库执行 `git log -1 --format=%ct`
- 时间戳**更新**的仓库作为源
- 如果时间戳相同，进一步比对 HEAD hash：hash 一致则跳过，不一致则列出差异并警告

### 步骤 4：安全检查 — 验证差异仅来自最新提交

执行同步前，验证源仓库和目标仓库之间的文件差异**仅**由源仓库最新提交（目标仓库缺少的提交）引入。这可以防止仓库意外分支偏离时造成覆盖。

检查逻辑如下：
- 尝试找到两个仓库的共同祖先提交（`git merge-base`）
- 如果找到：预期差异 = 从共同祖先到源 HEAD 之间的所有变更文件
- 如果未找到（无共享历史）：预期差异 = 源仓库最近一次提交的变更文件
- 将实际文件差异（通过目录之间的 `git diff`）与预期差异集合进行比较
- 如果存在不在预期集合中的额外差异文件 → **警告并中止**

检查失败时：
- 脚本列出所有意外的额外差异文件
- 同步中止，提示手动解决
- 使用 `--force` 跳过此检查并强制执行

### 步骤 5：执行同步

运行同步脚本：

```bash
python3 scripts/sync_repos.py [-c <config_path>] [-d <direction>] [--dry-run] [--force]
```

参数说明：
- `-c, --config` — 自定义配置文件路径
- `-d, --direction` — `auto`（默认，以最新提交为准）、`public-to-private` 或 `private-to-public`
- `--dry-run` — 预览操作，不做实际修改
- `--force` — 跳过安全检查（步骤 4），强制执行同步

同步规则：
- **Public → Private**：全部文件同步，不排除任何内容
- **Private → Public**：匹配 `private_only_files` 模式的文件被排除

### 步骤 6：报告结果

同步完成后：
- 脚本显示目标仓库的 git 状态摘要
- 告知用户是否有待手动提交的变更
- 同步脚本**不会**自动提交 — 这由用户自行负责

## 配置参考

详细的配置格式和示例请参阅 `references/config_reference.md`。

## 依赖

同步脚本需要：
- Python 3.7+
- PyYAML（`pip install pyyaml`）
- Git CLI（在 PATH 中可用）
- rsync（推荐；不可用时回退到纯 Python 实现）
