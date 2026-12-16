# How we work on this repo

`main` is the official, working version of the project. **Nobody commits to `main` directly.**
All changes go: branch -> commits -> pull request (PR) -> review -> merge.

## One-time setup
```bash
git clone https://github.com/nima-mohammadzadeh/label-spec-builder.git
cd label-spec-builder
```

## The everyday loop
```bash
git switch main && git pull                 # 1. start from the latest main
git switch -c feature/short-description     # 2. make your own branch
# ...edit files...
git status                                  # 3. see what changed
git add <files>                             #    choose what goes in the save point
git commit -m "feat: what and why"          #    save it (small, focused commits)
git push -u origin feature/short-description  # 4. upload your branch
```
5. On GitHub, click **Compare & pull request**, fill in the template, and ask for a review.
6. The owner reviews, comments, and merges. Then delete the branch and `git switch main && git pull`.

## Rules of thumb
- One branch per task; keep it short-lived (a few days at most).
- Small commits with clear messages: `feat:`, `fix:`, `docs:`, `chore:`.
- `git pull` on `main` before starting anything new.
- Never commit secrets (`.env`, keys, passwords).
- If something looks wrong, stop and ask. Almost everything in git can be undone, but not if you force-push.

## Vocabulary
- **Repository (repo):** the project plus its full history.
- **Commit:** a saved snapshot with a message.
- **Branch:** your own line of work that doesn't affect `main`.
- **Pull request:** a proposal to merge your branch into `main`, where review happens.
- **Merge:** combining a branch into `main`.
- **Clone / push / pull:** download the repo / upload your commits / download others' commits.
