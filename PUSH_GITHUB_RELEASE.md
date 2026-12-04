# Publishing version 0.2

Run these commands from the repository root. The source commit is prepared
locally; pushing, tagging, and publishing are manual steps.

## Check the prepared commit

```powershell
git status --short
git log -3 --oneline
py -3 tools/release_audit.py
py -3 tools/smoke_release.py
git ls-files
```

The working tree should be clean and both checks should pass. The tracked file
list must match `RELEASE_FILES.json`, including `LICENSE.md` and `NOTICE`.
ROMs, saves, states, `.tools`, `OWNER_ASSETS`, `WORK_L09`, `READY_*`, `EVIDENCE`,
`ANALYSIS`, and `FILE_TEST_CHO_BAN_XOA` must stay outside the release.

When adding source files later, update both the allowlist and `.gitignore`.
Stage specific reviewed paths and run the audit again. Do not force-add ignored
game or research assets.

## Push the source

The existing repository uses `origin`. Confirm its address before pushing:

```powershell
git remote -v
git push origin main
```

No force push is needed. If Git reports newer remote commits, fetch and review
them before merging or rebasing; do not overwrite the remote branch.

## Tag version 0.2

After checking the pushed files on GitHub, create the new tag:

```powershell
git tag -a v0.2 -m "SF3 CardStudio 0.2 preview"
git push origin v0.2
```

Keep any existing 0.1 tag. If `v0.2` already exists, inspect it before taking any
action; do not replace a published tag without reviewing the release history.

## Create the GitHub release

On GitHub, open **Releases > Draft a new release**, select `v0.2`, and use
**SF3 CardStudio 0.2** as the title. Copy `RELEASE_NOTES.md` into the description
and mark it as a **pre-release**. Review the page, then publish it.

With GitHub CLI, the equivalent draft command is:

```powershell
gh release create v0.2 --verify-tag --draft --prerelease --title "SF3 CardStudio 0.2" --notes-file RELEASE_NOTES.md
```

GitHub provides source ZIP and TAR downloads for the tag. Those are enough for
this source release. If you need your own ZIP, create it from the audited commit:

```powershell
New-Item -ItemType Directory -Path RELEASE_OUTPUT -Force
git archive --format=zip --output=RELEASE_OUTPUT/CardStudio-v0.2-source.zip v0.2
Get-FileHash RELEASE_OUTPUT/CardStudio-v0.2-source.zip -Algorithm SHA256
```

`git archive` includes tracked files only. Do not attach a ZIP of the workspace,
ROM patches made from a private test project, or research folders.
