#!/usr/bin/env python3
"""列出或删除 dist/assets 里已经没有页面引用的旧打包文件。

页面脚本和样式的文件名带哈希（page.<语言>.<页面>.<哈希>.js、site.<哈希>.js / .css）。
site_build.py 每次整体替换 dist，正常构建不会留下旧文件；只有把新文件直接拷到旧目录上
（比如手动同步）时才会留下没人引用的旧文件，这时用本脚本清理，或者重新构建一次。
本脚本只处理这类带哈希的文件，其余文件一律不动。

用法：
    python tools/prune_assets.py            # 只列出，不删除
    python tools/prune_assets.py --apply    # 删除列出的文件
    python tools/prune_assets.py --output releases/<id>/static --apply
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HASHED = re.compile(r'^(?:page\.[a-z-]+\.[a-z]+|site)\.[0-9a-f]{10}\.(?:js|css)$')
TEXT = ('.html', '.js', '.css', '.json', '.xml', '.txt')


def main():
    ap = argparse.ArgumentParser(description='清理不再被引用的旧打包文件')
    ap.add_argument('--output', default=os.path.join(ROOT, 'dist'), help='站点目录，默认 dist')
    ap.add_argument('--apply', action='store_true', help='真正删除；不加只列出')
    a = ap.parse_args()
    out = os.path.abspath(a.output)
    assets = os.path.join(out, 'assets')
    if not os.path.isdir(assets):
        sys.exit('找不到 %s' % assets)
    hashed = sorted(n for n in os.listdir(assets) if HASHED.match(n))
    def refs(path):
        with open(path, encoding='utf-8', errors='ignore') as fh:
            text = fh.read()
        return {n for n in hashed if n in text}

    # 先看普通文件（页面、shop.json 等）引用了哪些，再顺着被引用的打包文件往下找；
    # 没人引用的旧文件之间互相引用不算数。
    used = set()
    for base, _, files in os.walk(out):
        for f in files:
            if f.endswith(TEXT) and not (base == assets and f in hashed):
                used |= refs(os.path.join(base, f))
    todo = list(used)
    while todo:
        for n in refs(os.path.join(assets, todo.pop())) - used:
            used.add(n)
            todo.append(n)
    stale = [n for n in hashed if n not in used]
    for n in stale:
        print(('删除 ' if a.apply else '可删除 ') + 'assets/' + n)
        if a.apply:
            os.remove(os.path.join(assets, n))
    print('共 %d 个旧文件%s。' % (len(stale), '已删除' if a.apply else '，加 --apply 删除' if stale else ''))


if __name__ == '__main__':
    main()
