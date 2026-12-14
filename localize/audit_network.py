#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sd-webui-lobe-theme 外联审计（只读，绝不修改文件）

用途
    插件更新后先跑这个，看清新版还有哪些外部请求、哪些在启动路径上，
    再决定要不要打补丁、打哪些补丁。
    它不依赖固定代码结构，只扫描「会产生网络请求的语法形态」，
    所以即使上游把逻辑重写了，这个审计仍然有效。

用法
    python audit_network.py
    python audit_network.py "D:\\sd-webui-forge-neo\\extensions\\sd-webui-lobe-theme"
"""

import json
import os
import re
import sys
from collections import Counter

DEFAULT_EXT_DIR = ""   # 留空则必须用命令行参数传入扩展目录

# 已知域名 + 说明（「启动时」= 打开页面就会发生）
KNOWN_HOSTS = {
    "api.github.com": "启动时检查最新版本，无超时 -> 卡加载画面的元凶",
    "status.lobehub.com": "页脚状态徽章 iframe（启动时，页脚可见才加载）",
    "hub-apac-1.lobeobjects.space": "Logo 图片图床（启动时）",
    "registry.npmmirror.com": "webfont CSS / favicon CDN（启动时）",
    "civitai.red": "Civitai 镜像站，按钮链接，不发请求",
    "gw.alipayobjects.com": "kitchen 主题 logo、截图背景（按需）",
    "raw.githubusercontent.com": "语法高亮 grammar（懒加载，自带超时）",
    "giscus.app": "评论组件（打开分享面板时）",
    "avatars.githubusercontent.com": "JSON-LD 字符串，不发请求",
    "repository-images.githubusercontent.com": "og:image meta，不发请求",
    "github.githubassets.com": "giscus 的 CSS 选择器，无元素匹配则不发请求",
    "www.w3.org": "SVG/XML 命名空间，不发请求",
    "unpkg.com": "CDN 备选方案，未启用时不发请求",
    "registry.npmjs.org": "构建期环境变量字符串，不发请求",
}

PATCH_MARKS = [
    ("去掉 GitHub 版本检查", lambda s: "onLoadLatestVersion:async()=>{}" in s),
    ("去掉品牌加载画面", lambda s: re.search(r"children:!1===\w+&&!1===\w+\?\w+:null\}", s) is not None),
    ("去掉状态徽章 iframe", lambda s: "status.lobehub.com" not in s),
    ("关闭远程 webfont", lambda s: "enableWebfonts:!1" in s),
    ("favicon 内联", lambda s: "@lobehub/assets-favicons" not in s),
    ("Logo 内联", lambda s: "lobeobjects.space" not in s),
]


def host_of(url):
    m = re.match(r"https?://([A-Za-z0-9._-]+)", url)
    return m.group(1) if m else url


def short(text, limit=90):
    text = text.replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "…"


def read_version(ext):
    try:
        with open(os.path.join(ext, "package.json"), encoding="utf-8") as f:
            return json.load(f).get("version", "?")
    except Exception:
        return "?"


def main():
    ext = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EXT_DIR
    if not ext:
        print('用法: python audit_network.py "<扩展目录>"')
        print('示例: python audit_network.py "D:/tools/sd-webui/extensions/sd-webui-lobe-theme"')
        return 1
    js_path = os.path.join(ext, "javascript", "main.js")
    if not os.path.isfile(js_path):
        print("[错误] 找不到 %s" % js_path)
        return 1

    with open(js_path, encoding="utf-8") as f:
        s = f.read()

    print("=" * 68)
    print("sd-webui-lobe-theme 外联审计")
    print("路径: %s" % js_path)
    print("版本: %s    大小: %.2f MB" % (read_version(ext), os.path.getsize(js_path) / 1048576))
    print("=" * 68)

    print("\n[1] 补丁状态")
    for name, check in PATCH_MARKS:
        print("    %s  %s" % ("已应用" if check(s) else "未应用", name))

    # ---------- 收集「真实会产生请求」的位置 ----------
    active = []  # (类型, url)

    for m in re.finditer(r'fetch\(\s*[`"\'](https?://[^`"\']+)', s):
        active.append(("fetch", m.group(1)))

    for m in re.finditer(r'src:"(https?://[^"]+)"', s):
        active.append(("img src", m.group(1)))

    for m in re.finditer(r'jsx\("iframe",\{[^{}]*?src:("https?://[^"]+"|\w+\([^)]*\))', s):
        raw = m.group(1)
        active.append(("iframe", raw.strip('"') if raw.startswith('"') else raw))

    for m in re.finditer(r"url\(['\"]?(https?://[^)'\"]+)", s):
        active.append(("CSS url()", m.group(1)))

    active_hosts = Counter(host_of(u) for _, u in active if u.startswith("http"))

    print("\n[2] 真实会产生请求的位置")
    if active:
        for kind, url in active:
            print("    %-11s %s" % (kind, short(url, 76)))
    else:
        print("    无（启动阶段不会发出任何外部请求）")

    print("\n[3] fetch 调用")
    local, dyn = [], 0
    for m in re.finditer(r"fetch\(", s):
        seg = s[m.start() : m.start() + 140]
        lit = re.match(r'fetch\(\s*[`"\']([^`"\']+)', seg)
        if lit:
            t = lit.group(1)
            if t.startswith("http"):
                continue  # 已在 [2] 列出
            local.append(t)
        else:
            dyn += 1
    print("    本地接口: %s" % (", ".join(sorted(set(local))) or "无"))
    print("    动态目标: %d 处（多为库内部 polyfill / 懒加载，需看上下文）" % dyn)

    webfont_off = "enableWebfonts:!1" in s
    favicon_inline = "@lobehub/assets-favicons" not in s

    print("\n[4] 域名统计")
    hosts = Counter(m.group(1) for m in re.finditer(r"https?://([A-Za-z0-9._-]+)", s))
    need_check = []
    for h, n in hosts.most_common():
        if h in active_hosts:
            note = KNOWN_HOSTS.get(h, "会产生请求，需人工确认是否在启动路径上")
            print("    [请求] %-36s x%-3d %s" % (h, n, note))
            if h not in KNOWN_HOSTS:
                need_check.append(h)
        else:
            note = KNOWN_HOSTS.get(h, "仅链接/文案，不发请求")
            if h == "registry.npmmirror.com" and webfont_off and favicon_inline:
                note = "CDN 构造器残留字符串，已无调用方，不发请求"
            print("           %-36s x%-3d %s" % (h, n, note))

    print("\n[5] 结论")
    problems = []
    if "api.github.com" in hosts:
        problems.append("api.github.com 版本检查仍存在（启动阻塞，必须处理）")
    if "status.lobehub.com" in active_hosts:
        problems.append("状态徽章 iframe 仍存在")
    if "hub-apac-1.lobeobjects.space" in active_hosts:
        problems.append("Logo 仍在从图床加载")
    if "registry.npmmirror.com" in active_hosts:
        problems.append("仍有资源走 registry.npmmirror.com")
    if need_check:
        problems.append("未识别但会产生请求的域名: %s" % ", ".join(need_check))

    if problems:
        for p in problems:
            print("    - %s" % p)
        print("\n    处理建议：见手册第 3、4 节；若结构已变，按第 5 节自行定位。")
    else:
        print("    启动路径干净：没有阻塞性外部请求。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
