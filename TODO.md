[//]: # ( ---------------------------------------------------------------------- )
[//]: # (+ Authors: 	Ran# <ran.hash@proton.me> )
[//]: # (+ Created: 	2026/11/11 17:31:20.784664 )
[//]: # (+ Revised: 	2026/11/24 13:36:07.453675 )
[//]: # ( ---------------------------------------------------------------------- )

# TODO

The planned work. Each item is self-contained: reading it alone is enough to
implement it fully, without asking anything. Work top to bottom unless an item
says otherwise. Ideas not planned yet live in `BACKLOG.md`.

| To do | Backlog |
|:-----:|:-------:|
| **19** | **0** |

Next item number: 27

## Index

- [7. Encrypt the release signing key with GPG and shred the plain key files](#7-encrypt-the-release-signing-key-with-gpg-and-shred-the-plain-key-files)
- [9. Give every window a light look beside the dark one](#9-give-every-window-a-light-look-beside-the-dark-one)
- [10. Add the opt-in `desktop_real` real-input test group](#10-add-the-opt-in-desktop_real-real-input-test-group)
- [11. Mark regression and snapshot tests and cover the untested lines](#11-mark-regression-and-snapshot-tests-and-cover-the-untested-lines)
- [12. Turn on the clean-code lint limits with a shrinking list of known offenders](#12-turn-on-the-clean-code-lint-limits-with-a-shrinking-list-of-known-offenders)
- [13. Move the code into the approved Python + PyQt skeleton](#13-move-the-code-into-the-approved-python--pyqt-skeleton)
- [14. Split `app.main` into start-up steps](#14-split-appmain-into-start-up-steps)
- [15. Split `toolbar.py` by part of the toolbar](#15-split-toolbarpy-by-part-of-the-toolbar)
- [16. Move each language's translations into its own module](#16-move-each-languages-translations-into-its-own-module)
- [17. Split `settings.py` into the settings store and the Settings window](#17-split-settingspy-into-the-settings-store-and-the-settings-window)
- [18. Split `licence/client.py` into the licence and its background checks](#18-split-licenceclientpy-into-the-licence-and-its-background-checks)
- [19. Break the long window-building methods into named sections](#19-break-the-long-window-building-methods-into-named-sections)
- [20. Replace boolean flag parameters and long parameter lists](#20-replace-boolean-flag-parameters-and-long-parameter-lists)
- [21. Split the test files over 500 lines](#21-split-the-test-files-over-500-lines)
- [22. Bring `pyproject.toml` up to the project scaffold](#22-bring-pyprojecttoml-up-to-the-project-scaffold)
- [23. Move logging setup into its own module with a level variable and an isolated logger tree](#23-move-logging-setup-into-its-own-module-with-a-level-variable-and-an-isolated-logger-tree)
- [24. Serve the landing page from `public/` instead of `docs/`](#24-serve-the-landing-page-from-public-instead-of-docs)
- [25. Drop trailing full stops from the unreleased changelog entries](#25-drop-trailing-full-stops-from-the-unreleased-changelog-entries)
- [26. Finish the standards audit: a verdict for every rule](#26-finish-the-standards-audit-a-verdict-for-every-rule)

## Adding an item

- Write for someone who has never seen the conversation: what happens today,
  what should happen instead, and why each non-obvious decision was made.
- Be concrete: real file paths, names, sizes, colours, keys. No open "maybe";
  if the implementer must choose, say how to choose and how to check.
- Use the template below. Implementation is a numbered list of steps in the
  order to do them; Done when is a checklist.
- Number it with "Next item number" above, then increase that number.
- File order is priority: the first item is the next one to do.
- Numbers ascend in file order. Deleting leaves a gap; when adding at the top
  or moving an item breaks the order, renumber every item in file order (from
  the lowest number in use) and update every reference to them.
- Keep the Index in file order: one `- [<n>. title](#anchor)` line per item;
  update it whenever an item is added, retitled, moved or deleted.
- Screenshots go in `docs/todo/<n>-<slug>.png`, linked from the item.
- Split anything bigger than one sitting into items that ship alone.

## Implementing an item

1. Read the whole item and every file it names; check `git status` first.
2. If the code has drifted from the item, adapt and note it; if the item
   contradicts a newer decision, ask before building.
3. Do the Implementation steps in order.
4. Write the listed tests, plus any others the change needs.
5. Lint, format, update file headers and run the full test suite until clean.
6. For visible changes, run the app and check it in the states the item names.
7. Update the listed docs; write the changelog line when committing.
8. Tick every Done when line, with evidence.
9. Delete the item, its Index line and its screenshots; add follow-up work as
   new items (here if it's planned, in `BACKLOG.md` if not).

## Template

```markdown
## <n>. <short imperative title>

**Why:** what happens today and what is wrong with it.
**Goal:** the result, as the user will see it.

### Behaviour
- One bullet per case, edge cases included.

### Out of scope
- What this item deliberately doesn't change.

### Implementation
1. `<path>`: what changes and why.

### Tests
- `<test file>`: each case and what it proves.

### Docs
- `<doc file>`: what to change. Changelog: "<line>".

### Done when
- [ ] Checkable result.
```

---

## 7. Encrypt the release signing key with GPG and shred the plain key files

**Why:** On 2026-11-21 Vitralis got its own release keys (made with `uv run vitralis-sign keygen`), whose public
halves are `RELEASE_KEYS` in `src/vitralis/updates/signature/__init__.py` and in the README (signing key
`RWTznxbop…`, backup `RWQdjNah…`). Their secrets are still plain files, four of them:
`~/.release-keys/vitralis-release-signing.key`, `~/.release-keys/vitralis-release-backup.key`, and copies of both
that the user asked for in their `Desktop\claudeshareme` folder. The custody rule (global memory
`feedback_in_app_updater.md`) allows no plain secret that stays around: the signing key lives GPG-encrypted in
`~/.release-keys` so releases can be signed unattended, and the backup lives only in the user's KeePass, apart
from the signing key, so one loss or theft never takes both. Nothing has been signed with these keys yet.

**Goal:** `~/.release-keys/vitralis-release-signing.key.gpg` exists and decrypts without a prompt to exactly the
signing key; both secrets are in KeePass; no plain copy of either key is left anywhere.

**Behaviour:**
- Nothing is deleted until the user has said both keys are saved in KeePass (on 2026-11-21 they answered "Not
  yet"). Ask with AskUserQuestion first; on any answer but yes, stop and leave every file as it is.
- A key file whose public half isn't the matching `RELEASE_KEYS` entry stops the whole item: say so and delete
  nothing (the files would then not be the published keys).
- A decrypt that isn't byte-identical, or that prompts, stops the item before any shred: delete the `.gpg`, keep
  the plain files, report the error.
- No step ever prints a secret key: compare by BLAKE3 hash or by public key only.
- `~/.release-keys` also holds another project's key files: never read them, touch them or name them in output.
- The other files in the `Desktop\claudeshareme` folder stay untouched.

**Out of scope:** signing a release (the release steps in `docs/development.md`); rotating the keys.

**Implementation** (all from Git Bash, never PowerShell, which re-encodes piped text):
1. Ask the user with AskUserQuestion whether both keys are saved in KeePass; stop unless the answer is yes.
2. Check each of the four files' public half with `uv run vitralis-sign public <file>`: the two signing-key files
   must print `RELEASE_KEYS[0]`, the two backup files `RELEASE_KEYS[1]`. Check the two copies are byte-identical
   to the originals by comparing their `b3sum` hashes.
3. Encrypt the signing key to the fingerprint on the `GPG` line of `CONTRIBUTORS`
   (`AA4C66BE276AA0D8D95F003D11705FC643951387`):
   `gpg --batch -e -r AA4C66BE276AA0D8D95F003D11705FC643951387 -o ~/.release-keys/vitralis-release-signing.key.gpg ~/.release-keys/vitralis-release-signing.key`.
4. Check the decrypt is byte-identical without writing it to disk, with both GnuPG installs (Git Bash's
   `/usr/bin/gpg` and Gpg4win's `/c/Program Files (x86)/GnuPG/bin/gpg.exe`):
   `gpg --batch -q --pinentry-mode error -d ~/.release-keys/vitralis-release-signing.key.gpg | b3sum` must give
   the same hash as `b3sum ~/.release-keys/vitralis-release-signing.key`. A prompt or an error from either install
   means its agent can't decrypt unattended: report it and stop before step 5.
5. Shred the four plain files with `shred -u -z -n 3 <file>` (never `rm`, `del` or the Recycle Bin), then check
   with `ls` that each one is gone.
6. Prove the signing pipe end to end on a scratch file:
   `gpg --batch -q --pinentry-mode error -d ~/.release-keys/vitralis-release-signing.key.gpg | uv run vitralis-sign sign - <scratch file>`,
   then `uv run vitralis-sign verify <scratch file>` with `VITRALIS_UPDATE_KEY` unset (so it checks against
   `RELEASE_KEYS`). Delete the scratch file and its `.minisig`.
7. Update the project memory `reference_release_signing.md`: the `.gpg` path, that it must never be deleted, that
   the backup lives only in KeePass; drop the "not yet saved" state and update its line in the project
   `MEMORY.md`.

**Tests:** No code changes. Steps 2, 4 and 6 are the checks; `tests/updates/test_signature.py` (README keys equal
the app's) and `tests/test_sign.py` already cover the tool.

**Docs:** None: `docs/development.md` already describes this custody. No changelog line, since nothing users see
changes.

**Done when:**
- [ ] The user confirmed both keys are in KeePass.
- [ ] All four files showed the expected public key, and the copies matched the originals by hash.
- [ ] `~/.release-keys/vitralis-release-signing.key.gpg` exists, and both GnuPG installs decrypt it without a
      prompt to the same BLAKE3 hash as the plain signing key.
- [ ] The four plain key files were shredded and `ls` shows none of them.
- [ ] A scratch file signed through the GPG pipe passes `vitralis-sign verify`.
- [ ] The project memory records the `.gpg` location.

## 9. Give every window a light look beside the dark one

**Why:** `~/.claude/memory/feedback_ui_light_and_dark.md`: every screen has a light and a dark version, following
the OS until the user picks a theme. Vitralis's windows (toolbar, Settings, About, Snapshots, colour picker, licence
window, tray menu) are dark only: `src/vitralis/styles.py` and `widgets.py` hard-code the dark panel, and `icons.py`
always picks `breren-logo-dark.svg`. On 2026-11-23 the user confirmed this is a gap, not an exception.
**Goal:** with Windows set to light apps, Vitralis's windows are light; with dark apps, dark. Settings has a
**Theme** choice (System, Light, Dark), saved between runs.

### Behaviour
- Default **System**: read `HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize\AppsUseLightTheme`
  (1 = light) at start, and again when Qt reports a colour-scheme change (`QStyleHints.colorSchemeChanged`).
- A choice other than System is saved in `settings.json` and wins over the OS; System is never saved as a pick.
- Every text keeps at least 4.5:1 contrast on its background in both looks; disabled buttons stay visibly dimmed.
- About shows the Breren logo in its light colours in the light look (Qt ignores the SVG's media query) and
  `breren-logo-dark.svg` in the dark one.
- The drawing on the overlay doesn't change with the theme.

### Out of scope
- New colours for the drawing palette. The landing page (it already has its own toggle).

### Implementation
1. `src/vitralis/styles.py`: turn the colours into two palettes of named roles (background, panel, text, muted text,
   accent, danger, disabled) and build each style sheet from the active palette.
2. A theme module (`src/vitralis/theme.py`): the active scheme, the OS reading, the saved choice, and a signal open
   windows listen to so they restyle at once.
3. `widgets.py`, `toolbar.py`, `settings.py`, `about.py`, `snapshots.py`, `color_picker.py`, `licence/window.py`,
   `tray.py`: take colours from the palette, never literals.
4. `icons.py` and `media/logo/`: `breren-logo-light.svg`, the original's shapes unchanged with only its light colours
   (`#33302e`, `#4a4542`, `#635d59`, `#6b4423`, from `feedback_about_section.md`), chosen per scheme.
5. Settings: a **Theme** row (System, Light, Dark), translated in every language of `translations.py`.

### Tests
- Unit: OS reading (1, 0, value missing), saved choice over the OS, System never saved.
- Rendered (`tests/rendered`): every window in both schemes, set explicitly; each asserts the scheme's background
  colour and text contrast of at least 4.5:1. New baselines for the light look, each opened and checked before approval.
- The i18n test covers the new strings.

### Docs
- `docs/user-guide.md` (Settings › Theme). Changelog: "Added a light look that follows Windows' app mode, and a
  Theme choice in Settings".

### Done when
- [ ] Every window has both looks and follows the OS by default.
- [ ] The Theme choice is saved and restored.
- [ ] Rendered tests cover both schemes for every window; baselines reviewed.

## 10. Add the opt-in `desktop_real` real-input test group

**Why:** `~/.claude/memory/feedback_ui_tests_no_input_hijack.md`: every app with a UI has a `desktop_real` group
that uses the real mouse and keyboard for what posted messages can't prove. Vitralis has `desktop` (rendered, hidden
window) but no `desktop_real` marker or tests.
**Goal:** `uv run pytest -m desktop_real` runs a short group that drives the real cursor and keys; it never runs by
default and must pass before a version bump.

### Behaviour
- One test per gesture where Windows or Qt reads real input: dragging a panel by its body and the place being
  remembered, the global `F8` hotkey (the `keyboard` hook only sees real key events), drawing a stroke with the real
  mouse, the tray icon's click and menu, the first click on an unfocused toolbar.
- Each test restores the cursor position and clipboard in teardown; the window is shown (not cloaked) for this group.
- Before starting, the run prints that it takes over the mouse and keyboard.

### Out of scope
- Anything posted messages already prove (stays in `desktop`).

### Implementation
1. `pyproject.toml`: register the `desktop_real` marker and add it to the deselection in `addopts`.
2. `tests/rendered/real_input.py`: `SendInput` / `SetCursorPos` helpers through `ctypes`, saving and restoring the
   cursor and clipboard.
3. `tests/rendered/test_real_input.py`: the gestures above, each with a docstring saying why a posted message can't
   prove it.

### Tests
- The group itself; run it once and note the result.

### Docs
- `docs/development.md` next to the test commands: what the group does and that it takes over input. Changelog: none.

### Done when
- [ ] `-m desktop_real` runs and passes; the default run doesn't include it.
- [ ] Cursor and clipboard are as before after the run.

## 11. Mark regression and snapshot tests and cover the untested lines

**Why:** `~/.claude/memory/feedback_tests.md` lists `regression` and `snapshot` markers and wants every line and
branch covered, except `if __name__ == "__main__":` guards. Vitralis has neither marker (regression guards are only
comments, e.g. `tests/licence/test_rules.py:220`), and on 2026-11-23 coverage was 97.08 % with gaps: `hotkeys.py`
59 % (lines 48-59, 140-161, 175-186), `version.py` 67 % (29-35), `build.py` 77 % (`main`), `installed.py` 93 %,
`licence/window.py` 92 %, `app.py` 96 %, `toolbar.py` 96 %.
**Goal:** both markers exist and tag their tests; every line and branch is covered or deleted; `fail_under` is
raised to the new whole-number total.

### Behaviour
- Every test whose docstring or comment says "Regression guard" carries `@pytest.mark.regression`.
- The rendered whole-window baseline comparisons carry `@pytest.mark.snapshot`.

### Out of scope
- New test types (item 10 adds `desktop_real`).

### Implementation
1. `pyproject.toml`: register `regression` and `snapshot`.
2. Grep `Regression guard` in `tests/` and mark each; mark the baseline tests in `tests/rendered/test_rendered.py`.
3. `uv run pytest --cov --cov-report=term-missing`; for each missing line write a test, or delete the code if
   nothing calls it (grep first). `hotkeys.py`: fake the `keyboard` module. `version.py`: no `_version.py` and no
   metadata. `build.py`: `main` with `run_step`, `png_to_ico` and `build_exe` monkeypatched.
4. Raise `fail_under` in `[tool.coverage.report]` to the new total.

### Tests
- The new tests above.

### Docs
- `docs/development.md` test commands list the markers. Changelog: none.

### Done when
- [ ] Both markers registered and used.
- [ ] `term-missing` shows only allowed gaps; `fail_under` raised.

## 12. Turn on the clean-code lint limits with a shrinking list of known offenders

**Why:** `~/.claude/memory/feedback_clean_code.md` and `reference_lint_configs.md` fix the limits (functions 40
code lines, complexity 10, nesting 3, parameters 4, no boolean flag parameters, files 500 lines) and want the linter
to enforce them. Vitralis's ruff config selects only `E, F, I, B, UP, SIM`, without `preview = true`. On 2026-11-23
the extra rules found in `src/`: 3 `C901`, 18 `PLR0915`, 10 `PLR0913`, 23 `PLR0917`, 8 `PLR1702`, 2 `PLR0911`,
1 `PLR0912` and 68 `FBT`.
**Goal:** `uv run ruff check` and CI enforce the limits; every current offender is listed in one place, and items
14-21 empty that list.

### Behaviour
- New code that breaks a limit fails `ruff check` and CI.
- Each known offender is a `per-file-ignores` entry with a comment naming the item that removes it.

### Out of scope
- Fixing the offenders (items 14-21).

### Implementation
1. `pyproject.toml` `[tool.ruff]`: `preview = true`; add `C901`, `PLR0911`-`PLR0917`, `PLR1702`, `FBT`, `RUF100`,
   `PGH004` to `select`; `[tool.ruff.lint.mccabe] max-complexity = 10`; `[tool.ruff.lint.pylint]` with
   `max-args = 4`, `max-positional-args = 3`, `max-statements = 25`, `max-branches = 10`, `max-nested-blocks = 3`,
   `max-locals = 10`.
2. Run it; add each offending file's codes to `per-file-ignores`, each with `# item <n>`.
3. File size: add `pylint --disable=all --enable=C0302 --max-module-lines=500 src tests` to
   `.github/workflows/ci.yml`, with the files over 500 lines listed as known until items 15-18 and 21 split them.
4. A CI step failing on a `# noqa: CODE` without a reason (grep `# noqa: [A-Z0-9, ]+$`).

### Tests
- CI runs the new checks; `ruff check` is clean with the list in place.

### Docs
- `docs/development.md`: the limits and where the known list lives. Changelog: none.

### Done when
- [ ] The rules are on; the known list is the only exception; CI runs both checks.

## 13. Move the code into the approved Python + PyQt skeleton

**Why:** `~/.claude/memory/feedback_source_organization.md` has an approved skeleton for Python + PyQt since 2026-11-24
(one distribution, `src/<app>/{app,model,ui,platform,tools}`, boundaries checked by `import-linter`). Vitralis is a flat
`src/vitralis/` with two sub-packages (`licence`, `updates`) that each mix model, UI and platform code. Do this before
items 14-21, so each split lands in its final place, and before item 9 (the theme).
**Goal:** every module sits in its layer, `lint-imports` passes in CI and in a test, and nothing users see changes.

### Behaviour
- The app, the exe, `vitralis-sign` and `vitralis-asset-name` behave exactly as before; rendered baselines unchanged.
- `src/vitralis/media/` stays where it is (README images and the build use those paths), and so do the generated
  `_version.py` and `_release.py` (`.gitignore` names them).
- Files are moved with `git mv`, so their history follows.

### Out of scope
- Splitting files or functions (items 14-21), except where a module mixes layers (step 3).

### Implementation
1. Add `import-linter` to the dev group. Contracts in `pyproject.toml`: layers `app > ui > model > platform`; `model`
   and `platform` never import `PyQt6.QtWidgets`; `tools` imports only `model`; nothing imports `tools`.
2. Move each module (tests move to mirror it):
   - `app/`: `app.py` (`main`), the wiring of `licence/__init__.py` (`build_licence`) and `updates/__init__.py`
     (`build_updates`): `__init__.py` files hold no code.
   - `model/drawing/`: `models`, `persistence`. `model/settings/`: the store half of `settings`.
     `model/licence/`: `rules`, `ports`, `client`, `crypto`, `server`, `store`, `messages`, `gate`.
     `model/updates/`: `rules`, `target`, `check`, `sources`, `http`, `download`, `install`, `checker`, `messages`,
     `signature/`. `model/i18n/`: `translations`. `model/release/`: `version`. `model/assets/`: the folder and file
     names of `icons` (`LOGO_FOLDER`, `BUNDLED_FOLDERS`, `APP_LOGO`, `media_base`, `logo_path`), which the build needs.
   - `ui/shared/`: `styles`, `widgets`, the drawing half of `icons`. `ui/workspace/`: `toolbar`, `tray`.
     `ui/canvas/`: `canvas`, `renderer`. `ui/settings/`: the window half of `settings`. `ui/licence/`: `window`,
     `look`, `section`. `ui/updates/`: `section`. One package each for `about`, `snapshots`, `color_picker`.
   - `platform/`: `hotkeys`, `single_instance`, `installed`, `net`, `background`.
   - `tools/`: `build`, `build_exe`, `sign`, and `asset_name_main` from `updates/target.py`.
3. Where a module would break a contract, split it: `installed.py` imports `updates.rules` (pass the parsed version
   in); `licence/store.py` holds DPAPI (`ctypes`) calls and `updates/install.py` process calls (move those to
   `platform/`); `settings.py` is both store and window.
4. Rewrite every import and every `monkeypatch`/`caplog` string naming a moved module (grep `vitralis.` in `src` and
   `tests`); `[project.scripts]`, `per-file-ignores` and coverage `omit` in `pyproject.toml`; `.github/workflows`,
   `docs/development.md`, `docs/design-decisions.md` and `CONTRIBUTING.md` (they name `src/vitralis/translations.py`,
   `installed.py`, `updates/`, `sign.py`). `media_base()` must still find `src/vitralis/media` from its new depth.
5. Run `lint-imports`, ruff, the default and `desktop` suites, and `uv run build --no-installer`; start the exe.

### Tests
- A test running the import-linter contracts. The existing suites pass with the same test count and coverage gate.

### Docs
- `docs/development.md` repository layout; `docs/design-decisions.md`: the skeleton and its one deviation (contracts
  instead of separate packages). Changelog: none.

### Done when
- [ ] Every module in its layer; `lint-imports` green in CI and as a test.
- [ ] Default and rendered suites green with the same count; the exe builds, starts and shows its pictures.

## 14. Split `app.main` into start-up steps

**Why:** `~/.claude/memory/feedback_clean_code.md`: functions over 40 code lines are split; complexity at most 10.
`main` in `src/vitralis/app.py` (line 348) is 78 lines, complexity 13, 60 statements.
**Goal:** `main` reads as a short list of named steps, each within the limits; behaviour unchanged.

### Behaviour
- The start-up order stays exactly as today (logging first, single-instance check, licence gate, windows, timers,
  quit wiring); every quit path still shuts down cleanly.

### Out of scope
- The other functions of `app.py`.

### Implementation
1. Extract each phase of `main` into a named function in `app.py` (or its place in item 13's layout).
2. Remove `app.py`'s `C901`/`PLR0915` entries from item 12's known list.

### Tests
- `tests/test_app.py`: the existing entry-point tests pass; add one asserting the step order with the steps
  monkeypatched.

### Docs
- None. Changelog: none (refactor).

### Done when
- [ ] `main` and each step are within the limits; tests green; the known list is shorter.

## 15. Split `toolbar.py` by part of the toolbar

**Why:** `~/.claude/memory/feedback_clean_code.md`: files over 500 lines are split. `src/vitralis/toolbar.py` is
944 lines: `_DotButton`, `_TitleHeader` (48-line `__init__`) and `Toolbar` (61-line `__init__`) with the mode, tool,
colour, size, panel and snapshot wiring.
**Goal:** a toolbar package whose modules each hold one part (header, mode buttons, tool grid, colour and size,
bottom row, the `Toolbar` shell), none over about 200 lines; behaviour and look unchanged.

### Behaviour
- Rendered baselines unchanged; the fixed toolbar width and the centred title (project memories
  `feedback_toolbar_size.md`, `feedback_title_centered.md`) still hold.

### Out of scope
- New toolbar features.

### Implementation
1. One module per part, in item 13's layout.
2. Update every import (`grep -rn "vitralis.toolbar\|from vitralis import toolbar" src tests`).
3. Remove `toolbar.py` from item 12's known lists.

### Tests
- All toolbar tests and the rendered suite (`-m desktop`) pass unchanged.

### Docs
- `docs/development.md` repository layout. Changelog: none.

### Done when
- [ ] No toolbar module over the limits; rendered baselines unchanged.

## 16. Move each language's translations into its own module

**Why:** `~/.claude/memory/feedback_clean_code.md`: files over 500 lines are split or carry a written reason.
`src/vitralis/translations.py` is 1230 lines: one `_TRANSLATIONS` dict holding every language.
**Goal:** a `translations` package with one module per language (Galego, Español, Português, Français, Deutsch,
中文, 日本語) plus the lookup, each well under 500 lines; lookups unchanged.

### Behaviour
- Every key in every language exactly as today; English stays the fallback.

### Out of scope
- New strings or languages.

### Implementation
1. Generate each module from the current dict with a throwaway script, so no text is retyped; the package
   `__init__` builds the same mapping.
2. Move the `E501` per-file ignore to the new modules.

### Tests
- `tests/test_translations.py` passes; before deleting the old module, a one-off check that the new mapping equals
  the old one key for key.

### Docs
- `docs/development.md` (where translations live). Changelog: none.

### Done when
- [ ] One module per language; identical lookups; tests green.

## 17. Split `settings.py` into the settings store and the Settings window

**Why:** `~/.claude/memory/feedback_clean_code.md`: files over 500 lines are split; one concern per module.
`src/vitralis/settings.py` is 727 lines holding the saved-settings store (`SettingsManager` and helpers), the key
capture button (`_KeyCapture`) and the window (`SettingsWindow`, whose `__init__` takes 5 parameters).
**Goal:** the store (model), the key capture control and the window (UI) in separate modules, each within the limits.

### Behaviour
- The `settings.json` format and every behaviour unchanged.

### Out of scope
- New settings.

### Implementation
1. Split along those three lines (in item 13's layout); update every import.
2. Replace `SettingsWindow.__init__`'s 5 parameters with a parameter object.
3. Shrink item 12's known lists.

### Tests
- `tests/test_settings_manager.py`, `tests/test_settings_window.py` and the rendered suite pass.

### Docs
- `docs/development.md` layout. Changelog: none.

### Done when
- [ ] Three modules within the limits; tests green.

## 18. Split `licence/client.py` into the licence and its background checks

**Why:** `~/.claude/memory/feedback_clean_code.md`. `src/vitralis/licence/client.py` is 541 lines: `Licence`
(5-parameter `__init__`, 42-line `activate`, two more methods over 25 statements) and `LicenceChecks` (timer and
listeners) in one module.
**Goal:** `Licence` and `LicenceChecks` in separate modules, every method within the limits.

### Behaviour
- Every licence outcome and message unchanged.

### Out of scope
- Clavren protocol changes.

### Implementation
1. Move `LicenceChecks` to `licence/checks.py`; split `activate` and the two long methods into named steps.
2. A parameter object for `Licence.__init__`; update callers (`grep -rn "Licence(" src tests`).
3. Shrink item 12's known lists.

### Tests
- `tests/licence/` passes unchanged; its 100 % coverage stays.

### Docs
- None. Changelog: none.

### Done when
- [ ] Both modules within the limits; licence tests green at 100 %.

## 19. Break the long window-building methods into named sections

**Why:** `~/.claude/memory/feedback_clean_code.md`: functions over 40 code lines are split. On 2026-11-23:
`snapshots.py` `_build_ui` 70 lines, `about.py` `_build_ui` 61, `updates/checker.py` `install` 61,
`updates/section.py` `__init__` 58, `licence/section.py` `__init__` 43, `color_picker.py`'s builder (33 statements),
`renderer.py` `render_stroke` 41 lines with complexity 11.
**Goal:** each is a short method calling one helper per section of its window (or step), all within the limits.

### Behaviour
- Look and behaviour unchanged (rendered baselines identical).

### Out of scope
- `toolbar.py` (item 15), `settings.py` (item 17).

### Implementation
1. For each method, extract one helper per visual section or step, named after it.
2. `render_stroke`: one function per stroke kind, chosen through a table.
3. Shrink item 12's known list.

### Tests
- Existing unit and rendered tests pass; the renderer tests cover each stroke kind.

### Docs
- None. Changelog: none.

### Done when
- [ ] Every listed method within the limits; baselines unchanged.

## 20. Replace boolean flag parameters and long parameter lists

**Why:** `~/.claude/memory/feedback_clean_code.md`: no boolean flag parameters, at most 4 parameters. On 2026-11-23
ruff found 35 `FBT001` and 13 `FBT002` (e.g. `app.py:76`, `canvas.py:226`, `persistence.py:147`, `renderer.py:16`,
`licence/store.py:43`) and `PLR0913` in `single_instance.py:69` and other files not covered by items 17-18.
**Goal:** no flag parameter or over-long parameter list remains; item 12's `FBT`, `PLR0913` and `PLR0917` entries
are gone.

### Behaviour
- Unchanged. A Qt slot that receives a `bool` from its signal (`toggled(bool)`) keeps it, with a `# noqa` reason.

### Out of scope
- Files handled by items 17-18.

### Implementation
1. For each finding: split into two named functions, or pass an enum or a parameter object.
2. Update every call site (grep each name).

### Tests
- Existing tests pass, updated to the new names.

### Docs
- None. Changelog: none.

### Done when
- [ ] `ruff check` is clean without `FBT`/`PLR0913`/`PLR0917` ignores, apart from the documented Qt slots.

## 21. Split the test files over 500 lines

**Why:** `~/.claude/memory/feedback_clean_code.md` applies to tests too. Over 500 lines on 2026-11-23:
`tests/test_toolbar_overlay.py` 1054, `tests/test_app.py` 846, `tests/licence/test_client.py` 820,
`tests/test_persistence.py` 643, `tests/test_settings_manager.py` 594.
**Goal:** each split by the behaviour it covers into files of at most about 300 lines, with the same tests passing.

### Behaviour
- The same test count and coverage.

### Out of scope
- New tests.

### Implementation
1. Split each by concern (e.g. toolbar: modes, tools, colours, panels); shared fixtures to a `conftest.py`.
2. Compare `pytest --collect-only -q | tail -1` before and after.

### Tests
- The suite itself: same count, green.

### Docs
- None. Changelog: none.

### Done when
- [ ] No test file over 500 lines; same count, green.

## 22. Bring `pyproject.toml` up to the project scaffold

**Why:** `~/.claude/memory/reference_pyproject_scaffold.md` requires `authors`, `license-files`, the `hatchling`
build backend, and `[tool.ruff]` with `src = ["src"]`, `preview = true`, `target-version = "py314"` alongside
`requires-python = ">=3.14"`. Vitralis has no `authors` or `license-files`, builds with `setuptools`, targets 3.13,
and its ruff config lacks `src` and `preview`.
**Goal:** `pyproject.toml` matches the scaffold, the wheel and sdist hold the same files as before, and the exe builds.

### Behaviour
- `uv build` packs the same files (media included) as today; `uv run build` still works.
- Python 3.14 only if PyQt6, `keyboard`, `cryptography`, `blake3` and PyInstaller support it (the 1.3.0 tree built
  on 3.14 on 2026-11-23); if one doesn't, keep 3.13 and record why in `docs/development.md`.

### Out of scope
- Item 12's lint rules (same table, separate item).

### Implementation
1. `[project]`: `authors = [{ name = "Ran#" }]`, `license-files = ["LICENSE"]`.
2. `[build-system]` hatchling; `[tool.hatch.build.targets.wheel] packages = ["src/vitralis"]`, media included.
3. Ruff `src` and `preview`; the Python version as above; `uv lock`; the Python versions in `.github/workflows/`.
4. Compare `unzip -l` of the old and new wheel and `tar -tzf` of the old and new sdist.

### Tests
- The full suite on the chosen Python; `uv run build --no-installer` succeeds and the exe starts.

### Docs
- `docs/development.md` prerequisites. Changelog: "Changed the minimum Python to 3.14" if it changes.

### Done when
- [ ] Scaffold fields present; same packaged files; suite and build green.

## 23. Move logging setup into its own module with a level variable and an isolated logger tree

**Why:** `~/.claude/memory/feedback_logging.md`: a logging module configures the app's logger tree with
`%(asctime)s [%(levelname)-8s] %(name)s: %(message)s` and `datefmt="%Y-%m-%d %H:%M:%S"`, the level from a setting
(default INFO), `propagate = False` on the app logger, and no `print()`. Vitralis sets up logging inside `app.py`
(`setup_logging`: `basicConfig` on the root logger, format `%(asctime)s %(levelname)s %(name)s: %(message)s`, no level
setting), and `build.py` / `build_exe.py` report progress with `print()`.
**Goal:** a logging module (`src/vitralis/logging_setup.py`, or where item 13 puts it) does the setup to the rule,
and the build reports through a logger.

### Behaviour
- `vitralis.log` keeps rotating as now; the quietened third-party loggers stay quiet.
- `VITRALIS_LOG_LEVEL=DEBUG` turns on debug lines; an unknown value logs a warning and uses INFO.
- `vitralis-sign` and `vitralis-asset-name` keep printing their results to stdout (their output, not logging).

### Out of scope
- What each module logs.

### Implementation
1. Move `setup_logging` and its constants out of `app.py`; attach the handlers to the `vitralis` logger with
   `propagate = False` instead of `basicConfig`.
2. Read the level from `VITRALIS_LOG_LEVEL`.
3. `build.py`, `build_exe.py`: a `vitralis.build` logger with a console handler instead of `print()`.

### Tests
- Unit: level from the variable, a bad value, propagation off, the format; `caplog` on the build's failure path.

### Docs
- `docs/development.md` (the variable). Changelog: "Added `VITRALIS_LOG_LEVEL` to choose how much Vitralis logs".

### Done when
- [ ] Setup in its own module, to the rule; no `print()` outside the CLI tools' results.

## 24. Serve the landing page from `public/` instead of `docs/`

**Why:** `~/.claude/memory/feedback_site_organization.md`: files served to visitors sit in one folder (e.g.
`public/`), apart from the repo's docs. GitHub Pages serves `main:/docs` (`gh api repos/Ran-n/vitralis/pages`), so
`docs/index.html` and `docs/assets/` share a folder with `development.md`, `user-guide.md` and `design-decisions.md`,
which Pages serves too. A `pages` branch (local `bd58f8b`, Codeberg `d308186`) holds an older copy of the site.
**Goal:** the site lives in `public/` and is published from there on every forge that serves it, at the same URLs;
`docs/` holds only documentation.

### Behaviour
- The site's URLs stay the same (the project memory `reference_page_handoff.md` lists them; other pages link there).
- The Markdown docs are no longer served as site pages.

### Out of scope
- The site's content and look.

### Implementation
1. The user agreed on 2026-11-24 to switch GitHub Pages to Actions, but only when the work is pushed: prepare
   everything first and flip the setting then.
2. `git mv docs/index.html docs/assets public/`; fix every link to `docs/assets/` (README images included).
3. `.github/workflows/pages.yml`: upload `public/` with `actions/upload-pages-artifact` and deploy it; switch the
   repo's Pages source to GitHub Actions.
4. Find how GitLab and Codeberg serve the site today (the `pages` branch); publish `public/` there the same way, or
   through each forge's Pages mechanism, keeping the URLs.
5. Check every URL in `reference_page_handoff.md` answers 200 with the new page.

### Tests
- None in pytest; evidence: each Pages URL serves the new build.

### Docs
- `docs/development.md` repository layout. Changelog: none (same site).

### Done when
- [ ] `docs/` holds no served file; the site is served from `public/` at the same URLs on every forge.

## 25. Drop trailing full stops from the unreleased changelog entries

**Why:** `~/.claude/memory/feedback_changelog.md`: one bullet per change, past tense, no trailing period. The
`[Unreleased]` entries of `CHANGELOG.md` are full sentences ending in a period, some running to several lines.
**Goal:** the `[Unreleased]` entries follow the rule; released sections stay as published.

### Behaviour
- A long entry is split into tight one-change bullets rather than just losing its period.

### Out of scope
- Released versions' sections.

### Implementation
1. Rewrite each `[Unreleased]` bullet: past tense, no trailing period, one change each.

### Tests
- None.

### Docs
- `CHANGELOG.md` itself. Changelog: none.

### Done when
- [ ] Every `[Unreleased]` bullet follows the rule.

## 26. Finish the standards audit: a verdict for every rule

**Why:** the audit of 2026-11-23 (the source of items 9-25) filed the gaps it found, but not every rule file got a
verdict: it checked structure, lint, logging, tests, forges and the README by grep and by reading parts of the code.
**Goal:** every rule file has a written verdict (follows, not applicable, exception with where it is recorded, or gap),
and every further gap is its own item here.

### Behaviour
- Known intermittent rendered test: `test_a_snapshot_is_saved_by_name_and_loaded_back` read an empty
  `snapshot_name` right after typing (2026-11-24, busy disk; 3 of 3 reruns passed): find out why and file it.
- Already settled: About is its own window (documented exception, `docs/design-decisions.md` section 2); no updater
  bridge is needed (1.3.0 had no updater); the release asset's folder-path leak is fixed.
- Still to judge against the code: `feedback_in_app_updater.md` section by section, `feedback_build_matrix.md`,
  `feedback_about_section.md`, `feedback_persist_all_settings.md`, `feedback_universal_behaviours.md`,
  `feedback_i18n_completeness.md`, `feedback_ui_disabled_buttons.md`, `feedback_ui_inline_editing.md`,
  `feedback_parallel_code.md`, `feedback_regression_safety.md`, `feedback_new_repo_scaffold.md`,
  `reference_license.md`, `reference_readme_layout.md`, `reference_contributing_layout.md`,
  `reference_contributors_layout.md`, `feedback_tests.md` type by type, `feedback_tests_rendered_ui.md`,
  `feedback_ui_tests_hidden.md`.

### Out of scope
- Fixing what it finds (its own items).

### Implementation
1. Read each rule whole and the code it covers; write the verdict with the file and line that prove it.
2. A deliberate difference nothing records: ask the user (AskUserQuestion).
3. File each gap as an item; give the user the table.

### Tests
- None: no code changes. Run `-m desktop` and note the result.

### Docs
- None. Changelog: none.

### Done when
- [ ] Every rule above has a verdict with evidence; every gap is an item; the user has the table.
