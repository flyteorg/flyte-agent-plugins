#!/usr/bin/env python3
"""Build every distribution and prove it installs before we publish it.

Run locally exactly as CI runs it:

    python packaging/verify.py

Checks, for both names on both registries:
  * every manifest agrees on one version;
  * every skill has frontmatter with a name matching its directory;
  * the Antigravity manifests agree with the Claude Code ones they mirror;
  * the npm tarball carries the dot-directories Claude Code needs at the package
    root (npm's default file selection is not reliable about those);
  * the built wheel carries the skills as package data;
  * both CLIs install the full skill set into a directory and remove it again;
  * every opt-in plugin is packaged, stays out of a plain `install`, and installs
    and uninstalls by name with `--plugin`.

Requires: node/npm, and either `uv` or `python -m build`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "packaging"))

import build as builder  # noqa: E402

FAILURES: list[str] = []


def check(condition: bool, message: str) -> None:
    if condition:
        print(f"  ok   {message}")
    else:
        print(f"  FAIL {message}")
        FAILURES.append(message)


def run(cmd: list[str], cwd: Path | None = None, check: bool = True, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, capture_output=True, **kw)


def check_versions() -> None:
    print("versions")
    versions = {}
    plugin_manifests = [
        REPO / "plugins" / plugin / manifest
        for plugin in ("flyte", *builder.extra_plugins())
        for manifest in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json", "plugin.json")
    ]
    for path in (*plugin_manifests, REPO / "package.json"):
        versions[path.relative_to(REPO).as_posix()] = json.loads(path.read_text())["version"]
    check(len(set(versions.values())) == 1, f"one version across manifests: {versions}")


def check_antigravity() -> None:
    """Antigravity reads its own manifest (``plugin.json``) and its own MCP config
    (``mcp_config.json``) from the plugin root. Both are hand-maintained mirrors of
    the Claude Code files, so drift between them is the failure to catch.

    The one intended difference: Antigravity rejects ``url``/``type`` on remote
    servers and requires ``serverUrl`` instead.
    """
    print("antigravity")
    plugin = builder.PLUGIN_SRC
    claude = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text())
    manifest = json.loads((plugin / "plugin.json").read_text())
    # The version is compared with every other manifest in check_versions().
    check(
        {k: manifest.get(k) for k in ("name", "description")}
        == {"name": claude["name"], "description": claude["description"]},
        "plugin.json carries the Claude Code manifest's name and description",
    )

    def as_antigravity(server: dict) -> dict:
        if "url" not in server:
            return server
        return {"serverUrl": server["url"], **{k: v for k, v in server.items() if k not in ("url", "type")}}

    expected = {
        name: as_antigravity(server)
        for name, server in json.loads((plugin / ".mcp.json").read_text())["mcpServers"].items()
    }
    actual = json.loads((plugin / "mcp_config.json").read_text())["mcpServers"]
    check(actual == expected, f"mcp_config.json mirrors .mcp.json: {sorted(actual)}")

    # Opt-in plugins carry no MCP servers, so only the manifest can drift.
    for extra in builder.extra_plugins():
        root = builder.PLUGINS_DIR / extra
        claude = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
        for mirror in ("plugin.json", ".codex-plugin/plugin.json"):
            manifest = json.loads((root / mirror).read_text())
            check(
                {k: manifest.get(k) for k in ("name", "description")}
                == {"name": claude["name"], "description": claude["description"]},
                f"{extra}: {mirror} carries the Claude Code manifest's name and description",
            )
        check(claude["name"] == extra, f"{extra}: manifest name matches its directory")


def check_marketplaces() -> None:
    """Every plugin directory must be listed in both marketplace catalogs, or it
    ships in the packages but cannot be installed as a plugin."""
    print("marketplaces")
    expected = {"flyte", *builder.extra_plugins()}
    claude = json.loads((REPO / ".claude-plugin/marketplace.json").read_text())
    check(
        {(p["name"], p["source"]) for p in claude["plugins"]}
        == {(name, f"./plugins/{name}") for name in expected},
        f".claude-plugin/marketplace.json lists every plugin: {sorted(expected)}",
    )
    agents = json.loads((REPO / ".agents/plugins/marketplace.json").read_text())
    check(
        {(p["name"], p["source"]["path"]) for p in agents["plugins"]}
        == {(name, f"./plugins/{name}") for name in expected},
        f".agents/plugins/marketplace.json lists every plugin: {sorted(expected)}",
    )


def check_extra_plugins(label: str, argv: list[str], other_argv: list[str] | None, workdir: Path) -> None:
    """Opt-in plugins must be reachable by name and absent from a plain install."""
    listed = run([*argv, "plugins"]).stdout
    names = [line.split("\t")[0] for line in listed.strip().splitlines()]
    check(names == ["flyte", *builder.extra_plugins()], f"`plugins` lists the bundled plugins: {names}")
    if other_argv is not None:
        check(run([*other_argv, "plugins"]).stdout == listed, "both CLIs emit identical `plugins`")
    for extra in builder.extra_plugins():
        dest = workdir / f"{label}-{extra}"
        run([*argv, "install", "--plugin", extra, "--dir", str(dest)])
        installed = sorted(p.name for p in dest.iterdir() if (p / "SKILL.md").is_file())
        check(installed == builder.skill_names(extra), f"`install --plugin {extra}` writes exactly its skills: {installed}")
        source = builder.PLUGINS_DIR / extra / "skills"
        want = sorted(f.relative_to(source).as_posix() for f in source.rglob("*") if f.is_file())
        got = sorted(f.relative_to(dest).as_posix() for f in dest.rglob("*") if f.is_file())
        check(got == want, f"`install --plugin {extra}` copies every file ({len(got)})")
        check(
            run([*argv, "list", "--plugin", extra]).stdout.split() == builder.skill_names(extra),
            f"`list --plugin {extra}` names its skills",
        )
        run([*argv, "uninstall", "--plugin", extra, "--dir", str(dest)])
        check(not any(dest.iterdir()), f"`uninstall --plugin {extra}` removes them again")
    r = run([*argv, "install", "--plugin", "nope", "--dir", str(workdir / "nope")], check=False)
    check(r.returncode == 2 and not (workdir / "nope").exists(), "an unknown --plugin is refused")


def check_targets(workdir: Path, npm_pkg: Path, py_exe: str) -> None:
    """The Python and Node CLIs declare harness targets independently, so a
    target added to one and forgotten in the other is a real drift risk."""
    print("targets")
    node_out = run(["node", str(npm_pkg / "bin" / "cli.mjs"), "install", "--target", "nope"], check=False)
    py_out = run([py_exe, "install", "--target", "nope"], check=False)

    def parse(stderr: str) -> set[str]:
        # Both CLIs reject an unknown target by listing the valid ones, but
        # argparse quotes its choices and the Node parser does not.
        listed = stderr.split("choose from ")[-1].split(")")[0]
        return {t.strip().strip("'\"") for t in listed.split(",") if t.strip()}

    node_targets, py_targets = parse(node_out.stderr), parse(py_out.stderr)
    check(
        node_targets == py_targets and len(py_targets) > 1,
        f"both CLIs declare the same targets: {sorted(py_targets)}",
    )


def check_mcp(dist: str, npm_pkg: Path, py_exe: str) -> None:
    """The `mcp` subcommand builds `claude`/`codex` command lines that reconfigure
    a user's harness, so the two implementations must agree exactly.

    Only `flyte-agent-plugins` ships it; `flyte-skills` must refuse with a pointer
    rather than a bare argparse error.
    """
    print(f"mcp ({dist})")
    node_cli = str(npm_pkg / "bin" / "cli.mjs")
    declared = set(json.loads((builder.PLUGIN_SRC / ".mcp.json").read_text())["mcpServers"])

    if not builder.has_mcp(dist):
        for label, argv in (("python", [py_exe]), ("node", ["node", node_cli])):
            r = run([*argv, "mcp", "list"], check=False)
            check(
                r.returncode == 2 and "flyte-agent-plugins" in r.stderr,
                f"{label}: `mcp` is refused with a pointer to flyte-agent-plugins",
            )
            check("mcp" not in run([*argv, "--help"], check=False).stdout,
                  f"{label}: `mcp` is absent from --help")
        return

    listed = run([py_exe, "mcp", "list"]).stdout
    names = {line.split("\t")[0] for line in listed.strip().splitlines() if line.strip()}
    check(names == declared, f"`mcp list` reports the bundled servers: {sorted(names)}")

    # Both CLIs skip a harness whose binary is absent, and neither `claude` nor
    # `codex` exists on a CI runner -- without stubs every comparison below would
    # be empty-vs-empty and prove nothing. These are never executed: --dry-run
    # prints the command lines instead of running them.
    stub_dir = npm_pkg.parent / "stub-bin"
    stub_dir.mkdir(exist_ok=True)
    for binary in ("claude", "codex"):
        stub = stub_dir / binary
        stub.write_text("#!/bin/sh\nexit 0\n")
        stub.chmod(0o755)
    env = {**os.environ, "PATH": f"{stub_dir}{os.pathsep}{os.environ['PATH']}"}

    for label, argv in (
        ("list", ["mcp", "list"]),
        ("install --target claude", ["mcp", "install", "--target", "claude", "--dry-run"]),
        ("install --target codex", ["mcp", "install", "--target", "codex", "--dry-run"]),
        ("install (auto-detect)", ["mcp", "install", "--dry-run"]),
        ("uninstall", ["mcp", "uninstall", "--target", "claude", "--dry-run"]),
    ):
        py = run([py_exe, *argv], check=False, env=env).stdout
        node = run(["node", node_cli, *argv], check=False, env=env).stdout
        check(py == node and py.strip() != "", f"both CLIs emit identical `{label}`")


def check_skills() -> None:
    print("skills")
    names = builder.skill_names()
    check(len(names) > 0, f"{len(names)} skills found")
    located = [("flyte", name) for name in names]
    for extra in builder.extra_plugins():
        extra_names = builder.skill_names(extra)
        check(len(extra_names) > 0, f"{extra}: {len(extra_names)} skill(s) found")
        check(not set(extra_names) & set(names), f"{extra}: no skill name collides with flyte's")
        located += [(extra, name) for name in extra_names]
    for plugin, name in located:
        text = (REPO / "plugins" / plugin / "skills" / name / "SKILL.md").read_text()
        if not text.startswith("---\n"):
            check(False, f"{name}: SKILL.md has YAML frontmatter")
            continue
        fm = text.split("---\n", 2)[1]
        declared = next(
            (ln.split(":", 1)[1].strip() for ln in fm.splitlines() if ln.startswith("name:")),
            None,
        )
        has_desc = any(ln.startswith("description:") for ln in fm.splitlines())
        check(declared == name and has_desc, f"{name}: frontmatter name + description")


def check_npm(dist: str, pkg: Path, workdir: Path) -> None:
    print(f"npm {dist}")
    out = run(["npm", "pack", "--dry-run", "--json"], cwd=pkg).stdout
    files = {f["path"] for f in json.loads(out)[0]["files"]}
    for required in (
        ".claude-plugin/plugin.json",
        ".codex-plugin/plugin.json",
        ".mcp.json",
        "plugin.json",
        "mcp_config.json",
        "bin/cli.mjs",
    ):
        check(required in files, f"tarball contains {required}")
    packed = {f.split("/")[1] for f in files if f.startswith("skills/")}
    check(packed == set(builder.skill_names()), f"tarball contains all {len(builder.skill_names())} skills")
    for extra in builder.extra_plugins():
        check(f"plugins/{extra}/.claude-plugin/plugin.json" in files, f"tarball contains plugins/{extra}")

    dest = workdir / f"npm-{dist}"
    cli = str(pkg / "bin" / "cli.mjs")
    run(["node", cli, "install", "--dir", str(dest)])
    installed = sorted(p.name for p in dest.iterdir() if (p / "SKILL.md").is_file())
    check(installed == builder.skill_names(), f"`{dist} install --dir` writes every skill")
    run(["node", cli, "uninstall", "--dir", str(dest)])
    check(not any(dest.iterdir()), f"`{dist} uninstall --dir` removes them again")
    check_extra_plugins(f"npm-{dist}", ["node", cli], None, workdir)
    check(run(["node", cli, "version"]).stdout.strip() == builder.version(), "`version` matches manifest")
    emitted = run(["node", cli, "emit-plugin"]).stdout
    check(
        emitted.count("\n") == 1 and Path(emitted.strip()).is_absolute(),
        "`emit-plugin` prints exactly one absolute path",
    )


def build_wheel(pkg: Path) -> Path:
    try:
        run([sys.executable, "-m", "build", "--wheel"], cwd=pkg)
    except (subprocess.CalledProcessError, FileNotFoundError):
        run(["uv", "build", "--wheel"], cwd=pkg)
    return next((pkg / "dist").glob("*.whl"))


def check_pypi(dist: str, pkg: Path, workdir: Path) -> None:
    print(f"pypi {dist}")
    wheel = build_wheel(pkg)
    import zipfile

    names = set(zipfile.ZipFile(wheel).namelist())
    mod = builder.module_name(dist)
    check(f"{mod}/plugin/.claude-plugin/plugin.json" in names, "wheel contains .claude-plugin/plugin.json")
    for required in (".mcp.json", "plugin.json", "mcp_config.json"):
        check(f"{mod}/plugin/{required}" in names, f"wheel contains {required}")
    packed = {n.split("/")[3] for n in names if n.startswith(f"{mod}/plugin/skills/")}
    check(packed == set(builder.skill_names()), f"wheel contains all {len(builder.skill_names())} skills")
    for extra in builder.extra_plugins():
        check(f"{mod}/plugin/plugins/{extra}/.claude-plugin/plugin.json" in names, f"wheel contains plugins/{extra}")

    venv = workdir / f"venv-{dist}"
    if shutil.which("uv"):
        run(["uv", "venv", "--quiet", str(venv)])
        run(["uv", "pip", "install", "--quiet", "--python", str(venv / "bin/python"), str(wheel)])
    else:
        run([sys.executable, "-m", "venv", str(venv)])
        run([str(venv / "bin/pip"), "install", "--quiet", str(wheel)])

    exe = str(venv / "bin" / dist)
    dest = workdir / f"pypi-{dist}"
    run([exe, "install", "--dir", str(dest)])
    installed = sorted(p.name for p in dest.iterdir() if (p / "SKILL.md").is_file())
    check(installed == builder.skill_names(), f"`{dist} install --dir` writes every skill")
    run([exe, "uninstall", "--dir", str(dest)])
    check(not any(dest.iterdir()), f"`{dist} uninstall --dir` removes them again")
    node_cli = ["node", str(workdir / "build" / "npm" / dist / "bin" / "cli.mjs")]
    check_extra_plugins(f"pypi-{dist}", [exe], node_cli, workdir)
    check(run([exe, "version"]).stdout.strip() == builder.version(), "`version` matches manifest")
    emitted = run([exe, "emit-plugin"]).stdout
    check(
        emitted.count("\n") == 1 and Path(emitted.strip()).is_absolute(),
        "`emit-plugin` prints exactly one absolute path",
    )
    check_targets(workdir, workdir / "build" / "npm" / dist, exe)
    check_mcp(dist, workdir / "build" / "npm" / dist, exe)


def main() -> int:
    check_versions()
    check_skills()
    check_antigravity()
    check_marketplaces()

    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        outdir = workdir / "build"
        subprocess.run(
            [sys.executable, str(REPO / "packaging/build.py"), "--outdir", str(outdir)],
            check=True,
        )
        for dist in builder.DISTS:
            check_npm(dist, outdir / "npm" / dist, workdir)
            check_pypi(dist, outdir / "pypi" / dist, workdir)

    print()
    if FAILURES:
        print(f"{len(FAILURES)} check(s) failed:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
