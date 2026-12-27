# Fork workflow

Keep `main` aligned with upstream. The default branch is `lab`, used for daily builds. Push topic branches to the fork and open PRs against **danfbfern/rift → lab**. The owner reviews and squash merges. Keep unrelated changes separate.

- General fixes start from a clean upstream snapshot. Cherry-pick into a Lab integration branch. Keep personal settings in dotfiles and tools in `lab/`.
- Follow the owning subsystem’s conventions. Preserve defaults, reproduce regressions first and test both paths. Include benchmark evidence and rollback steps in the PR.
- Keep this index short. Put durable instructions in the relevant guide, measurements in benchmarks and planned work in the private project.
- Obtain explicit owner approval before any upstream interaction, including fetching, issues and PRs. Keep fork release workflows disabled.

## Tracking

Keep rough ideas private as project drafts. Use fork issues for approved work and assign Bug, Feature, Task, Chore or Spike. Track priority and status on the private board. Link PRs with `Closes #number`. For stacked changes, verify the base and diff after a squash merge.

## Review and maintenance

- Start approved work in an isolated worktree. Open a draft PR after the first meaningful commit. Keep the issue and PR In Progress during iteration.
- Use the repository templates. Include verification and rollback before marking ready. Move both cards to In Review. Return to In Progress if changes are needed.
- After owner merge, verify the local base before any cleanup. Preview retirement of the exact managed topic after at least 24 hours. Never force-remove. Preserve permanent, unmanaged, dirty, locked, active and uncertain trees, including ignored files and unmerged commits. Keep audit findings local.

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
