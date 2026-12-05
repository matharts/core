"""Check the repository toolchain and supported production feature surface."""

import json
from pathlib import Path
import subprocess
import tomllib


def require(condition, message):
    if not condition:
        raise SystemExit(message)


root = Path(__file__).resolve().parents[2]
toolchain = tomllib.loads((root / "rust-toolchain.toml").read_text())["toolchain"]
mise = tomllib.loads((root / "mise.toml").read_text())["tools"]
require(mise["rust"] == toolchain["channel"], "mise.toml and rust-toolchain.toml must select the same Rust.")

metadata = json.loads(subprocess.check_output(
    ["cargo", "metadata", "--locked", "--no-deps", "--format-version", "1"],
    cwd=root,
))
library = next(package for package in metadata["packages"] if package["name"] == "matharts_core")
features = library["features"]
require(features.keys() == {"default", "serde"} and not features["default"]
        and "dep:serde" in features["serde"],
        "The production feature surface is an empty default plus opt-in serde.")

production = [dependency for dependency in library["dependencies"] if dependency["kind"] != "dev"]
require(all(dependency["optional"] for dependency in production),
        "The default build must have no production dependencies.")
serde = next((dependency for dependency in production if dependency["name"] == "serde"), None)
require(serde is not None, "The serde feature must enable the Serde dependency.")
require(serde["kind"] is None and serde["optional"] and not serde["uses_default_features"],
        "Declare Serde as an optional normal dependency with default features disabled.")
for target in toolchain["targets"]:
    tree = subprocess.check_output(
        ["cargo", "tree", "--locked", "--target", target, "--no-default-features",
         "--features", "serde", "--edges", "normal,no-proc-macro",
         "--prefix", "none", "--format", "{lib} {f}"],
        cwd=root,
        text=True,
    )
    for line in tree.splitlines():
        name, _, enabled = line.removesuffix(" (*)").partition(" ")
        if name in {"serde", "serde_core"}:
            require(not {"std", "alloc"}.intersection(enabled.split(",")),
                    f"{target}: {name} must resolve without its std or alloc features.")
