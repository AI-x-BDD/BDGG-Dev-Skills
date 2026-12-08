#!/bin/sh
# 逐支檢查 .agents/skills 與 .claude/skills 底下的 skill:SOP、Rule File、樣板與腳本照 skill-form 系列的檢查器,
# 兩份同名 skill 的內容要完全相同。任何一項不過就 exit 1,合併機器人看到 pipeline 失敗就不合。
set -u
forms=.agents/skills
fail=0

check() {
    label=$1
    shift
    if ! out=$("$@" 2>&1); then
        echo "不過 $label"
        echo "$out" | head -40
        fail=1
    fi
}

for dir in .agents/skills/*/ .claude/skills/*/; do
    dir=${dir%/}
    [ -f "$dir/SKILL.md" ] || continue
    check "$dir SOP" python3 "$forms/skill-form-sop/scripts/render_sop_diagram.py" --file "$dir/SKILL.md" --check
    [ -d "$dir/templates" ] && check "$dir 樣板" python3 "$forms/skill-form-template/scripts/check_templates.py" --skill "$dir"
    [ -d "$dir/scripts" ] && check "$dir 腳本" python3 "$forms/skill-form-script/scripts/check_scripts.py" --skill "$dir"
    for rule in "$dir"/rules/*.md; do
        [ -f "$rule" ] && check "$rule" python3 "$forms/skill-form-rule/scripts/check_rule_file.py" --file "$rule"
    done
done

for dir in .agents/skills/*/; do
    name=$(basename "$dir")
    if [ ! -d ".claude/skills/$name" ]; then
        echo "不過 .claude/skills/$name 不存在(兩份要同步)"
        fail=1
    elif ! diff -r ".agents/skills/$name" ".claude/skills/$name" >/dev/null; then
        echo "不過 .agents/skills/$name 與 .claude/skills/$name 內容不同(兩份要同步)"
        diff -rq ".agents/skills/$name" ".claude/skills/$name" | head -20
        fail=1
    fi
done
for dir in .claude/skills/*/; do
    name=$(basename "$dir")
    [ -d ".agents/skills/$name" ] || { echo "不過 .agents/skills/$name 不存在(兩份要同步)"; fail=1; }
done

# 共用檔:shared/ 的正本與各支 Skill 裡的複本要逐位元相同(對照表在 shared/manifest.json)
if ! out=$(python3 ci/sync_shared.py 2>&1); then
    echo "不過 共用檔同步(改正本後跑 python3 ci/sync_shared.py --write)"
    echo "$out" | grep '^不過' | head -40
    fail=1
fi

# 本機私人值:範例常從實跑貼進來,真實家目錄、session 暫存區、家裡區網位址與內網網域不能進 skills(issue #19)
if ! out=$(python3 ci/check_private_values.py 2>&1); then
    echo "不過 skills 裡有本機私人值"
    echo "$out" | head -40
    fail=1
fi

# ci 測試:ci/test_*.py 每一支都要登記在 .gitlab-ci.yml(寫成 `ci/test_x.py` 或 `ci.test_x`);
# CI 只跑登記的模組,本機 discover 跑得到、CI 沒登記的測試等於沒有在守門
for test in ci/test_*.py; do
    [ -f "$test" ] || continue
    module=$(basename "$test" .py)
    if ! grep -Eq "(ci/$module\.py|ci\.$module)([^A-Za-z0-9_]|\$)" .gitlab-ci.yml; then
        echo "不過 $test 沒有登記在 .gitlab-ci.yml(在 task-id-test 的 script 加一行 python3 -m unittest ci.$module)"
        fail=1
    fi
done

[ "$fail" -eq 0 ] && echo "全部通過"
exit "$fail"
