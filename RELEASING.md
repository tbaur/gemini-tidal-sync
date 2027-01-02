# Releasing

Releases are fully automated with [release-please](https://github.com/googleapis/release-please). Versions, `CHANGELOG.md`, git tags, and GitHub Releases are derived from commit messages — none are edited or run by hand.

This project is a local CLI (not published to PyPI or npm). A release is the git tag + GitHub Release notes only.

## Flow

1. A branch is created and changes are committed.
2. A PR is opened with a **Conventional Commit title**. The title determines the next version when the PR is squash-merged into `main`:

   | PR title prefix | Example | Version bump |
   |---|---|---|
   | `fix:` | `fix: handle empty Gemini response` | patch (1.1.0 → 1.1.1) |
   | `feat:` | `feat: add /shuffle chat command` | minor (1.1.0 → 1.2.0) |
   | `feat!:` / `fix!:` or a `BREAKING CHANGE:` footer | `feat!: require macOS 15` | major (1.1.0 → 2.0.0) |
   | `chore:`, `docs:`, `refactor:`, `test:`, `ci:` | `docs: fix typo` | no release |

3. The **Tests** workflow runs on the PR. The PR is squash-merged to `main`.
4. **release-please** opens or updates a **Release PR** titled `chore(main): release X.Y.Z`. It bumps the version in `.release-please-manifest.json` / `constants.py` and appends to `CHANGELOG.md`. Multiple code PRs merged before a release are batched into one Release PR.
5. Merging the Release PR triggers `release.yml` again, which:
   - creates the `vX.Y.Z` git tag,
   - publishes a GitHub Release with the changelog notes.

To release, merge the code PR(s), approve the Release PR's checks, then merge the Release PR.

## Approve the Release PR checks

The Release PR is authored by `github-actions[bot]`, because `release.yml` passes `github.token` to release-please. GitHub creates its checks but holds them until a user with write access approves.

**Approve the held runs before merging.** Either click "Approve and run" on the Release PR's Checks tab, or approve them from the CLI:

```bash
sha=$(gh pr view <PR> --json headRefOid --jq .headRefOid)
gh api "repos/tbaur/gemini-tidal-sync/actions/runs?head_sha=$sha" --jq '.workflow_runs[] | select(.conclusion=="action_required" or .status=="action_required") | .id'
gh api -X POST repos/tbaur/gemini-tidal-sync/actions/runs/<RUN_ID>/approve
```

- Approve each run id that the list returns. A Release PR usually has two.
- The approval does not stick. It is needed on every release, and again whenever release-please updates an open Release PR.
- **Merging without approving turns the runs red.** They finalise as `failure` with zero jobs and no logs. That means nobody approved them, not that anything broke.

GitHub's [bot-created pull requests change](https://github.blog/changelog/2026-06-11-bot-created-pull-requests-can-run-workflows-if-approved/) added this approval step. It reached these repos in late August 2026. It applies to same-repo branches, not just forks, and has no repository-level opt-out. The only way to remove the step is to author the Release PR as a different identity, which needs a GitHub App or a PAT. Neither is set up here, and approving each release is cheaper.

## Branch protection

`main` is protected, and the protection stays compatible with this flow:

- **A pull request is required** before merging, with 0 required approvals. The rules apply to administrators too.
- **These checks must pass:** `Tests passed` and `Dependency review`. `Tests passed` is green only when `quick-test`, `lint` and the whole `test` matrix are. Both are tied to GitHub Actions, and a branch has to be up to date with `main` first. When `main` has moved, run `gh pr update-branch <PR>` and wait for the checks again. On the Release PR they stay pending until you approve them (see above), and the merge button stays blocked until they pass. Renaming `Tests passed` or `Dependency review` means updating the protection in the same change, or every PR waits for a check that never reports. If you add a job to `test.yml` that has to pass, add it to the `needs` of `tests-passed`.
- **Squash merges only**, with the PR title as the commit subject and an empty body, because release-please reads that subject. Head branches are deleted after merge.
- **Linear history**, and no force-pushes or deletion of `main`.

### Actions permission (required once)

Under **Settings → Actions → General → Workflow permissions**:

1. **Read repository contents and packages permissions.** Each workflow asks for any extra permissions it needs, and `release.yml` asks for `contents: write` and `pull-requests: write`.
2. **Allow GitHub Actions to create and approve pull requests**

Without (2), release-please can update its branch but cannot open the Release PR (`GitHub Actions is not permitted to create or approve pull requests`).

## Notes

- **PR titles drive releases.** With squash merges, the PR title becomes the commit that release-please reads. `chore:` / `docs:` / `ci:` titles intentionally produce no release.
- **Version source of truth** is `.release-please-manifest.json`. `constants.__version__` is kept in sync via an `x-release-please-version` marker — do not hand-edit either for routine releases.
- Behavior is configured in `release-please-config.json`.

## Manual fallback

Manual tagging bypasses changelog automation and manifest sync. Prefer the Release PR flow. If unavoidable:

```bash
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
gh release create vX.Y.Z --generate-notes
```
