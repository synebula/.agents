#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

bin=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
pool="$root/skills-pool"
vendor="$root/vendor/mattpocock-skills/skills"
mkdir -p "$root/bin" "$pool" "$vendor"
search="$root/bin/skill-search"
cp "$bin/skill-search" "$search"

# 使用临时技能池，从命令行入口验证查找、排序和诊断。
fixture() {
  local dir="$1"
  shift
  mkdir -p "$dir"
  printf '%s\n' "$@" > "$dir/SKILL.md"
}

expect_names() {
  local expected="$1" actual
  shift
  actual=$("$search" "$@" | sed -n 's/^== //p')
  if [[ "$actual" != "$expected" ]]; then
    printf '查询 [%s]\n预期：%s\n实际：%s\n' "$*" "$expected" "$actual" >&2
    exit 1
  fi
}

expect_status() {
  local expected="$1" status=0
  shift
  "$search" "$@" > /dev/null 2>&1 || status=$?
  if [[ "$status" != "$expected" ]]; then
    printf '查询 [%s] 的退出码应为 %s，实际为 %s\n' "$*" "$expected" "$status" >&2
    exit 1
  fi
}

fixture "$pool/pr" --- 'description: Pull requests' ---
fixture "$pool/pr-review" --- 'description: Reviews' ---
fixture "$pool/prototype" --- 'description: Prototype' ---
fixture "$pool/setup-pre-commit" --- 'description: Install hooks' ---
fixture "$pool/apr" --- 'description: Quarterly' ---
fixture "$pool/pr2" --- 'description: Versioned' ---
fixture "$pool/translated" --- 'description: >' '  创建PR描述' '  和变更摘要' 'x2: extra' ---
fixture "$pool/body-match" --- 'description: Notes' --- 'Prototype, PR and anchor'
fixture "$pool/body-noise" --- 'description: Notes' --- 'Prototype and anchor'
fixture "$pool/manual" --- 'description: PR' 'disable-model-invocation: true' ---
fixture "$pool/gitea" --- 'description: Repository tools' ---
fixture "$pool/q-tools" --- 'description: Utilities' ---

expect_names $'pr\npr-review\ntranslated' PR
expect_names $'pr\npr-review\nsetup-pre-commit\ntranslated' pr hook
expect_names 'q-tools' q
expect_names 'gitea' git
expect_names 'translated' 描述
expect_names $'pr\ntranslated\npr-review' pr 描述
expect_names $'pr\npr-review\nbody-match\ntranslated' pr anchor
expect_names 'manual（仅用户点名时使用）' --name manual
expect_status 1 --name absent
expect_status 1 --name $'pr\n'
expect_status 2 --name
expect_status 2 --name ''
expect_status 2 --name pr extra
"$search" --name translated > "$root/detail"
grep -Fx '   描述：创建PR描述 和变更摘要' "$root/detail" > /dev/null

fixture "$pool/unclosed" --- 'description: Broken header'
fixture "$pool/damaged" 'Missing opening delimiter' 'description: Broken header' ---
for dir in "$pool/empty" "$vendor/empty" "$vendor/in-progress/empty"; do
  mkdir -p "$dir"
  touch "$dir/SKILL.md"
done
{
  printf '文件头缺失或未正确闭合：%s/SKILL.md\n' "$pool/unclosed" "$pool/damaged"
  printf '空的 SKILL.md：%s/SKILL.md\n' "$pool/empty" "$vendor/empty"
} | sort > "$root/expected"
"$search" --check | sort > "$root/actual"
diff -u "$root/expected" "$root/actual"
expect_names '' broken

# 输入超过管道缓冲区，检查截取前八项后整条管道仍成功退出。
padding=$(printf '%08192d' 0)
for ((i = 0; i < 256; i++)); do
  fixture "$pool/bulk-$i" --- "description: bulk $padding" ---
done
"$search" bulk > "$root/results"
count=$(grep -c '^== ' "$root/results")
if [[ "$count" != 8 ]]; then
  printf '大量匹配时应展示 8 项，实际为 %s\n' "$count" >&2
  exit 1
fi
echo 'skill-search 回归测试通过'
