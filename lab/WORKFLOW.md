# Fork workflow

Keep `main` aligned with upstream. The default branch is `lab`, used for daily builds. Push topic branches to the fork and open PRs against **danfbfern/rift → lab**. The owner reviews and squash merges. Keep unrelated changes separate.

- General fixes start from a clean upstream snapshot. Cherry-pick into a Lab integration branch. Keep personal settings in dotfiles and tools in `lab/`.
- Follow the owning subsystem’s conventions. Preserve defaults, reproduce regressions first and test both paths. Include benchmark evidence and rollback steps in the PR.
- Keep this index short. Put durable instructions in the relevant guide, measurements in benchmarks and planned work in the private project.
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

## Tracking

Keep rough ideas private as project drafts. Use fork issues for approved work and assign Bug, Feature, Task, Chore or Spike. Track priority and status on the private board. Link PRs with `Closes #number`. For stacked changes, verify the base and diff after a squash merge.

## Branches and squash titles

Use the issue type for the prefix. Bug maps to `fix`, Feature to `feat`, Task to `task`, Chore to `chore` and Spike to `spike`.

- Branch — `<type>/<issue-number>-<short-kebab-case-description>`, e.g. `spike/21-compare-animation-settings`. Omit the number for approved work without a ticket.
- PR and squash title — `<type>(<area>[/<category>]): <imperative summary>`, e.g. `fix(displays/perf): resize hidden workspaces before reveal`. Use at most two scope levels. Performance is an optional category.
- Put the issue reference in the PR body. Keep GitHub’s PR number suffix on the squash commit.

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
