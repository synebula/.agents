---
name: gitea-skills
description: >-
  Automate Gitea releases via REST API for data-hub, data-hub-ui, ems, ems-ui,
  and spc-ui, including semantic version bumping (minor, patch, major), release
  notes generation, tag creation, and local tag syncing. Use when releasing or
  publishing a new version of any of these services.
---

# Gitea Release Skill

通过 Gitea REST API 实现 **data-hub / ems / spc** 三个服务及其前端的自动发版、版本号自增与本地 Tag 同步。

## 1. 适用仓库

| 服务 | 源码目录 | Gitea 仓库 | 镜像 |
|------|----------|------------|------|
| data-hub 后端 | `~/data/projects/data-hub` | `facility/data-hub` | `data-hub` |
| data-hub 前端 | `~/data/projects/data-hub-ui` | `facility/data-hub-ui` | `data-hub-ui` |
| ems 后端 | `~/data/projects/ems` | `facility/ems` | `ems` |
| ems 前端 | `~/data/projects/ems-ui` | `facility/ems-ui` | `ems-ui` |
| spc 前端 | `~/data/projects/spc-ui` | `facility/spc-ui` | `spc-ui` |
| spc 后端 | 复用 `~/data/projects/ems` | `facility/ems` | 随 EMS 发版，不单独发布 |

> 发版只创建 Tag / Release；镜像由各仓库 `.gitea/workflows/release.yml` 在推送 `v*` Tag 时构建。发布成功后，到 `4.publish` 按目标环境的部署说明执行 save → sync → update。

## 2. Token 配置（脱敏）

脚本按以下优先级读取 Token，不会打印 Token 内容：

1. `-token` 参数
2. `GITEA_TOKEN` 环境变量
3. `-token-file` 参数或 `GITEA_TOKEN_FILE` 环境变量
4. 默认文件 `~/.config/gitea/token`

本机 Token 已存放在 `~/.config/gitea/token`（权限 `600`）。**禁止**把 Token 写入本文件、仓库、命令行历史或聊天记录；自定义 `-token-file` 时应放在仓库外。损坏或迁移时重新写入：

```bash
install -d -m 700 ~/.config/gitea
printf '%s\n' '<your_gitea_token>' > ~/.config/gitea/token
chmod 600 ~/.config/gitea/token
```

脚本检测到 Token 文件权限过宽时会给出警告。

## 3. 核心脚本

位于 [scripts/release.go](./scripts/release.go)，基于 Go 原生标准库，无外部依赖。

```bash
SKILL="$HOME/.agents/skills-pool/gitea-skills"
```

### 3.1 按服务发版（中间位加一）

```bash
# data-hub 后端
go run "$SKILL/scripts/release.go" -dir ~/data/projects/data-hub \
  -bump minor -msg "梳理 tag 字段结构"

# ems 后端
go run "$SKILL/scripts/release.go" -dir ~/data/projects/ems \
  -bump minor -msg "能耗统计修复"

# spc 前端（后端随 EMS 发版）
go run "$SKILL/scripts/release.go" -dir ~/data/projects/spc-ui \
  -bump patch -msg "SPC 界面修复"

# data-hub-ui / ems-ui
go run "$SKILL/scripts/release.go" -dir ~/data/projects/data-hub-ui \
  -bump patch -msg "看板修复"
```

脚本默认从 `-dir` 的 `origin` remote 自动解析 host / owner / repo。若仓库使用其他 remote：

```bash
# 例如 ems-ui 本地 clone 的 remote 可能不是 Gitea 的 origin
go run "$SKILL/scripts/release.go" \
  -dir ~/data/projects/ems-ui \
  -host http://hub.xzdcbj.com.cn -owner facility -repo ems-ui \
  -bump patch -msg "EMS 前端修复"
```

> `ems-ui` 本地 clone 若未配置 Gitea remote，本地 Tag 拉取会失败（脚本会忽略该错误）。可加 `-fetch=false`，或先添加 Gitea remote 并用 `-remote <name>` 指定。

### 3.2 指定固定版本号

```bash
go run "$SKILL/scripts/release.go" \
  -dir ~/data/projects/ems \
  -tag v0.48.1 \
  -title "v0.48.1 发布" \
  -msg "版本更新说明..."
```

### 3.3 干跑验证

```bash
go run "$SKILL/scripts/release.go" \
  -dir ~/data/projects/data-hub \
  -dry-run -tag v0.0.0 -msg "测试发版"
```

> 干跑时显式传 `-tag`，避免脚本查询远端最新 Tag。

## 4. 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `-token` | `$GITEA_TOKEN` | Gitea 个人访问令牌（需 `write:repository`） |
| `-token-file` | `$GITEA_TOKEN_FILE` 或 `~/.config/gitea/token` | Token 文件路径 |
| `-host` | 从 remote 提取 | Gitea 地址，如 `http://hub.xzdcbj.com.cn` |
| `-owner` | 从 remote 提取 | 仓库所有者，如 `facility` |
| `-repo` | 从 remote 提取 | 仓库名，如 `data-hub` |
| `-remote` | `origin` | 自动探测和本地 Tag 拉取使用的 Git remote |
| `-dir` | `.` | 目标 Git 仓库目录 |
| `-bump` | `minor` | 版本递增：`minor` / `patch` / `major` |
| `-tag` | 空 | 显式版本号（如 `v1.3.0`），设置后忽略 `-bump` |
| `-title` | 同 `-msg` | Release 标题 |
| `-msg` | 空 | Release 说明（Body） |
| `-branch` | `master` | 发版目标分支或 Commit SHA |
| `-dry-run` | `false` | 仅预览，不创建 Release |
| `-fetch` | `true` | 发版后从 remote 拉取新 Tag 到本地 |

## 5. 备用方案：原生 cURL

无 Go 环境时可调用 API，Token 从文件读取，避免写入命令历史：

```bash
curl -X POST "http://hub.xzdcbj.com.cn/api/v1/repos/facility/ems/releases" \
  -H "Authorization: token $(cat ~/.config/gitea/token)" \
  -H "Content-Type: application/json" \
  -d '{
    "tag_name": "v0.48.1",
    "target_commitish": "master",
    "name": "v0.48.1 发布",
    "body": "版本更新说明",
    "draft": false,
    "prerelease": false
  }'
```

## 6. 发版后检查

1. 打开 Gitea Actions，确认该 Tag 触发的 `Build & Release` 构建成功。
2. 核对镜像 tag 与 Release 版本完全一致（如 `0.48.1`，不是 `0.48`）。
3. 到 `server.file` 执行 `save.sh`，再按 `4.publish` 中目标环境的部署说明同步与更新。
4. Gitea Actions 由 `push` Tag 触发；若当前 Gitea 版本在 Release API 创建 Tag 后未触发构建，可改用：

```bash
git -C ~/data/projects/ems tag v0.48.1
git -C ~/data/projects/ems push origin v0.48.1
```
