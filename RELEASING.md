# Releasing the labs

A release is a tag `vMAJOR.MINOR.PATCH` on `main`. It names one version of
the lab material (labs, platform, tools, docs) together with the exact tool
versions it was checked with, so an attendee who checks out the tag gets a
bench that builds and passes.

## What a version means

The version is of the lab material, not of pssc or any tool.

| Bump | When | Examples |
|---|---|---|
| MAJOR | An attendee's finished work from the previous version no longer fits: labs renumbered, added or removed in the middle, a lab's starting point or expected answer changed, the bench's interface (`dfm run labNN.tests`, task names, file layout under `labs/NN-x/`) changed | Lab 7 split into two labs; `platform/` reorganised |
| MINOR | New material that leaves existing labs as they were: a lab added at the end, a new exercise or "going further" section, a tool upgrade that needs lab changes | Lab 15 added; pssc 0.7 adopted |
| PATCH | Fixes only: typos, docs, a broken test, a tool upgrade with no lab change | A wrong register offset in a lab page |

Before 1.0.0 there were no releases; `v1.0.0` is the first.

## What a release pins

On the release commit, everything the `use` dep-set fetches is pinned
exactly, so the tag rebuilds the same bench later:

- **pssc and the zuspec / pssparser / dv-solve packages** (PyPI): `ivpm.yaml`
  dep-set `tools` says `version: ">=0.5.0"` for pssc on `main`. On the release
  commit it becomes `"==<version>"`, and the zuspec-*, pssparser and dv-solve
  versions pssc pulled in are listed in the release notes (pssc's own
  dependency floors decide them; see `uv pip list -p packages/python/bin/python`).
- **dv-flow-\* packages, the DUT and the VIP** (git): on `main` they follow
  the default branch. On the release commit each gets `commit: <sha>` (the
  `commit_resolved` in `packages/package-lock.json` after a green CI run).
- **Verilator and UVM**: both come from the edapack `verilator` package (UVM
  is `packages/verilator/share/uvm`). The resolved build is in
  `packages/package-lock.json` (`verilator.version_resolved`); record it in the
  release notes.
- **Other PyPI tools** (peakrdl-pss, peakrdl-uvm, pssfmt, the pyhdl-if build
  helpers): `==<installed version>` on the release commit.
- **The docs site**: `docs/requirements.txt` is already exact (`==`).

After the tag, `main` may go back to the open ranges: pins live on the tag.

## How to cut a release

1. On a branch `release/vX.Y.Z` from `main`:
   - pin the versions above in `ivpm.yaml`;
   - set the version in `docs/conf.py` (`release`) and `README.md`;
   - add a section for the version to `CHANGES.md` (what changed for an
     attendee, and the pinned tool versions).
2. Rebuild from the pins in a clean workspace (`ivpm update` in a fresh
   clone) and run the checks: `bash ci/run.sh`.
3. Push the branch to Forgejo (origin) and wait for CI there; push it to
   GitHub and wait for CI there. Both must be green.
4. Fast-forward `main` to the branch and push `main` to both forges.
5. Tag and push the tag to both:

   ```sh
   git tag -a vX.Y.Z -m "pss-registers-up vX.Y.Z"
   git push origin vX.Y.Z
   git push https://github.com/hands-on-pss/pss-registers-up.git vX.Y.Z
   ```

6. Pushing the tag to GitHub makes the GitHub release
   (`.github/workflows/release.yml`), with the `CHANGES.md` section as its
   notes. It first checks that the tag is on `main`, that `docs/conf.py`
   `release` equals the tag's version and that `CHANGES.md` has a
   `## X.Y.Z` section; if a check fails, fix it, move the tag and push again.
   Watch it with `gh run list -R hands-on-pss/pss-registers-up -w Release -L 1`.
7. Check the docs site shows the new version.
