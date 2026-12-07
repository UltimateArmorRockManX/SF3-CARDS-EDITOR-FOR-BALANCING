# Publishing version 0.3

The source commit is prepared locally on `main`. Pushing, tagging, and publishing
remain manual. Keep the existing `v0.1` and `v0.2` tags.

## Check the prepared commit

From the repository root in PowerShell:

```powershell
git status --short
git log -1 --oneline
py -3 tools/release_audit.py
py -3 tools/smoke_release.py
py -3 tools/check_ui_layout.py
```

The working tree should be clean and the checks should pass. The release audit
compares the Git file list with `RELEASE_FILES.json`, including LICENSE.md and
NOTICE. The layout check uses an owned ROM only when supplied with `--rom`.

## Push

Confirm that `origin` points to your repository:

```powershell
git remote -v
git push origin main
```

The configured repository is
`https://github.com/UltimateArmorRockManX/SF3-CARDS-EDITOR-FOR-BALANCING.git`.
If the remote has newer commits, fetch and review them before merging or
rebasing. Do not force-push over someone else's changes.

## Tag

After reviewing the pushed source on GitHub:

```powershell
git tag -a v0.3 -m "SF3 CardStudio 0.3 preview"
git push origin v0.3
```

If `v0.3` already exists, inspect it before proceeding. Do not replace a published
tag. The local source ZIP, when provided, was generated from the prepared commit;
GitHub's tag archive is also suitable.

## Release

On GitHub, choose **Releases > Draft a new release**, select `v0.3`, and set the
title to **SF3 CardStudio 0.3**. Copy RELEASE_NOTES.md into the description and
mark it as a **pre-release**. Review the files before publishing.

Alternatively, with GitHub CLI:

```powershell
gh release create v0.3 --verify-tag --draft --prerelease --title "SF3 CardStudio 0.3" --notes-file RELEASE_NOTES.md
```

GitHub supplies source ZIP and TAR downloads. To create a ZIP yourself after
tagging:

```powershell
New-Item -ItemType Directory -Path RELEASE_OUTPUT -Force
git archive --format=zip --output=RELEASE_OUTPUT/CardStudio-v0.3-source.zip v0.3
Get-FileHash RELEASE_OUTPUT/CardStudio-v0.3-source.zip -Algorithm SHA256
```

Upload only the source archive. Never upload a ZIP of the workspace or attach
ROMs, saves, states, `.tools`, OWNER_ASSETS, READY_*, WORK_L09, EVIDENCE, ANALYSIS,
or FILE_TEST_CHO_BAN_XOA. A BPS patch exported from a private test project is not
part of this source release.

## Local cleanup

Collected originals are under FILE_TEST_CHO_BAN_XOA. You may remove those
collected copies yourself after closing tools. Keep EVIDENCE/SHARED_GENERATED_CONTENT:
active historical paths use that store and retain their original bytes.
