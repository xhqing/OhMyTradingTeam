# sync_config.yaml 配置参考

## 配置文件结构

```yaml
public_dir: <Public 仓库本地路径>
private_dir: <Private 仓库本地路径>
public_remote: <Public 远程仓库名称或URL>
private_remote: <Private 远程仓库名称或URL>
public_branch: <Public 分支名>
private_branch: <Private 分支名>
private_only_files:
  - <文件名或glob模式>
```

## 字段说明

| 字段 | 必需 | 说明 |
|------|------|------|
| `public_dir` | ✅ | Public 仓库的本地绝对路径（或相对路径） |
| `private_dir` | ✅ | Private 仓库的本地绝对路径（或相对路径） |
| `public_remote` | ❌ | Public 远程仓库名称，默认 `origin`（用于 `--push`） |
| `private_remote` | ❌ | Private 远程仓库名称，默认 `origin`（用于 `--push`） |
| `public_branch` | ❌ | Public 推送分支，默认 `main`（用于 `--push`） |
| `private_branch` | ❌ | Private 推送分支，默认 `main`（用于 `--push`） |
| `private_only_files` | ❌ | 仅在 Private 仓库保留的文件列表，Private→Public 同步时会排除 |

## 同步规则

### Public → Private（全部同步）
- 当 Public 仓库的提交时间比 Private 仓库更新时触发
- **不会**使用 `private_only_files` 列表
- 所有 Public 文件同步到 Private
- 目标（Private）中多余的文件会被删除

### Private → Public（排除指定文件）
- 当 Private 仓库的提交时间比 Public 仓库更新时触发
- **会使用** `private_only_files` 列表排除指定文件
- `private_only_files` 中列出的文件/目录不会被同步到 Public
- 目标（Public）中多余的文件会被删除，但 `private_only_files` 中的文件除外

## private_only_files 匹配规则

支持类似 `.gitignore` 的 glob 模式：
- `file.txt` — 匹配根目录下的文件
- `config/*.yml` — 匹配 config 目录下的 yml 文件
- `**/secret.*` — 匹配任意层级的 secret.* 文件
- `credentials/` — 匹配 credentials 目录及其所有内容
