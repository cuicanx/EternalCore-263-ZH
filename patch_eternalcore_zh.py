# -*- coding: utf-8 -*-
"""把本地 2.0.1 的中文本地化移植到官方 EternalCore 2.1.1-SNAPSHOT+39。

官方 2.1.1 已自带 GlowingEntities 2.1.0（见 EternalCoreLoaderConstants），
因此不再需要手工替换发光库；本脚本只移植汉化：

1. 覆盖 Language / TranslationFactory / TranslationFactory$1：加入 ZH 枚举与 switch 分支。
2. 新增所有 ZH*Messages.class、ZHTranslation*.class、NamesCN.class。
3. 不复制本地独有的 Teleport* 业务类（官方 2.1.1 已重构/移动这些功能）。

用法：python patch_eternalcore_zh.py <official-2.1.1.jar> <local-2.0.1-zh.jar> <out.jar>
"""
import os
import sys
import zipfile

OVERRIDE = {
    "com/eternalcode/core/translation/Language.class",
    "com/eternalcode/core/translation/implementation/TranslationFactory.class",
    "com/eternalcode/core/translation/implementation/TranslationFactory$1.class",
}


def is_zh(name: str) -> bool:
    if not name.endswith(".class"):
        return False
    base = os.path.basename(name)
    return base.startswith("ZH") or base == "NamesCN.class"


def main() -> None:
    if len(sys.argv) not in (4, 5):
        raise SystemExit("usage: patch_eternalcore_zh.py <official.jar> <local.jar> <out.jar> [remapped-zh-dir]")
    official, local, out = sys.argv[1], sys.argv[2], sys.argv[3]
    zh_dir = sys.argv[4] if len(sys.argv) > 4 else None

    with zipfile.ZipFile(local) as z:
        local_entries = {n: z.read(n) for n in z.namelist() if n.endswith(".class")}

    missing = OVERRIDE - set(local_entries)
    if missing:
        raise SystemExit("missing override classes in local jar: " + str(sorted(missing)))

    zh_added = []
    with zipfile.ZipFile(official) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        official_names = set(zin.namelist())
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in OVERRIDE:
                data = local_entries[item.filename]
            zout.writestr(item, data)
        if zh_dir:
            # 使用已按 2.1.1 包路径重映射过的 ZH 类（ping / teleport 在 2.1.1 中挪了包）
            for root, _, files in os.walk(zh_dir):
                for f in files:
                    if not f.endswith(".class"):
                        continue
                    full = os.path.join(root, f)
                    name = os.path.relpath(full, zh_dir).replace("\\", "/")
                    if name in official_names or name in OVERRIDE:
                        continue
                    zout.write(full, name)
                    zh_added.append(name)
        else:
            for name, data in sorted(local_entries.items()):
                if name in official_names or name in OVERRIDE:
                    continue
                if is_zh(name):
                    zout.writestr(name, data)
                    zh_added.append(name)

    print("overridden:", len(OVERRIDE), "classes")
    print("added ZH classes:", len(zh_added))
    print("output:", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
