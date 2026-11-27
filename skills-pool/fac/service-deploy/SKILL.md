---
name: service-deploy
description: "Full release chain for data-hub / ems / spc: push code and tag to Gitea, wait for CI image build, pull + save image zips on server.file, update the server.file demo, sync to a target host, then update containers and verify. Use when asked to: 发版, 部署, 更新服务, 保存镜像包, save.sh, sync 到 ems.<name>, 同步镜像到现场. Do NOT use for OPC/EMS tag imports."
---

# 服务发版与部署 (service-deploy)

覆盖「改代码 → push Git → 打 tag 触发 CI 构建 → server.file 拉取并保存镜像包 → server.file Demo 部署 → 现场同步与更新验证」的完整链路。
适用于 `data-hub` / `ems` / `spc` 三个服务，服务专属配置以各目录 `DEPLOY.md` 为准，共性约定见仓库根 `DEPLOY-COMMON.md`。

> [!IMPORTANT]
> 本技能只负责**发布部署**。点位/标签导入请使用 `opc-tag-import` 或 `ems-tag-import`，严禁在点位导入后随意重启 `data-hub.app`。

---

## 0. 不可违背的规则

1. **先定发布基线**：`server.file` 上的镜像包和 Demo 只应来自明确的发布基线（通常是 `origin/master`，或用户指定的分支）。打 tag 前必须确认 HEAD 与基线的关系，不得把带着大量未评审提交的工作分支直接发版。
2. **镜像版本必须精确匹配**：`save.sh app 1.7` 不会匹配 `1.7.0`。先 `docker images` / `docker pull` 确认 tag 存在，再使用实际存在的 tag。
3. **save 前必须先在 server.file 拉到镜像**：`save.sh` 只导出本地已有镜像，不会自动 `docker pull`；CI 未产出镜像时表现为 `manifest unknown` 或“本地未找到镜像”。
4. **sync 不要显式传远端目录**：使用 `./pkg/sync.sh push ems.<name>`。脚本默认 `~/app/<svc>`，由**目标机**展开；显式传 `~/app/<svc>` 会在 `server.file` 上先展开，用户名不同时变成 `/home/file/...` 而失败。
5. **配置源在 server.file**：sync 会覆盖目标机文件。`server.file` 上的 compose 是源文件。
6. **旧版 Compose 兼容性只改目标机**：目标机为 Compose 1.x 时，compose 文件必须有 `version:` 字段；**只修改目标机 compose，禁止修改 server.file 上的 compose**。
7. **“docker load 成功”不等于部署成功**：必须核对运行容器的镜像 ID，并验证 HTTP/日志。
8. **不要擅自加 `-d`**：`sync.sh -d` 会删除目标端多余文件，非明确要求不得使用。
9. **Git 写操作需授权**：commit / push / tag 属于写操作，未获本次明确授权时只做只读查询；force push、改写已发布 tag、删除远程分支须逐项确认。

---

## 1. 发版全链路总览

| 阶段 | 执行位置 | 核心操作 | 完成标准 |
|------|----------|----------|----------|
| **1. 代码修复** | 本地源码仓库（如 `ems-ui`） | 修改 + 本地验证（测试/构建） | 验证通过，改动范围仅限本次需求 |
| **2. 提交推送** | 本地源码仓库 | `git add` / `commit` / `push` | 远端分支可查到提交 |
| **3. 打 tag 发布** | 本地源码仓库 | `git tag vX.Y.Z && git push origin vX.Y.Z` | Gitea Actions 被触发 |
| **4. CI 构建** | Gitea Actions | 构建并推送 `<registry>/<image>:<version>` + `:latest` | Actions 任务 success，镜像可 `docker pull` |
| **5. 中枢拉取** | `server.file` | `docker pull <registry>/<image>:<version>` | 本地出现该 tag 及预期镜像 ID |
| **6. 保存镜像包** | `server.file` | `./pkg/save.sh <target> <version>` | `pkg/<svc>.<target>.zip` 更新，记录大小与 SHA256 |
| **7. Demo 部署**（可选） | `server.file` | `./pkg/update.sh <target>` | Demo 容器镜像 ID 等于新版本，UI 端口返回 200 |
| **8. 现场同步**（可选） | `server.file` | `./pkg/sync.sh push <target>` | 目标机 zip 的 SHA256 与源端一致 |
| **9. 现场更新** | 目标机 | `./pkg/update.sh <target>` | 容器 `Up`，运行镜像 ID 正确，HTTP 正常 |

阶段 5–7 是「保存到 server.file 并作为 Demo 运行」的最小闭环；8–9 只在用户明确要求同步到现场时执行。

---

## 2. 开工前确认

缺少以下信息且无法从 `.ssh/config` / 现场文档推断时，先询问用户：

- 服务与组件：`data-hub` / `ems` / `spc`，以及要发的是 `app`（后端）还是 `ui`（前端）
- 发布基线：通常是 `origin/master`；若源码改动在其他分支（如 `v2`），需明确「只发本次补丁」还是「整分支发版」
- 版本 tag：如 `v1.0.9` → 镜像 tag 为 `1.0.9`（去 `v` 前缀）
- 操作范围：仅 commit/push、仅 tag/CI、仅保存到 server.file、**同时更新 server.file Demo**、还是继续同步到现场并 update
- 同步范围：完整同步，还是仅配置/SQL（`-z`）

操作范围决定验收口径，动手前用一句话复述给用户确认。

---

## 3. 前置检查（只读）

### 3.1 Git 基线确认（本地源码仓库）

```bash
git branch --show-current
git log --oneline -5
git fetch origin --tags
# 当前分支相对远端基线的差异（差异过大说明带着大量未发布提交）
git diff --stat origin/master...HEAD | tail -n3
git log --oneline origin/master..HEAD
# 目标提交是否已有 tag、是否已进入基线
git tag --points-at <commit>
git branch -r --contains <commit>
```

判断要点：
- 若发布的是「个别修复」，从基线切出补丁提交后再打 tag，不要给差异巨大的工作分支打 tag。
- 若本地基线分支领先 `origin` 若干提交，先确认这些提交是否随本次发版一起发布。

### 3.2 CI / 镜像可用性

```bash
# 触发后确认 Actions 状态（私有仓库需 token，token 只从环境变量读取，不入库）
curl -s -H "Authorization: token $GITEA_TOKEN" \
  "https://hub.xzdcbj.com.cn/api/v1/repos/facility/<repo>/actions/tasks?limit=3"

# 最直接的判据：镜像能否拉取
docker pull <registry>/<image>:<version>
```

- `manifest unknown` → CI 尚未产出，或版本号写错（`1.0` vs `1.0.9`）。
- CI 通常需要数十秒到数分钟；可间隔 30s 重试 `docker pull`，连续失败再查 Actions 日志，不要直接跳到 save。

### 3.3 server.file 与目标机状态

```bash
# 1) 确认镜像 tag 存在（server.file）
ssh server.file 'docker images <registry>/<image> --format "{{.Repository}}:{{.Tag}} {{.ID}} {{.CreatedSince}}"'

# 2) 确认源端与目标端磁盘空间
ssh server.file 'df -h ~/app/<svc> | tail -n1'
ssh <target> 'df -h ~/app | tail -n1'

# 3) 确认目标可达、目录存在、当前容器与 compose 状态
ssh <target> 'docker ps -a --filter name=<svc> --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"; \
  ls -ld ~/app/<svc>; head -n1 ~/app/<svc>/docker-compose.yml; \
  docker compose version 2>/dev/null | head -n1'

# 4) 记录当前镜像 ID，便于失败时判断是否已切换
ssh <target> 'docker inspect <app_container> --format "{{.Config.Image}} {{.Image}} {{.State.Status}}"'
```

Compose 版本判断：
- 输出形如 `docker-compose version 1.21.0` / Python 版本信息 → **旧版 1.x**，需要 `version` 字段。
- 输出形如 `Docker Compose version v2.x` → v2，无需 `version` 字段（有也只会告警）。

---

## 4. 前端 ui 独立发版（Gitea CI）

前端仓库独立于后端，镜像由 CI 构建，本地不执行 Docker 打包。

| 源码仓库 | 组件 | 镜像 |
|----------|------|------|
| `data-hub` | app | `<registry>/data-hub` |
| `data-hub-ui` | ui | `<registry>/data-hub-ui` |
| `ems` | app | `<registry>/ems` |
| `ems-ui` | ui | `<registry>/ems-ui` |
| `spc-ui` | ui | `<registry>/spc-ui` |
| SPC 后端 | app | 复用 `<registry>/ems`（不单独发布） |

CI 约定（以 `ems-ui/.gitea/workflows/release.yml` 为模板）：
- 触发条件：push tag `v*`。
- 镜像 tag 取 tag 去掉 `v` 前缀（`v1.0.9` → `1.0.9`），同时推送 `:latest`。
- 构建成功后进入 §3.2 的拉取检查。

打 tag 前的本地验证：
- 单元测试通过、`vite build` 成功；
- 若本次修的是渲染/交互问题，用最小复现（组件挂载测试或本地页面）确认修复生效，不要只依赖类型检查。

---

## 5. 保存镜像包（server.file）

先拉镜像，再导出：

```bash
# 1) 确保镜像已在 server.file 本地（save.sh 不会自动拉取）
ssh server.file 'docker pull <registry>/<image>:<version>'

# 2) 备份旧包（同名 zip 会被覆盖；用 cp 保证 save 失败时旧包仍在）
ssh server.file 'cd ~/app/<svc>/pkg && \
  if [ -f <svc>.<target>.zip ]; then cp -a <svc>.<target>.zip <svc>.<target>.zip.bak.$(date +%Y%m%d%H%M); fi'

# 3) 导出
ssh server.file 'cd ~/app/<svc> && ./pkg/save.sh <target> <exact-version>'
# 示例：./pkg/save.sh app 1.7.0
#       ./pkg/save.sh ui 1.7.0
#       ./pkg/save.sh all          # 自动探测各服务最新非 latest tag
```

- 产物：`pkg/<svc>.<target>.zip`（如 `ems.ui.zip`），同服务同名包会覆盖。
- `all` 的自动探测不保证选出期望版本；生产发版建议显式指定版本。
- save 后立即记录产物清单：

```bash
ssh server.file 'ls -lh ~/app/<svc>/pkg/<svc>.<target>.zip; \
  sha256sum ~/app/<svc>/pkg/<svc>.<target>.zip; \
  docker images <registry>/<image> --format "{{.Repository}}:{{.Tag}} {{.ID}} {{.CreatedAt}}" | head -n3'
```

记录项：版本 tag、镜像 ID、包大小、SHA256、CI run 编号（或 Actions 任务链接）。

---

## 6. server.file Demo 更新

`server.file` 自身也运行一套 Demo 环境（如 `~/app/ems` 下的 `ems.app` / `ems.db` / `ems.ui`，UI 端口由 `.env` 的 `UI_PORT` 决定，EMS 模板为 `22271`）。「部署到 server.file 作为 Demo」即在该目录执行 `update.sh`，让 Demo 容器指向新版本。

```bash
# 1) 确认 Demo 现状与 .env 配置
ssh server.file 'cd ~/app/<svc> && docker compose ps; \
  grep -E "^(IMAGE_TAG|UI_PORT|APP_PORT|APP_BIND_IP|DB_PORT)=" .env'

# 2) 用刚保存的 zip 更新（docker load + 打 tag/latest + compose up）
ssh server.file 'cd ~/app/<svc> && ./pkg/update.sh <target>'
# 例：./pkg/update.sh ui    # 前端 Demo
#     ./pkg/update.sh app   # 后端 Demo

# 3) 只加载/打 tag、不重启
ssh server.file 'cd ~/app/<svc> && ./pkg/update.sh --no-up <target>'
```

注意：
- `update.sh` 会把版本镜像同时打上稳定 tag 与 `latest`；`.env` 中 `IMAGE_TAG=latest` 的 Demo 依赖这一步才会切换。
- 若 `.env` 固定了版本号（如 `IMAGE_TAG=1.0.8`），仅 `update.sh` 不会切换，需要同步修改 `.env`（先备份）。
- Demo 容器若由旧版 Compose 管理，先按 §8 检查 `version:` 字段。
- 更新后必须按 §10 验证；每次完整 `sync` 覆盖 compose 后也要复查 Demo 容器状态。

---

## 7. 同步到目标机（server.file）

```bash
ssh server.file 'cd ~/app/<svc> && ./pkg/sync.sh push <target>'

# 仅同步配置/SQL，排除镜像包（加速）
ssh server.file 'cd ~/app/<svc> && ./pkg/sync.sh push -z <target>'

# 需要保留目标机已有的 compose 兼容性修改时
ssh server.file 'cd ~/app/<svc> && ./pkg/sync.sh push -e docker-compose.yml <target>'
```

行为说明：
- 默认远端目录为 `~/app/<svc>`，由目标机展开；**不要追加远端路径**。
- 如必须显式指定，使用目标机绝对路径（如 `/home/debian/app/data-hub`），不要传 `~/...`。
- 默认排除 `.env`、`data/db/`、`logs/`，目标机 `.env` 不会被覆盖。
- 非交互执行时默认携带 `pkg/*.sh` 脚本。
- 默认不删除目标端多余文件。
- **完整同步会覆盖目标机 `docker-compose.yml`**。若目标机有旧版 Compose 兼容性补丁，同步后必须复查并补回，或本次使用 `-e docker-compose.yml` 排除 compose。
- `sql` 模式例外：脚本内部用 `ssh mkdir -p '~/app/...'`，单引号会阻止远端展开，必须显式传目标机绝对路径（如 `/home/debian/app/<svc>`）。

同步后校验：

```bash
ssh <target> 'ls -lh ~/app/<svc>/pkg/<svc>.<target>.zip; sha256sum ~/app/<svc>/pkg/<svc>.<target>.zip'
# 与源端 SHA256 对比，一致后再继续
```

---

## 8. 目标机 Compose 兼容性处理（仅旧版 Compose）

仅在目标机为 Compose 1.x 且 compose 缺少 `version:` 时执行。**只在目标机修改，绝不改 server.file。**

```bash
ssh <target> 'cd ~/app/<svc> && \
  cp -a docker-compose.yml docker-compose.yml.bak.$(date +%Y%m%d) && \
  sed -i "1i version: '\''3.3'\''" docker-compose.yml && \
  head -n 3 docker-compose.yml'
```

- 本项目已在 Compose 1.21.0 上验证 `version: '3.3'` 可用。
- 每次完整 sync 覆盖 compose 后都要重新检查（或同步时加 `-e docker-compose.yml`）。
- 不要把该修改反向同步回 `server.file`。

---

## 9. 目标机更新

```bash
ssh <target> 'cd ~/app/<svc> && ./pkg/update.sh <target>'
# 示例：./pkg/update.sh app
# 只加载/打 tag，不重启：./pkg/update.sh --no-up <target>
```

`update.sh` 会：
1. `docker load` 对应 zip；
2. 给镜像打稳定 tag（仓库名）及 `latest`；
3. 在 compose 目录执行 `docker compose up -d`（失败会回退 `docker-compose up -d`）。

**失败后的状态**：镜像可能已加载、`latest` 已指向新版本，但容器仍运行旧镜像。修复 compose 或环境问题后重新执行 `update.sh`，不要误以为已经部署完成。

---

## 10. 验证（必须执行）

```bash
# 容器状态
ssh <target> 'cd ~/app/<svc> && docker compose ps'

# 运行镜像 ID 必须与目标版本一致
ssh <target> 'docker inspect <app_container> --format "{{.Config.Image}} {{.Image}} {{.State.Status}}"'
ssh <target> 'docker images <registry>/<image> --format "{{.Repository}}:{{.Tag}} {{.ID}}" | head'

# 启动日志
ssh <target> 'docker logs --tail 60 <app_container> 2>&1'
```

HTTP 检查：
```bash
# 后端：app 端口默认映射到宿主机 127.0.0.1:${APP_PORT}
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:<app_host_port>/monitor/metrics

# 后端：无法通过宿主机访问时，使用容器 IP + 容器内部端口
ssh <target> 'ip=$(docker inspect -f "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}" <app_container>); \
  curl -s -o /dev/null -w "%{http_code}\n" "http://$ip:<app_internal_port>/monitor/metrics"'

# 前端 ui：宿主机映射端口应返回 200
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:<UI_PORT>/
```

> 容器内部端口：`data-hub.app` = 80，`ems.app` = 80，`spc.app` = 80（复用 EMS 镜像）。app 默认绑定 `APP_BIND_IP:APP_PORT`，即 `127.0.0.1:${APP_PORT}`；与 EMS 同机的 SPC 使用 `19091`。
> 前端验证使用 `.env` 中实际映射的 `UI_PORT`（server.file Demo 上 EMS 为 `22271`）。

按操作范围确定验收口径：

| 范围 | 必须满足 |
|------|----------|
| 仅保存到 server.file | 镜像 tag/ID 存在；zip 已更新；记录包大小与 SHA256 |
| 同时更新 server.file Demo | 上述 + `docker compose ps` 正常 + Demo 容器镜像 ID = 新版本 + `UI_PORT`/app 端口返回 200 |
| 同步到现场 | 上述 + 目标机 zip SHA256 与源端一致 + `update.sh` 成功 + 目标机镜像 ID 与 HTTP 验证通过 |

---

## 11. 常见故障

| 现象 | 原因 | 处理 |
|------|------|------|
| `docker pull` 报 `manifest unknown` | CI 未完成、tag 写错、registry 未登录 | 核对 tag 与 Actions 状态；`docker login <registry>` 后重试 |
| `save.sh` 报“本地未找到镜像” | save 不自动拉镜像 | 先在 server.file `docker pull <registry>/<image>:<version>` |
| `rsync: mkdir "/home/file/app/<svc>" failed: No such file or directory` | 显式传入 `~/app/<svc>`，在 server.file 被本地 shell 展开 | 省略远端目录重跑；或传目标机绝对路径 |
| `Invalid interpolation format ... in service "services"` | 目标机 Compose 1.x，compose 缺 `version:`，被按 v1 解析 | 仅在目标机加 `version: '3.3'`，再重跑 update |
| `本地未找到镜像: ...:1.7` | tag 不精确 | `docker images` 查到实际 tag（如 `1.7.0`）后重跑 save |
| update 显示加载成功，但容器镜像未变 | `compose up` 失败；或 `.env` 的 `IMAGE_TAG` 未指向新版本 | 查 compose 解析/日志；核对 `.env` 后重跑 |
| 完整 sync 后目标 compose 的 `version` 又丢失 | sync 用源文件覆盖了目标机 | 重新补 `version`；后续同步加 `-e docker-compose.yml` |
| server.file Demo 更新后仍是旧页面 | `.env` 固定了旧版本 tag，或浏览器缓存 | 改 `IMAGE_TAG=latest`/新版本后 `up -d`；强刷页面 |
| `curl localhost:<port>` 不通 | compose 未发布 app 端口 | 用容器 IP + 内部端口验证 |
| 无法给工作分支打 tag | 分支包含大量未发布提交，基线不清 | 从发布基线切出补丁提交后再打 tag |

---

## 12. 回滚

旧版本镜像 tag 仍保留（如 `1.5.0`），可回滚：

```bash
# 方式一：目标机 .env 固定版本（仅目标机，不同步）
# IMAGE_TAG=1.5.0
ssh <target> 'cd ~/app/<svc> && docker compose up -d'

# 方式二：把旧版本重新打为 latest 后再 up
ssh <target> 'docker tag <registry>/<image>:1.5.0 <registry>/<image>:latest && \
  cd ~/app/<svc> && docker compose up -d'
```

回滚前确认旧镜像仍在本机（`docker images`）。不要删除旧版本镜像 tag。
