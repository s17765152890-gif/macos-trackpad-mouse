"""Read-only checks for the macOS and Scroll Reverser 2.1.1 profile."""
import json
import os
import plistlib
import subprocess
import sys
from pathlib import Path


def read_preferences(domain):
    result = subprocess.run(
        ["/usr/bin/defaults", "export", domain, "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False,
    )
    return plistlib.loads(result.stdout) if result.returncode == 0 else {}


def device_checks(sources, profile):
    # Local HID sources only. Never print device keys, names or usage history.
    # https://github.com/pilotmoon/Scroll-Reverser/blob/v2.1.1/SourceTable.h
    modes = {"natural": 1, "classic": 2, "matchVertical": 4}
    for category, device, label in [(0, "trackpad", "触控板"), (1, "mouse", "滚轮鼠标")]:
        rows = [row for row in sources.values()
                if row.get("Kind") == 0 and row.get("Category") == category
                and row.get("Continuous") == (device == "trackpad")]
        if not rows:
            yield False, f"未找到{label}记录，请先用它滚动一次"
            continue
        target = profile[device]
        for index, row in enumerate(rows, start=1):
            name = f"{label} {index}"
            yield row.get("VerticalMode") == modes[target["vertical"]], f"{name} 纵向"
            yield row.get("HorizontalMode") == modes[target["horizontal"]], f"{name} 横向"
            if device == "mouse":
                yield row.get("StepSizeEnabled") == target["fixedStep"], f"{name} 固定步长"


def main():
    if sys.platform != "darwin":
        sys.exit("请在 macOS 上运行此脚本。")
    target = json.loads(Path(__file__).with_name("profile.json").read_text(encoding="utf-8"))
    sr = target["scrollReverser"]
    prefs = read_preferences("com.pilotmoon.scroll-reverser")
    natural = subprocess.run(
        ["/usr/bin/defaults", "read", "-g", "com.apple.swipescrolldirection"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False,
    )
    running = subprocess.run(["/usr/bin/pgrep", "-u", str(os.getuid()),
                              "-x", "Scroll Reverser"], stdout=subprocess.DEVNULL)
    checks = [
        (natural.stdout.strip() == (b"1" if target["macOS"]["naturalScrolling"] else b"0"),
         "系统自然滚动"),
        (running.returncode == 0, "Scroll Reverser 正在运行"),
        (prefs.get("InvertScrollingOn") == sr["enabled"], "Scroll Reverser 启用开关"),
        *device_checks(prefs.get("Sources", {}), sr),
    ]
    for ok, name in checks:
        print("✓" if ok else "请核对", name)
    print("请在系统设置中另行确认三指切换桌面、辅助功能权限和登录项。")
    return 0 if all(ok for ok, _ in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
