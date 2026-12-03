#!/usr/bin/env python3
"""Generate a hybrid post-quantum SSH user key: ssh-keygen -t mldsa44-ed25519."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

KEY_TYPE = "mldsa44-ed25519"
PUB_TYPE = "ssh-mldsa44-ed25519"
DEFAULT_BASENAME = "id_mldsa44_ed25519"
REQUIRED_RELEASE = "OpenSSH 10.6"
EXPERIMENTAL_NAME = "ssh-mldsa44-ed25519@openssh.com"
KEX_EXAMPLE = "mlkem768x25519-sha256"


def default_key_path() -> Path:
    return Path.home() / ".ssh" / DEFAULT_BASENAME


def git_work_tree(path: Path) -> Path | None:
    directory = path if path.is_dir() else path.parent
    while not directory.exists() and directory != directory.parent:
        directory = directory.parent
    if not directory.exists():
        return None
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return None
    if result.returncode != 0:
        return None
    top = result.stdout.strip()
    return Path(top).resolve() if top else None


def refuse_git_work_tree(path: Path) -> None:
    top = git_work_tree(path)
    if top is None:
        return
    sys.exit(
        f"Refusing to write {path} inside the git working tree {top}. "
        "Choose a path outside the repository, such as ~/.ssh/id_mldsa44_ed25519."
    )


def ssh_version_from_keygen(ssh_keygen: str) -> str:
    sibling = Path(ssh_keygen).resolve().parent / "ssh"
    if sibling.is_file() and os.access(sibling, os.X_OK):
        result = subprocess.run(
            [str(sibling), "-V"], capture_output=True, text=True, check=False
        )
        text = (result.stderr or result.stdout).strip()
        if text:
            return text.splitlines()[0]
    return "unknown"


def supports_mldsa44_ed25519(ssh_keygen: str) -> bool:
    # An unknown long option prints usage and does not start key generation.
    # Calling ssh-keygen with no arguments would prompt to write a default key.
    try:
        result = subprocess.run(
            [ssh_keygen, "--pq-ssh-keygen-probe"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return False
    return KEY_TYPE in (result.stdout + result.stderr)


def candidate_keygens(explicit: str | None) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()

    def add(raw: str | None) -> None:
        if not raw:
            return
        path = str(Path(raw).expanduser())
        if path in seen:
            return
        seen.add(path)
        found.append(path)

    add(explicit)
    add(os.environ.get("PQ_SSH_KEYGEN"))
    add(shutil.which("ssh-keygen"))
    script_dir = Path(__file__).resolve().parent
    add(str(script_dir.parent / "openssh-10.6" / "bin" / "ssh-keygen"))
    add("/workspace/openssh-10.6/bin/ssh-keygen")
    add(str(Path.home() / "openssh-10.6" / "bin" / "ssh-keygen"))
    add("/usr/local/bin/ssh-keygen")
    return found


def inspect_keygen(path: str) -> tuple[str, str, bool] | None:
    exe = Path(path)
    if not exe.is_file() or not os.access(exe, os.X_OK):
        return None
    resolved = str(exe.resolve())
    version = ssh_version_from_keygen(resolved)
    return resolved, version, supports_mldsa44_ed25519(resolved)


def find_ssh_keygen(explicit: str | None) -> tuple[str | None, list[tuple[str, str]]]:
    rejected: list[tuple[str, str]] = []
    if explicit:
        inspected = inspect_keygen(str(Path(explicit).expanduser()))
        if inspected is None:
            return None, rejected
        resolved, version, supported = inspected
        if supported:
            return resolved, rejected
        return None, [(resolved, version)]
    for path in candidate_keygens(None):
        inspected = inspect_keygen(path)
        if inspected is None:
            continue
        resolved, version, supported = inspected
        if supported:
            return resolved, rejected
        rejected.append((resolved, version))
    return None, rejected


def too_old_message(
    rejected: list[tuple[str, str]],
    *,
    explicit: bool = False,
    alternative: str | None = None,
) -> str:
    if explicit and rejected:
        path, version = rejected[0]
        lead = f"{path} does not support {KEY_TYPE} ({version})."
    else:
        lead = f"No ssh-keygen on this system supports {KEY_TYPE}."
    lines = [
        lead,
        "",
        f"{REQUIRED_RELEASE} (released 2026-10-06) enabled the standard algorithm "
        f"name {PUB_TYPE}. OpenSSH 10.4 and 10.5 used the experimental name "
        f"{EXPERIMENTAL_NAME}; keys from that experimental support must be regenerated.",
        "",
        "This wrapper did not generate a key.",
    ]
    if rejected and not explicit:
        lines.append("")
        lines.append("ssh-keygen binaries that were found but are too old:")
        for path, version in rejected:
            lines.append(f"  {path}  ({version})")
    if alternative:
        lines.append("")
        lines.append(
            f"A supporting ssh-keygen was found at {alternative}. "
            "Rerun without --ssh-keygen, or pass that path."
        )
    else:
        lines.append("")
        lines.append(
            "Install or build OpenSSH 10.6 or newer, without replacing the system "
            "ssh if you only need a local prefix, then rerun this command."
        )
    return "\n".join(lines)


def agent_instructions(pub_path: str | None) -> str:
    verify_target = pub_path or f"~/.ssh/{DEFAULT_BASENAME}.pub"
    return "\n".join(
        [
            f"Generate a hybrid post-quantum SSH user key with the standard algorithm name {PUB_TYPE}.",
            "",
            "Do:",
            f"1. Generate the key with: ssh-keygen -t {KEY_TYPE}",
            f"2. Use {REQUIRED_RELEASE} or newer, which enabled the standard name {PUB_TYPE}.",
            "3. Put only the .pub line in authorized_keys on the server.",
            f"4. Confirm both the client and the server support {PUB_TYPE}.",
            "",
            "Do not:",
            "- Do not commit or paste the private key.",
            f"- Do not use the old experimental name {EXPERIMENTAL_NAME}. Keys from OpenSSH 10.4 or 10.5 experimental support must be regenerated.",
            f"- Do not treat this as post-quantum key exchange. This key is for signatures and authentication. Key exchange is a separate setting ({KEX_EXAMPLE}).",
            "- Do not configure sshd or change TLS based on this generator.",
            "",
            "Verify:",
            f"Run: ssh-keygen -lf {verify_target}",
            f"Pass when the public key type string is {PUB_TYPE} and the fingerprint lists MLDSA44-ED25519. The private key must not be in git or pasted anywhere.",
        ]
    )


def print_agent_block(pub_path: str | None) -> None:
    print("Agent instructions (copy from the next line through the end marker):")
    print("-----BEGIN AGENT INSTRUCTIONS-----")
    print(agent_instructions(pub_path))
    print("-----END AGENT INSTRUCTIONS-----")


def public_key_type(pub_file: Path) -> str:
    first = pub_file.read_text(encoding="utf-8").split(None, 1)
    if not first:
        sys.exit(f"The public key file {pub_file} is empty.")
    return first[0]


def fingerprint(ssh_keygen: str, pub_file: Path) -> str:
    result = subprocess.run(
        [ssh_keygen, "-lf", str(pub_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        err = (result.stderr or result.stdout).strip()
        sys.exit(f"ssh-keygen -lf failed: {err}")
    return result.stdout.strip()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            f"Generate a hybrid post-quantum SSH user key with "
            f"ssh-keygen -t {KEY_TYPE}."
        )
    )
    parser.add_argument(
        "-f",
        "--file",
        dest="file",
        help=f"output path for the private key (default: ~/.ssh/{DEFAULT_BASENAME})",
    )
    parser.add_argument(
        "-C",
        "--comment",
        dest="comment",
        help="key comment (passed to ssh-keygen -C)",
    )
    parser.add_argument(
        "-N",
        "--passphrase",
        dest="passphrase",
        help="key passphrase. Omit this to let ssh-keygen prompt.",
    )
    parser.add_argument(
        "--empty-passphrase",
        action="store_true",
        help="opt in to an empty passphrase (ssh-keygen -N '').",
    )
    parser.add_argument(
        "--ssh-keygen",
        dest="ssh_keygen",
        help="path to an ssh-keygen that supports mldsa44-ed25519",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    if args.empty_passphrase and args.passphrase is not None:
        print("Use either --empty-passphrase or -N, not both.", file=sys.stderr)
        return 2

    ssh_keygen, rejected = find_ssh_keygen(args.ssh_keygen)
    if ssh_keygen is None:
        alternative = None
        if args.ssh_keygen:
            alternative, _ = find_ssh_keygen(None)
        print(
            too_old_message(
                rejected, explicit=bool(args.ssh_keygen), alternative=alternative
            ),
            file=sys.stderr,
        )
        print(file=sys.stderr)
        print_agent_block(None)
        return 1

    out = Path(args.file).expanduser() if args.file else default_key_path()
    if not out.is_absolute():
        out = Path.cwd() / out
    out = out.resolve()
    pub = Path(str(out) + ".pub")

    refuse_git_work_tree(out)

    if out.exists() or pub.exists():
        existing = out if out.exists() else pub
        print(
            f"{existing} already exists. Choose another path with -f. "
            "The existing key was left unchanged.",
            file=sys.stderr,
        )
        return 1

    if args.passphrase is None and not args.empty_passphrase and not sys.stdin.isatty():
        print(
            "No passphrase was given and stdin is not a terminal. "
            "Re-run in a terminal so ssh-keygen can prompt, or pass "
            "--empty-passphrase to opt in to no passphrase.",
            file=sys.stderr,
        )
        return 2

    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)

    cmd = [ssh_keygen, "-t", KEY_TYPE, "-f", str(out), "-q"]
    if args.comment is not None:
        cmd.extend(["-C", args.comment])
    if args.empty_passphrase:
        cmd.extend(["-N", ""])
    elif args.passphrase is not None:
        cmd.extend(["-N", args.passphrase])

    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(
            f"ssh-keygen failed with exit status {result.returncode}. No usable key was created.",
            file=sys.stderr,
        )
        return result.returncode or 1

    if not pub.is_file() or not out.is_file():
        sys.exit("ssh-keygen exited successfully, but the key files were not found.")

    key_type = public_key_type(pub)
    fp = fingerprint(ssh_keygen, pub)
    version = ssh_version_from_keygen(ssh_keygen)

    print(f"OpenSSH: {version}")
    print(f"ssh-keygen: {ssh_keygen}")
    print()
    print(f"Generated a {KEY_TYPE} key.")
    print(f"Public key type: {key_type}")
    print(f"Fingerprint: {fp}")
    print(f"Public key: {pub}")
    print(f"Private key path: {out}")
    print("The private key contents are not printed.")
    print()
    print_agent_block(str(pub))
    return 0


if __name__ == "__main__":
    sys.exit(main())
