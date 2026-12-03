# pq-ssh-keygen

A small wrapper around this command:

```sh
ssh-keygen -t mldsa44-ed25519
```

That creates a hybrid post-quantum SSH user key (ML-DSA-44 + Ed25519). It needs OpenSSH 10.6 or newer. That is the release that enabled the standard algorithm name `ssh-mldsa44-ed25519`.

## Run the wrapper

```sh
python3 pq_ssh_keygen.py
python3 pq_ssh_keygen.py -f ~/.ssh/id_mldsa44_ed25519 -C "laptop"
```

The default output path is `~/.ssh/id_mldsa44_ed25519`. The wrapper will not write a key into a git working tree. It does not set an empty passphrase unless you pass `--empty-passphrase`.

If `ssh-keygen` on your PATH is older than 10.6, the wrapper looks for a local OpenSSH 10.6 prefix (for example `/workspace/openssh-10.6/bin/ssh-keygen`). If it cannot find a binary that supports `mldsa44-ed25519`, it exits and does not create a key.

You can also run `ssh-keygen` yourself once you have OpenSSH 10.6.

## Agent instructions

The CLI prints a block between `-----BEGIN AGENT INSTRUCTIONS-----` and `-----END AGENT INSTRUCTIONS-----`. You can paste that block to an AI agent. It has the exact command, the version requirement, and what not to do with the private key.

## Private keys

Private keys stay on the machine that generated them. Do not commit or paste the private key. Put only the `.pub` line in `authorized_keys`.

## Limits

This generates a user key. It does not configure `sshd`, install OpenSSH, or change TLS. The key is for signatures and authentication. It is not post-quantum key exchange (`mlkem768x25519-sha256`).

## License

MIT
