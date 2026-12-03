---
name: pq-ssh-keygen
description: >-
  Use when asked to generate a post-quantum SSH user key, or to run
  ssh-keygen -t mldsa44-ed25519.
---
# Post-quantum SSH key generator

Generate a hybrid post-quantum SSH user key with:

```bash
ssh-keygen -t mldsa44-ed25519
```

Or run the wrapper in this skill's folder:

```bash
python3 pq_ssh_keygen.py
python3 pq_ssh_keygen.py -f ~/.ssh/id_mldsa44_ed25519 -C "comment"
```

This needs OpenSSH 10.6 or newer, which enabled the standard algorithm name `ssh-mldsa44-ed25519`. OpenSSH 10.4 and 10.5 used the experimental name `ssh-mldsa44-ed25519@openssh.com`. Do not use that name. Keys from the experimental support must be regenerated.

The wrapper finds an `ssh-keygen` that supports `mldsa44-ed25519`. If the installed OpenSSH is too old, it says so and does not create a key.

## Rules

- Do not commit or paste the private key. Print the public key type, fingerprint, and path to the `.pub` file only.
- Put only the `.pub` line in `authorized_keys`.
- Both the client and the server must support `ssh-mldsa44-ed25519`.
- This key is for signatures and authentication. It is separate from post-quantum key exchange (`mlkem768x25519-sha256`).
- Do not configure `sshd` or change TLS based on this generator.

## Verify

```bash
ssh-keygen -lf ~/.ssh/id_mldsa44_ed25519.pub
```

Pass when the public key type string is `ssh-mldsa44-ed25519` and the fingerprint lists `MLDSA44-ED25519`.

## Agent instructions in the output

The CLI prints a block between `-----BEGIN AGENT INSTRUCTIONS-----` and `-----END AGENT INSTRUCTIONS-----`. That block can be pasted to an AI agent.
