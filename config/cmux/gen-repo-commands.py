#!/usr/bin/env python3
"""~/github/<owner>/<repo> ごとに cmux のワークスペースコマンドを生成し、cmux.json に書き込む。

コマンドパレット (cmd+shift+p) で "repo: <名前>" を選ぶと、そのリポジトリを cwd にした
ワークスペースが開く。cmux.json の BEGIN/END マーカーの間だけを書き換える。

使い方: gen-repo-commands.py [--no-reload]
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "github"
CONFIG = Path(os.path.realpath(Path.home() / ".config/cmux/cmux.json"))
BEGIN = "// ---- BEGIN repo-commands"
END = "// ---- END repo-commands"
INDENT = "    "


def find_repos():
    return sorted(
        (p for p in ROOT.glob("*/*") if p.is_dir() and not p.name.startswith(".")),
        key=lambda p: p.name.lower(),
    )


def build_entry(repo: Path) -> dict:
    owner, name = repo.parent.name, repo.name
    return {
        "name": f"repo: {name} ({owner})",
        "description": f"~/github/{owner}/{name} をホームにして新しいワークスペースを開く",
        "keywords": ["repo", owner, name],
        "workspace": {"name": name, "cwd": f"~/github/{owner}/{name}"},
    }


def main():
    text = CONFIG.read_text()
    lines = text.splitlines(keepends=True)
    try:
        b = next(i for i, l in enumerate(lines) if l.strip().startswith(BEGIN))
        e = next(i for i, l in enumerate(lines) if l.strip().startswith(END))
    except StopIteration:
        sys.exit(f"マーカーが {CONFIG} に見つかりません")

    repos = find_repos()
    body = []
    for repo in repos:
        dumped = json.dumps(build_entry(repo), ensure_ascii=False)
        body.append(f"{INDENT}{dumped},\n")

    new_text = "".join(lines[: b + 1] + body + lines[e:])
    if new_text != text:
        CONFIG.write_text(new_text)
    print(f"{len(repos)} 件のリポジトリコマンドを書き込みました: {CONFIG}")

    if "--no-reload" not in sys.argv:
        subprocess.run(["cmux", "reload-config"], check=False)


if __name__ == "__main__":
    main()
