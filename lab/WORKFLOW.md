# Fork workflow

Keep `main` aligned with upstream. The default branch is `lab`, used for daily builds. Push topic branches to the fork and open PRs against **danfbfern/rift → lab**.

For tracking, branches, PRs and squash titles, follow [Stridev’s shared workflow](https://github.com/danfbfern/stridev/blob/main/CONTRIBUTING.md#shared-workflow) or the same section in the owner’s local Stridev checkout. The fork restrictions below take precedence.

- General fixes start from a clean upstream snapshot. Cherry-pick into a Lab integration branch. Keep personal settings in dotfiles and tools in `lab/`.
- Include benchmark evidence and rollback steps in the PR.
- Obtain explicit owner approval before any upstream interaction, including fetching, issues and PRs. Keep fork release workflows disabled.

## Local checks

Run `make` from the repository root to list targets. On macOS, install the Xcode command line tools and use rustup to provide stable Rust with Clippy. Formatting follows the nightly rustfmt configuration used by Rust CI.

| Command | Effect |
| --- | --- |
| `make build` | Build the debug Rift binary with the locked dependencies. |
| `make test` | Run the library suite through `./rift-lab test`. |
| `make lint` | Run stable Clippy across all targets and report warnings. |
| `make check` | Run build, lint and test. No install or window manager switch. |
| `make format-check` | Check workspace formatting without writing files. |
| `make format` | Rewrite workspace formatting. Review the diff before staging. |

Use `rustup component add clippy --toolchain stable` and `rustup toolchain install nightly --profile minimal --component rustfmt` if needed. Nightly formatting stays separate from the stable checks. Use `./rift-lab validate` explicitly to check a local configuration.

## Updates

Enable rerere locally, review reused resolutions, and test upgrades on a disposable branch. Keep the upstream push URL disabled.

```sh
git config rerere.enabled true
git config rerere.autoupdate false
git config remote.pushDefault origin
git remote set-url --push upstream DISABLED
./rift-lab merge-check TAG
./rift-lab test
./rift-lab validate
```

With approval, `./rift-lab prepare-pr TOPIC COMMIT` fetches upstream main and cherry-picks into a separate worktree. Review the diff for Lab dependencies before proposing it. Historical benchmark revisions remain under `refs/backups/before-squash/lab`.
