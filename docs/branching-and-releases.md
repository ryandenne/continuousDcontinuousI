# Branching and releases

## Branches

| Branch | Holds | Protected |
|---|---|---|
| `main` | What has been released to production | Yes |
| `test` | What is in the test environment | No |
| `dev` | The latest integrated work, including things not yet released | No |
| `feature/...` | One change in progress, cut from `dev` | No |
| `hotfix/...` | An urgent fix to production, cut from **`main`** | No |

`dev` is usually ahead of `main`. That gap is unreleased work, and it is normal.

## Day-to-day work

1. `git switch dev`, `git pull`, `git switch -c feature/your-change`
2. Make the change and run `pytest`.
3. Read `git diff`. After committing, `git show --stat HEAD` should list only the
   files you meant to change.
4. Push the branch and open a pull request into `dev`.
5. The `tests` check must pass. Merge with a **merge commit**, then delete the
   branch.
6. `git switch dev`, `git pull`, `git fetch --prune`, `git branch -d feature/your-change`

### Why merge commits, not squash

A squash merge makes a brand-new commit that Git does not connect to the
original ones. Later merges of the same work then conflict, and branches look
diverged when they are not. A merge commit keeps the history connected, which the
automatic back-merge depends on.

## Releasing

Promote by pull request: `dev` to `test`, then `test` to `main`. A push to
`main` starts the release pipeline (`.github/workflows/pipeline.yml`):

```
build  ->  deploy-dev  ->  deploy-test  ->  deploy-prod  ->  back-merge
(pytest)   (placeholder)   (placeholder)    (needs approval)  (dev and test)
```

- **build** installs the requirements and runs the tests.
- **deploy-dev, deploy-test, deploy-prod** are placeholders that print a message.
  A real deployment would replace them.
- **deploy-prod** uses the `prod` environment, which requires a named reviewer
  to approve before it runs. Nothing reaches production without that manual step.
  A reviewer can also **reject**, which stops the run.
- **back-merge** runs only after prod succeeds. See below.

## Hotfixes

A hotfix fixes production now, without releasing anything else.

1. Branch from `main`, not `dev`, and name it `hotfix/short-description`:
   ```
   git switch main
   git pull
   git switch -c hotfix/short-description
   ```
2. Make the smallest possible fix. Stage files one at a time and check the
   staged list before committing.
3. Open a pull request into `main`.
4. Two checks must pass: `tests`, and the hotfix guard.
5. Merge with a merge commit. The release pipeline runs. Approve `prod`.
6. The back-merge brings the fix into `test` and `dev` automatically.
7. If the back-merge opened a pull request for `dev`, review it and merge it with
   a merge commit.

### If you branched from `dev` by mistake

The hotfix guard fails and lists the unreleased commits. Do not try to untangle
that branch. Start again from `main` and cherry-pick only the fix:

```
git log --oneline -n 1 your-wrong-branch     # copy the hash of the fix commit
git switch main
git pull
git switch -c hotfix/short-description
git cherry-pick the-hash-you-copied
```

Type the real hash, with no angle brackets. A cherry-pick makes a new commit with
a new hash. If `dev` changed the same lines it can conflict, which is why
branching from `main` in the first place is so much easier.

## The hotfix guard

`.github/workflows/hotfix-guard.yml` runs on pull requests into `main` whose
branch name starts with `hotfix/`. It fails if the pull request contains any
commit that is on `dev` but not on `main`, which means the branch was cut from
`dev`.

How it decides: it lists the commits the pull request would add to `main`
(`git rev-list HEAD ^origin/main`), lists the commits on `dev` that are not on
`main` (`git rev-list origin/dev ^origin/main`), and fails if the two lists share
a commit. When it fails it names the commits and says how to fix it.

Limits:

- It relies on the `hotfix/` name. A hotfix named something else is not checked.
- It only checks pull requests into `main`.
- It catches branching from `dev`. A cherry-pick of dev work creates new commits
  with new hashes, which it does not flag.
- When the branch name does not match, the job is skipped, and GitHub counts a
  skipped required check as passing. Feature and release pull requests are
  unaffected.

## The back-merge

After a production deploy, `dev` and `test` must receive what `main` now has.
The `back-merge` job does this for each of them:

- If the branch is strictly behind `main`, it **fast-forwards** it. No new commit
  is made.
- If the branch has commits `main` lacks, which is normal for `dev`, it **opens a
  pull request** from `main` into that branch, for a person to review and merge
  with a merge commit.
- If the branch is already level, nothing happens.

The job needs the repository setting **Settings, Actions, General, Workflow
permissions, Allow GitHub Actions to create and approve pull requests**. It always
syncs the current `main`. If two runs start close together, the second finds
nothing to do or fails on a duplicate pull request. Neither does harm.

`dev` and `test` are not protected, because the fast-forward is a direct push. If
they are protected later, that push must be allowed or the back-merge changed to
use pull requests.

### Check a back-merge before it happens

Git can rehearse a merge without changing anything:

```
git fetch
git merge-tree --write-tree origin/dev HEAD
```

A single hash means the merge would be clean. `CONFLICT` lines name the files that
would clash. Even identical changes conflict if they differ by one trailing
newline, so the two branches should change shared files the same way.

## Protections on `main`

- Changes only by pull request. Direct pushes are rejected.
- Required checks: `tests` and the hotfix guard.
- No force pushes and no deletion.
- No bypass, and zero required approvals, so a one-person repository is not
  blocked by its own rule. A team would require reviewers.

## Azure DevOps equivalents

Verify these against your team's actual setup. They were not tested here, because
this practice repository is on GitHub.

| Here (GitHub) | Azure DevOps |
|---|---|
| Branches in a GitHub repository | Branches in Azure Repos Git |
| Ruleset on `main`: pull request required, no force push, no deletion | Branch policies on `main` and branch permissions |
| Required check `tests` on pull requests | Build validation policy that runs a pipeline |
| `ci.yml` with `on: pull_request` | A pipeline run by build validation. For Azure Repos Git, pull request validation is configured in the branch policy, not in the YAML |
| `pipeline.yml` with `on: push` to `main` | A YAML pipeline with `trigger:` on `main` |
| Jobs and `needs:` | Stages and `dependsOn:` |
| Environment `prod` with a required reviewer | An environment with an Approvals and checks entry |
| `GITHUB_TOKEN` | The pipeline's build service identity (`System.AccessToken`), which needs permission to push and to create pull requests |
| Hotfix guard | A script step in the build validation pipeline, using the source branch name and `git rev-list`. Needs a full checkout (`fetchDepth: 0`) |
| Back-merge job | A pipeline script that fast-forwards or creates a pull request with `az repos pr create` or the REST API |

## What went wrong along the way, and the guardrail

These happened while building this repository. They are included because they are
the realistic failures.

| What happened | Guardrail |
|---|---|
| The CI test step ran `python -v`, which runs no tests, so the required check passed on every pull request without testing anything | Open the log of a check and confirm it shows the tests ran (`collected N items`). A check you have not seen fail is not yet trustworthy. Break something on purpose and watch it fail. |
| A hotfix cut from `main` committed a database file, because `main` did not have the `*.db` ignore rule that only `dev` had | Stage files one at a time. Never click commit with nothing staged and accept "stage all". Check `git show --stat HEAD` after every commit. |
| A commit message said it ran pytest, but the commit contained a different file | The message is not the contents. `git show --stat` shows the contents. |
| A hotfix could be branched from `dev` by mistake | The hotfix guard. |
| Two nearly identical `.gitignore` edits would have conflicted in the back-merge | Rehearse with `git merge-tree --write-tree` before shipping. |
| A rejected prod deployment can be left waiting while a corrected one is merged | Reject the bad run so its back-merge cannot run. |

A committed file stays in Git history, because `main` cannot be rewritten. On a
public repository, treat anything committed as published. Remove it with a new
commit, and only rewrite history for something genuinely secret, and then also
change the secret.