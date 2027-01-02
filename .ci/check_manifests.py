"""Fail when the plugin manifests break the install id, pin a version, float a pin,
or reference a script, server package or userConfig key that does not exist."""

import json
import re
import sys
import tomllib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
market = json.loads((root / ".claude-plugin/marketplace.json").read_text())
plugin = json.loads((root / "plugins/homelab/.claude-plugin/plugin.json").read_text())

errors = []
if market["plugins"][0]["name"] != plugin["name"]:
    errors.append("marketplace entry name differs from plugin.json name")
# Installed copies track the commit of plugins/homelab only while neither
# manifest sets a version; a version pins them until it changes.
if "version" in plugin or "version" in market["plugins"][0]:
    errors.append("plugin.json and the marketplace entry must not set version")
# Third-party MCP servers run from third-party/package-lock.json through
# run-node-server.sh; npx would resolve their dependency tree at every launch.
scripts = sorted((root / "plugins/homelab/scripts").glob("*.sh"))
for name, server in plugin["mcpServers"].items():
    argv = [str(server.get("command", ""))] + [str(a) for a in server.get("args", [])]
    if "npx" in argv:
        errors.append(f"{name}: starts through npx; use run-node-server.sh")
for script in scripts:
    if re.search(r"^[^#]*\bnpx\b", script.read_text(), re.M):
        errors.append(f"{script.name}: calls npx; use run-node-server.sh")
third = root / "plugins/homelab/third-party"
npm_pkg = json.loads((third / "package.json").read_text())
npm_lock = json.loads((third / "package-lock.json").read_text())
deps = npm_pkg.get("dependencies", {})
for dep, version in deps.items():
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append(f"third-party/package.json: {dep} {version!r} is not an exact X.Y.Z")
    locked_version = npm_lock.get("packages", {}).get(f"node_modules/{dep}", {}).get("version")
    if locked_version != version:
        errors.append(f"third-party: {dep} is {version} in package.json, {locked_version} in the lock")
if npm_lock.get("packages", {}).get("", {}).get("dependencies") != deps:
    errors.append("third-party/package-lock.json does not match package.json; run npm install --package-lock-only")
# The Python servers start through run-server.sh with a module name; a wrong
# name only shows when that server fails to start in a session.
src = root / "plugins/homelab/server/src/homelab_mcp"
for name, server in plugin["mcpServers"].items():
    args = [str(a) for a in server.get("args", [])]
    for i, arg in enumerate(args):
        if arg.endswith("/scripts/run-server.sh"):
            module = args[i + 1] if i + 1 < len(args) else ""
            if not (src / f"{module}.py").is_file():
                errors.append(f"{name}: run-server.sh module {module!r} has no {module}.py")
            # Claude Code exports CLAUDE_PLUGIN_DATA itself; an env entry would
            # replace it with the unsubstituted literal "${CLAUDE_PLUGIN_DATA}".
            if "CLAUDE_PLUGIN_DATA" in (server.get("env") or {}):
                errors.append(f"{name}: do not set CLAUDE_PLUGIN_DATA in env")
# Each of these mistakes shows only when a session starts the server or hook.
text = json.dumps(plugin)
for ref in sorted(set(re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\s]+)", text))):
    if not (root / "plugins/homelab" / ref).is_file():
        errors.append(f"plugin.json: ${{CLAUDE_PLUGIN_ROOT}}/{ref} does not exist")
for key in sorted(set(re.findall(r"\$\{user_config\.(\w+)\}", text))):
    if key not in plugin.get("userConfig", {}):
        errors.append(f"plugin.json: ${{user_config.{key}}} is not declared in userConfig")
node_bins = [
    str(server["args"][i + 1])
    for server in plugin["mcpServers"].values()
    for i, arg in enumerate(server.get("args", [])[:-1])
    if str(arg).endswith("/scripts/run-node-server.sh")
]
for script in scripts:
    node_bins += re.findall(r"run-node-server\.sh\"?\s+([\w@/.-]+)", script.read_text())
for bin_name in sorted(set(node_bins)):
    if bin_name not in deps:
        errors.append(f"run-node-server.sh {bin_name}: not a dependency in third-party/package.json")
if errors:
    sys.exit("\n".join(errors))
print("manifests ok")
