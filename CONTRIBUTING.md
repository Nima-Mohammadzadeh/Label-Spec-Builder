# How we work on this repo

`main` is the official, working version of the project. **Nobody commits to `main` directly.**
Every change goes: branch -> commits -> pull request (PR) -> review -> merge.

## Where things live
- `proof-library/` is the Proof Library app. Its own guide is `proof-library/README.md`;
  developer notes (layout, tests, releases) are in `proof-library/docs/DEVELOPER.md`.
- `.github/` holds the PR template and `CODEOWNERS` (who must review). You rarely need to touch it.

## One-time setup
```bash
git clone https://github.com/Nima-Mohammadzadeh/Label-Spec-Builder.git
cd Label-Spec-Builder
```

## The everyday loop
```bash
git switch main && git pull                   # 1. start from the latest main
git switch -c feature/short-description       # 2. make your own branch
# ...edit files...
git status                                    # 3. see what changed
git add <files>                               #    choose what goes in the save point
git commit -m "feat: what and why"            #    save it (small, focused commits)
git push -u origin feature/short-description  # 4. upload your branch
```
5. On GitHub, click **Compare & pull request**, fill in the template, and ask for a review.
6. The owner reviews, comments, and merges. If changes are requested, commit them on the same
   branch and push again; the PR updates by itself.
7. After the merge, delete the branch on GitHub, then locally: `git switch main && git pull`.

## Before you open a PR
If you changed Proof Library code, run its tests (the exact command is in
`proof-library/docs/DEVELOPER.md`, under "Running the tests") and say in the PR what you ran.
Do not use `unittest discover` for this project; the guide explains why.

## Rules of thumb
- One branch per task; keep it short-lived (a few days at most).
- Branch names: `feature/...`, `fix/...`, `docs/...`, `chore/...`.
- Small commits with clear messages: `feat:`, `fix:`, `docs:`, `chore:`.
- Run `git pull` on `main` before starting anything new.
- Never commit secrets (`.env`, keys, passwords) or real customer data you shouldn't share.
- Never `git push --force`. If something looks wrong, stop and ask. Almost everything in git can be undone, but not after a force-push.

## If git says there is a conflict
Two people changed the same lines. Don't panic and don't delete anything: stop and ask the owner.
The conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) show both versions, and one person decides what to keep.

## Vocabulary
- **Repository (repo):** the project plus its full history.
- **Commit:** a saved snapshot with a message.
- **Branch:** your own line of work that doesn't affect `main`.
- **Pull request:** a proposal to merge your branch into `main`, where review happens.
- **Merge:** combining a branch into `main`.
- **Clone / push / pull:** download the repo / upload your commits / download others' commits.
