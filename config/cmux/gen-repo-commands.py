#!/usr/bin/env python3
"""~/github/<owner>/<repo> と ~/agents/<name> ごとに cmux のワークスペースコマンドを生成する。

コマンドパレット (cmd+shift+p) で "repo: <名前>" を選ぶと、そのリポジトリを cwd にした
ワークスペースが開く（~/agents の下は "agent: <名前>"）。git worktree は載せない。
リポジトリの構成はマシンごとに違うため、git 管理外の ~/.config/cmux/repo-commands.local.json に書き、
cmux.json の packs から読み込む。リポジトリを増減したら実行し直す。

使い方: gen-repo-commands.py [--no-reload]
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "github"
AGENTS = Path.home() / "agents"
OUTPUT = Path.home() / ".config/cmux/repo-commands.local.json"


def find_dirs(root: Path, pattern: str):
    return sorted(
        (
            p
            for p in root.glob(pattern)
            # worktree は .git がディレクトリではなくファイルになる
            if p.is_dir() and not p.name.startswith(".") and not (p / ".git").is_file()
        ),
        key=lambda p: p.name.lower(),
    )


def build_entry(path: Path, kind: str) -> dict:
    owner, name = path.parent.name, path.name
    cwd = f"~/{path.relative_to(Path.home())}"
    return {
        "name": f"{kind}: {name} ({owner})" if kind == "repo" else f"{kind}: {name}",
        "description": f"{cwd} をホームにして新しいワークスペースを開く",
        "keywords": [kind, owner, name],
        "workspace": {"name": name, "cwd": cwd},
    }


def main():
    entries = [build_entry(p, "agent") for p in find_dirs(AGENTS, "*")]
    entries += [build_entry(p, "repo") for p in find_dirs(ROOT, "*/*")]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # cmux がファイルを監視しているので、書きかけを読まれないよう置き換えで更新する
    tmp = OUTPUT.with_name(f"{OUTPUT.name}.tmp")
    tmp.write_text(json.dumps({"commands": entries}, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(OUTPUT)
    print(f"  generated: ~/{OUTPUT.relative_to(Path.home())} ({len(entries)} 件)")

    if "--no-reload" in sys.argv:
        return
    if shutil.which("cmux"):
        subprocess.run(["cmux", "reload-config"], check=False)
    else:
        print("  skip: cmux reload-config (cmux が見つかりません)")


if __name__ == "__main__":
    main()
