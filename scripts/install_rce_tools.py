"""Install the tutorial tools into RCE (works on Windows and Linux).

Run via pixi from the repository root:

    pixi run install-rce-tools                  # default RCE profile (~/.rce/default)
    pixi run install-rce-tools --profile PATH   # custom RCE profile directory

For every tools/<tool>/integration/tools/common/<Name>/configuration.json this
writes a copy into <profile>/integration/tools/common/<Name>/ with
  * toolDirectory set to the tool's location in this checkout,
  * one command for Windows *and* Linux that runs the tool through pixi
    (no conda activation, no machine-specific paths, no `call` needed),
  * the outdated "copy resources/" pre-script removed.
RCE picks up the changes automatically, no restart needed.
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(REPO, "pixi.toml")


def find_pixi():
    exe = os.environ.get("PIXI_EXE") or shutil.which("pixi")
    if not exe:
        sys.exit("pixi executable not found on PATH")
    return os.path.abspath(exe)


def tool_command(shipped_windows_cmd, pixi):
    """Turn 'activate.bat ...\\npython "${dir:tool}"/main.py ARGS' into a pixi call."""
    m = re.search(r'python\s+"\$\{dir:tool\}"/main\.py(?P<args>[^\r\n]*)', shipped_windows_cmd)
    if not m:
        raise ValueError(f"unexpected command: {shipped_windows_cmd!r}")
    return (f'"{pixi}" run --frozen --manifest-path "{MANIFEST}" '
            f'python "${{dir:tool}}/main.py"{m.group("args")}')


def main():
    default_profile = os.path.join(os.path.expanduser("~"), ".rce", "default")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--profile", default=default_profile, help=f"RCE profile directory (default: {default_profile})")
    args = p.parse_args()

    pixi = find_pixi()
    target_root = os.path.join(args.profile, "integration", "tools", "common")
    pattern = os.path.join(REPO, "tools", "*", "integration", "tools", "common", "*", "configuration.json")
    configs = sorted(glob.glob(pattern))
    if not configs:
        sys.exit("No tool integrations found below tools/. Is this the repository root?")

    for path in configs:
        src_dir = os.path.dirname(path)
        tool_dir = path.split(os.sep + "integration" + os.sep)[0]
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)

        cmd = tool_command(cfg["commandScriptWindows"], pixi)
        cfg["launchSettings"][0]["toolDirectory"] = tool_dir
        cfg.update({
            "commandScriptWindows": cmd, "enableCommandScriptWindows": True,
            "commandScriptLinux": cmd, "enableCommandScriptLinux": True,
        })
        if "shutil.copytree" in cfg.get("preScript", ""):
            cfg["preScript"] = ""

        dst = os.path.join(target_root, cfg["toolName"])
        os.makedirs(dst, exist_ok=True)
        for item in os.listdir(src_dir):  # docs etc.
            if item != "configuration.json":
                s = os.path.join(src_dir, item)
                (shutil.copytree(s, os.path.join(dst, item), dirs_exist_ok=True)
                 if os.path.isdir(s) else shutil.copy2(s, dst))
        icon = cfg.get("toolIconPath", "")
        if icon and os.path.isfile(os.path.join(tool_dir, icon)):
            shutil.copy2(os.path.join(tool_dir, icon), dst)
        with open(os.path.join(dst, "configuration.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        print(f"installed {cfg['toolName']!r} -> {dst}")


if __name__ == "__main__":
    main()
