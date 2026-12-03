"""Refresh or verify the host profiles shipped in the Agent Ops repository."""

import argparse
import json
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOSTS = ("codex", "claude", "pi")
EFFORTS = ("low", "medium", "high", "xhigh")
IDENTIFIER = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
METADATA = {
    "name": "agent-ops", "version": "0.3.0",
    "description": "Named model and reasoning-effort profiles for delegated work.",
}


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate configuration key: {key}")
        result[key] = value
    return result


def load_profiles(path):
    config = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    require(isinstance(config, dict) and set(config) == {"roles", "models"}, "Expected roles and models.")
    models, roles = config["models"], config["roles"]
    require(isinstance(models, dict) and models, "Define at least one model.")
    for alias, bindings in models.items():
        require(isinstance(bindings, dict) and set(bindings) == set(HOSTS), f"Invalid hosts for {alias}.")
        for host, model in bindings.items():
            require(isinstance(model, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/-]*", model),
                    f"Invalid model ID for {alias}.{host}.")
        require(re.fullmatch(r"[^/]+/[^/].*", bindings["pi"]), f"Use provider/model for {alias}.pi.")
    require(isinstance(roles, dict) and roles, "Define at least one role.")
    profiles = []
    names = set()
    for role, definition in roles.items():
        require(IDENTIFIER.fullmatch(role), f"Invalid role name: {role}.")
        require(isinstance(definition, dict) and set(definition) == {"models", "efforts", "tasks"},
                f"Expected models, efforts and tasks for {role}.")
        allowed, tasks = definition["models"], definition["tasks"]
        require(isinstance(allowed, list) and allowed and all(isinstance(m, str) and m in models for m in allowed),
                f"Invalid model list for {role}.")
        require(isinstance(tasks, dict) and tasks, f"Define at least one task for {role}.")
        efforts = definition["efforts"]
        require(isinstance(efforts, list) and efforts and all(e in EFFORTS for e in efforts),
                f"Invalid effort list for {role}.")
        for task, spec in tasks.items():
            name = f"{role}-{task}"
            require(IDENTIFIER.fullmatch(task) and len(name) <= 64, f"Invalid task name: {name}.")
            require(name not in names, f"Two tasks resolve to the same profile: {name}.")
            names.add(name)
            require(isinstance(spec, dict) and set(spec) == {"model", "effort", "label"}, f"Invalid task: {name}.")
            require(spec["model"] in allowed, f"Model outside the {role} allowlist: {spec['model']}.")
            require(spec["effort"] in efforts, f"Unsupported effort for {name}: {spec['effort']}.")
            label = spec["label"]
            require(isinstance(label, str) and label.strip() and len(label) <= 500 and len(label.splitlines()) == 1,
                    f"Supply a short one-line label for {name}.")
            profiles.append(dict(name=name, models=models[spec["model"]], label=label, effort=spec["effort"]))
    return profiles


def package(host, profiles):
    files = {}
    session_args = {}
    roles = {}
    for profile in profiles:
        name, label = profile["name"], profile["label"]
        model, effort = profile["models"][host], profile["effort"]
        if host == "pi":
            roles[name] = {"model": f"{model}:{effort}", "hint": label}
            session_args[name] = ["--model", model, "--thinking", effort]
        elif host == "claude":
            fields = dict(name=name, description=label, model=model, effort=effort)
            frontmatter = "".join(f"{key}: {json.dumps(value)}\n" for key, value in fields.items())
            files[f"agents/{name}.md"] = f"---\n{frontmatter}---\n"
            roles[name] = dict(description=label, model=model, effort=effort, prompt="")
            session_args[name] = ["--model", model, "--effort", effort]
        else:
            native_name = "ops_" + name.replace("-", "_")
            fields = dict(name=native_name, description=label, model=model, model_reasoning_effort=effort,
                          developer_instructions="Follow the caller's assignment and applicable skill instructions.")
            files[f"agents/{native_name}.toml"] = "".join(
                f"{key} = {json.dumps(value, ensure_ascii=False)}\n" for key, value in fields.items())
            session_args[name] = ["--model", model, "-c", f"model_reasoning_effort={effort}"]

    if host == "pi":
        files["settings.json"] = json_text({"minimalSubagents": {"modelRoles": roles}})
    elif host == "claude":
        files[".claude-plugin/plugin.json"] = json_text(METADATA)
        files["agents.json"] = json_text(roles)
    files["session-args.json"] = json_text(session_args)
    return files


def write_profile(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_bytes(content.encode("utf-8"))
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "agent-ops.json")
    parser.add_argument("--output", type=Path, default=ROOT / "integrations")
    parser.add_argument("--check", action="store_true", help="Check that host files match the catalog without writing.")
    args = parser.parse_args()
    try:
        profiles = load_profiles(args.config)
        expected = {args.output / host / name: content for host in HOSTS
                    for name, content in package(host, profiles).items()}
        for directory, pattern in (("codex", "*.toml"), ("claude", "*.md")):
            for path in (args.output / directory / "agents").rglob(pattern):
                require(path in expected, f"Unexpected agent file: {path}. Review it before regenerating.")
        for path, content in expected.items():
            if path.is_file() and path.read_text(encoding="utf-8") == content:
                continue
            require(not args.check, f"Missing or outdated profile file: {path}")
            write_profile(path, content)
        print(f"Verified {len(profiles)} profiles for {', '.join(HOSTS)}.")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Agent Ops: {error}\n")


if __name__ == "__main__":
    main()
