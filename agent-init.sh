#!/usr/bin/env bash
# 将 ~/.agents 下的全局提示词和技能分发到各 AI CLI 客户端。
# - 提示词：各客户端的入口统一软链接到本目录的 AGENTS.md。
# - 技能：link＝逐个软链接到 <client>/skills/；native＝客户端原生扫描本仓库 skills/，跳过；
#         none＝不分发，并清理此前由本脚本创建的技能链接。
# - 技能池：skills-pool/ 随仓库分发，客户端通过 bin/skill-search 检索。
# 可重复执行。替换已有文件或链接时先备份为 *.backup.<时间戳>。
set -euo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# 格式："客户端|配置目录|提示词文件名|技能模式"
AGENTS_CONFIG=(
  "codex|$HOME/.codex|AGENTS.md|none"
  "claude|$HOME/.claude|CLAUDE.md|none"
  "gemini|$HOME/.gemini|GEMINI.md|link"
  "antigravity|$HOME/.gemini/config|GEMINI.md|link"
  "qoder|$HOME/.qoder|AGENTS.md|link"
  "pi|$HOME/.pi/agent|AGENTS.md|native"
)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_AGENTS="$SCRIPT_DIR/AGENTS.md"
SOURCE_SKILLS_DIR="$SCRIPT_DIR/skills"
SKILL_SEARCH="$SCRIPT_DIR/bin/skill-search"

info() { echo -e "${GREEN}  ✓ $*${NC}"; }
warn() { echo -e "${YELLOW}  ⚠ $*${NC}"; }

backup_path() {
  local target="$1"
  local backup
  backup="$target.backup.$(date +%Y%m%d_%H%M%S)"
  mv "$target" "$backup"
  warn "已备份 $target -> $backup"
}

# 创建或更新软链接；目标已是正确链接时跳过。
link_path() {
  local source_path="$1" target_path="$2"
  mkdir -p "$(dirname "$target_path")"
  if [ -L "$target_path" ] && [ "$(readlink -f "$target_path")" = "$(readlink -f "$source_path")" ]; then
    return
  fi
  if [ -e "$target_path" ] || [ -L "$target_path" ]; then
    backup_path "$target_path"
  fi
  ln -s "$source_path" "$target_path"
  info "链接 $target_path -> $source_path"
}

# 删除目标目录中指向本仓库技能的软链接；only_dangling=1 时只删失效链接。
prune_skill_links() {
  local target_skills_dir="$1" only_dangling="$2"
  [ -d "$target_skills_dir" ] || return 0
  local item link_target
  for item in "$target_skills_dir"/*; do
    [ -L "$item" ] || continue
    link_target="$(readlink -f "$item" 2>/dev/null || true)"
    [[ "$(readlink "$item")" == "$SOURCE_SKILLS_DIR"/* ]] || continue
    if [ "$only_dangling" = 0 ] || [ ! -e "$link_target" ]; then
      rm -f "$item"
      warn "移除技能链接 $item"
    fi
  done
}

sync_skills() {
  local target_skills_dir="$1"
  local skill_path
  for skill_path in "$SOURCE_SKILLS_DIR"/*; do
    [ -d "$skill_path" ] || continue
    link_path "$skill_path" "$target_skills_dir/$(basename "$skill_path")"
  done
  prune_skill_links "$target_skills_dir" 1
}

# 报告技能池中 skill-search 检索不到的条目。
check_skill_pool() {
  echo "检查技能池..."
  "$SKILL_SEARCH" --check | while IFS= read -r issue; do
    warn "$issue"
  done
  echo
}

init_client() {
  local name="$1" dir="$2" file="$3" skills_mode="$4"
  echo "初始化 $name..."

  link_path "$SOURCE_AGENTS" "$dir/$file"

  case "$skills_mode" in
    link) sync_skills "$dir/skills" ;;
    native) info "$name 原生扫描 $SOURCE_SKILLS_DIR，跳过技能链接" ;;
    none) prune_skill_links "$dir/skills" 0; info "$name 不分发技能" ;;
    *) echo -e "${RED}  未知技能模式: $skills_mode${NC}"; return 1 ;;
  esac
  echo
}

main() {
  if [ ! -f "$SOURCE_AGENTS" ]; then
    echo -e "${RED}错误: $SOURCE_AGENTS 不存在${NC}"
    exit 1
  fi

  check_skill_pool

  local config name dir file skills_mode
  for config in "${AGENTS_CONFIG[@]}"; do
    IFS='|' read -r name dir file skills_mode <<< "$config"
    if [ -d "$dir" ]; then
      init_client "$name" "$dir" "$file" "$skills_mode"
    else
      warn "$name 未安装（无 $dir），跳过"
    fi
  done
  echo -e "${GREEN}完成。${NC}"
}

main "$@"
