#!/usr/bin/env python3
"""~/github/<owner>/<repo> と ~/agents/<name> ごとに cmux のワークスペースコマンドを生成し、cmux.json に書き込む。

コマンドパレット (cmd+shift+p) で "repo: <名前>" を選ぶと、そのリポジトリを cwd にした
ワークスペースが開く（~/agents の下は "agent: <名前>"）。git worktree は載せない。
cmux.json の BEGIN/END マーカーの間だけを書き換える。

使い方: gen-repo-commands.py [--no-reload]
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "github"
AGENTS = Path.home() / "agents"
CONFIG = Path(os.path.realpath(Path.home() / ".config/cmux/cmux.json"))
BEGIN = "// ---- BEGIN repo-commands"
END = "// ---- END repo-commands"
INDENT = "    "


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
    text = CONFIG.read_text()
    lines = text.splitlines(keepends=True)
    try:
        b = next(i for i, l in enumerate(lines) if l.strip().startswith(BEGIN))
        e = next(i for i, l in enumerate(lines) if l.strip().startswith(END))
    except StopIteration:
        sys.exit(f"マーカーが {CONFIG} に見つかりません")

    entries = [build_entry(p, "agent") for p in find_dirs(AGENTS, "*")]
    entries += [build_entry(p, "repo") for p in find_dirs(ROOT, "*/*")]
    body = [f"{INDENT}{json.dumps(e, ensure_ascii=False)},\n" for e in entries]

    new_text = "".join(lines[: b + 1] + body + lines[e:])
    if new_text != text:
        CONFIG.write_text(new_text)
    print(f"{len(entries)} 件のコマンドを書き込みました: {CONFIG}")

    if "--no-reload" not in sys.argv:
        subprocess.run(["cmux", "reload-config"], check=False)


if __name__ == "__main__":
    main()
