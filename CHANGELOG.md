<!--
+ Authors: 	Ran# <ran.hash@proton.me>
+ Created: 	2026/08/04 12:03:36.212196
+ Revised: 	2026/12/27 03:59:19.667577
-->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- The landing page's white flags had no edge on its light look

## [1.6.0] - 2026-12-27

### Added

- The license window has a flag in its top right corner that changes the language there and then
- The license window looks for updates: it offers a new version with **Update and restart**, even one skipped in Settings or with the automatic checks off, and has a **Check for updates now** link
- Before a language is picked, a copy that wasn't installed starts in the system's language instead of English

### Changed

- Vitralis looks for updates two seconds after every start, however recent the last check was, then every hour, and 15 minutes after a check that failed or a release still going up; before, a new version could go unnoticed for a day
- The language is changed from a button with its flag that opens the list, each language with its flag and its own name
- All the flags are the same size with a thin edge, drawn sharp at every screen scaling, and English has the United Kingdom's flag
- An update being downloaded goes on when the license stops holding, on the license window

### Fixed

- An update that didn't go through is said on the license window too, with the release page to download it from, instead of only once unlocked
- Changing to a language with longer words in Settings cut them off until the window was opened again
- The Galego reintegrado flag had a black patch where its white is
- The landing page's Galician flag had its band running the wrong way

## [1.5.0] - 2026-12-25

### Added

- Updating from inside Vitralis works for a copy installed for all users: it downloads the new version's installer, checks its signature and checksum, and Windows asks for an administrator's permission to run it

### Changed

- The Windows installer installs for all users by default, in `C:\Program Files\Vitralis`, with administrator rights; its first dialog still offers to install only for you, with none. Copies already installed stay for the same users and in the same folder when they update
- The checks (locked install, format check, lint, and the tests with the coverage gate) moved from the workflow files into `packaging/ci.sh`, which runs on the PC before each push; GitHub runs it only for pull requests and by hand
- Uninstalling also removes what an interrupted in-app update left in the program's folder
- The installer and the uninstaller also notice a Vitralis open in another person's Windows session
- **Launch Vitralis** at the end of the installer never opens it with administrator rights

### Removed

- The GitLab pipeline: its lint repeated the PC's, and GitLab Pages no longer publishes the landing page, which is on GitHub Pages
- Codeberg: its links on the landing page and in the guides, its release steps and its Pages pipeline; Vitralis is published on GitHub and GitLab only

## [1.4.0] - 2026-12-22

### Added

- A notice when a newer Vitralis is out: a dot on the toolbar's Settings
  button, one tray message, and Settings → Updates with **Release notes**
  and **Skip this version** / **Stop skipping**. GitHub and GitLab are both
  asked, at once, a minute after start and then a day after the last check
  that worked (an hour after one that didn't); **Check for updates
  automatically** turns that off. A failed check says each forge's reason,
  and a pre-release is only offered to a pre-release.
- Updating from inside Vitralis: **Update and restart** checks that the
  release is signed with Vitralis's release key (a `.minisig` in
  minisign's format, whose trusted comment names the version, the file name
  and its BLAKE3 checksum) before downloading anything, then
  downloads the exe (with **Cancel**), checks the checksum, replaces the
  exe at the same path and starts the new version, going back to the old
  one if anything fails. A build from source never checks or updates.
- `vitralis-sign`, the release signing tool (`keygen`, `public`, `sign`,
  `verify`, `keys`; the key is pasted unseen or piped from GPG or
  KeePassXC, never read from a plain file), and
  `vitralis-asset-name`, which names the exe the updater looks for.
- A release workflow: pushing a `vX.Y.Z` tag builds the exe and the
  installer as release builds, tests the installer for real, adds the
  wheel and the sdist, checksums and attests them, and drafts the GitHub
  release with that version's changelog.
- A Windows installer, `vitralis-<version>-windows-x86_64-setup.exe`, built
  by `uv run build` with Inno Setup through
  `packaging/windows/build-installer.ps1`: installs for the current user
  without an admin prompt, published by Breren, adds a Start menu entry
  and, optionally, a desktop shortcut and starting at sign-in, and
  uninstalls from Settings → Apps keeping the settings, drawings and
  license. `packaging/windows/test-installer.ps1` installs, reinstalls and
  uninstalls it for real and fails on anything left behind. The portable
  exe, `vitralis-<version>-windows-x86_64-portable.exe`, is still released.
- `vitralis.exe --version` prints the version.
- The About window says which build this is, names Breren, which publishes
  Vitralis, with its logo and site, links to the license, the third-party
  licenses (`THIRD-PARTY-NOTICES.md`), the source, the releases, the
  changelog and the issue tracker, and has a one-line description.
  It speaks every language Vitralis does (Galego reintegrado and Chinese
  included) and asks which at the start; Vitralis then starts in that
  language until another is picked in Settings.
- After an in-app update, an installed Vitralis shows its new version in
  Settings → Apps.
- The landing page's download button gets the installer.
- The toolbar remembers its tool, color, stroke size and position between
  runs, whether the drawings were hidden (the Show/Hide button shows it),
  and where each of its windows was left beside it.
- The custom color is picked in a window of Vitralis's own (dark, in the UI
  language, with the color as `#rrggbb` to read or type) instead of the
  system's dialog.
- Text fields' right-click menu (Cut, Copy, Paste, Select all) is in the UI
  language.
- The overlay follows the monitors: plugging one in, unplugging it or
  changing its resolution rebuilds the overlay, each monitor getting its
  own drawings back.
- Only one Vitralis runs per Windows account: starting it again brings the
  running one's toolbar to the front.
- Errors nothing else caught are written to `vitralis.log`, and Ctrl+C or a
  termination signal quit through the clean shutdown.
- A snapshot that can't be saved, loaded or deleted says so in the
  Snapshots window.
- Uninstalling while Vitralis runs asks to close it first, instead of
  leaving its exe behind.
- Linting, formatting and the tests with a coverage gate run in CI (the
  linter on GitHub and GitLab; the tests on GitHub, on Windows).
- `.python-version` pins Python 3.13, the version Vitralis is built with.
- The live test that the real license server refuses an unknown key runs
  without a test key (`uv run pytest -m live`).
- Rendered tests of the real windows (`uv run pytest -m desktop`,
  Windows): the toolbar, its windows and an overlay run in a process of
  their own on a scratch data folder, clicked with posted window messages
  and compared with reviewed pictures, without touching the mouse, the
  keyboard or the user's own Vitralis.

### Changed

- The way back to breren.com on the website (`docs/index.html`): the
  "Breren ↗" nav link became Breren's mark with BREREN under it, at the far
  left of the header, as on every Breren site; it grows a little and lights
  up on hover. On screens under 600 px the nav links get a row of their
  own, so the header no longer runs off the side.

- The website's header sits in the same 960 px column as every Breren
  page: the mark alone on the left (the small Vitralis logo and name
  repeated the big title right under it) and the Features and Shortcuts
  links beside the language and theme buttons; the Source link, which
  repeated the source buttons under the download button, is gone.

- About and the README show Breren's original logo (the castro with its
  three ramparts) instead of the simplified square mark; About draws it in
  the logo's own dark-background colours, so it reads on the dark window
- The user guide ends with a Troubleshooting table built from Vitralis's
  real messages, and Help; every guide starts with links to the others, and
  the development guide lists each forge's HTTPS and SSH clone addresses
- The toolbar icons taken from or drawn after Feather (MIT) and Lucide (ISC)
  are credited, with their notices, in `THIRD-PARTY-NOTICES.md`
- The rendered tests run with their windows cloaked, so nothing shows on
  the screen (`VITRALIS_SHOW_TEST_WINDOW=1` shows them), on a scratch folder
  under `%PUBLIC%` instead of the user's Temp folder, and fail before taking
  a picture when anything the test copy shows names the user. The test
  copy starts like Vitralis (its own taskbar identity and icon), and a test
  checks the toolbar's taskbar button carries the Vitralis icon
- After every test, the windows it let go of are deleted and its reference
  cycles collected at once, so none is left for Python to collect in the
  middle of a later test's event processing (an access violation in CI,
  always in the next toolbar test). The shared fixtures moved out of
  `tests/conftest.py` into `tests/qt_support.py` and
  `tests/licence_support.py`
- The README is a landing page for people who want to use Vitralis: a
  first picture of Vitralis at work (notes drawn by its own overlay over a
  made-up slide, recorded and reviewed with the other test pictures), a
  walk-through, a download table naming each file and what it is, how to
  check a download is genuine, privacy in plain claims, answered questions
  and the Breren footer. The full manual moved to `docs/user-guide.md`, the
  build, test and release guide to `docs/development.md`, and the design
  record to `docs/design-decisions.md`
- The linter no longer runs on Codeberg: CI runs on GitHub and GitLab, and
  Codeberg is a mirror with the releases.
- `uv run build` no longer leaves an unversioned `dist\vitralis.exe` beside
  the versioned one.
- The rendered tests allow 64 differing pixels per picture instead of 0.4 %
  of it, which on the tall Settings window let a changed sentence through.
- Undo takes back the latest stroke on whichever monitor it was drawn,
  instead of one stroke on every monitor at once.
- Assigning a shortcut another action already had moves it: the other
  action is left without one (one key on two actions worked for neither).
- A failed update check or download is explained in a short sentence in
  every language ("the request timed out", "the server answered 429")
  instead of with the technical error.
- `strokes.json`, `settings.json` and the snapshots are written whole or not
  at all, so a crash can't leave half a file; strokes now carry the time
  they were drawn.
- Drawing and changing a setting never wait for the disk: `strokes.json` and
  `settings.json` are written in the background (and finished before
  Vitralis quits), and the Snapshots window lists, saves, loads and deletes
  off the UI thread, its buttons greyed out meanwhile.
- The About window, README, CONTRIBUTING and landing page name the license
  version: PayBack License (PBL) v2.0.
- A license check that fails says what failed: too many attempts (and how
  long to wait), an answer the server shouldn't give, or a license that
  couldn't be saved, instead of always blaming the internet connection.
- A download the server refuses, and a new version that can't be put in
  place, are explained in every language instead of with an English reason.
- Quitting waits at most 5 seconds for a license check under way (it was
  20), and no longer closes a connection a request is still using.
- Tooltips name the shortcut each action has now, not the default one, and
  no key for an action without one.
- A click without a drag leaves a dot with the pen and the eraser, and
  nothing with the shapes (it used to save a stroke that painted nothing).
- Delete mode takes a rectangle or an ellipse by its outline; a click in
  its empty middle no longer deletes it.
- Starting to draw, pan or delete shows hidden drawings first, and hiding
  them leaves the mode: nothing is drawn unseen.
- Undo and Clear are greyed out while nothing is drawn, − and + at the
  smallest and largest size, and the tray's Show/Hide toolbar when the
  toolbar already is.
- Esc on the toolbar closes the window used last, not always the same one.
- The scroll wheel changes the color over the toolbar and while drawing,
  no longer while it scrolls one of the toolbar's windows.
- Vitralis no longer depends on `pywin32`, which nothing used.

### Fixed

- The licence window and About no longer leave out a missing logo without a
  word: the log says which file couldn't be loaded. Every place that shows
  the logo reads it from one path, the one the build packs into the exe
- A background job (a snapshot save, a licence check, an update check or
  download) could end just as the last reference to its window or owner
  went, destroying it on the job's thread and crashing Vitralis. Each
  job's last result now waits on the UI thread for the job to end.
- Two starts of Vitralis at the same moment no longer both run (each with
  its own overlay, writing the same files): only the first goes on. A
  start while the previous Vitralis is still quitting waits for it and
  then comes up.
- Drawings and settings whose file can't be read at start (held by another
  program, no permission) are no longer replaced by the first change: the
  file is left as it is until it can be read, and a tray message says
  that changes aren't being saved. A damaged `settings.json` is kept aside
  as `settings.json.damaged`, as `strokes.json` already was, and a copy
  kept aside is never replaced by a later one.
- The toolbar window carries the Vitralis icon itself (for Alt+Tab), and
  if the icon file can't be loaded its header shows the whole name and the
  log says so, instead of reading "itralis".
- A save the disk refused (the file held by another program) is tried
  again while Vitralis runs and when it quits, and a tray message says
  so, instead of being logged and lost; a setting changed meanwhile is
  kept when the settings are read again.
- Skipping a version that was already downloaded takes **Restart to
  update** away, and its download is no longer offered at the next start;
  taking the skip back offers it again.
- A license that locks during a stalled download no longer freezes the
  window while the download stops.
- A setting changed after a start that couldn't read `settings.json` no
  longer drops the file's other settings of the same group (the toolbar's
  tool, colour and size; the update checks' switch) once the file can be
  read again.
- A setting changed while `settings.json` couldn't be read is written as
  soon as it can be, quitting included; the places of the toolbar's other
  windows are kept; and a file damaged while Vitralis runs no longer
  resets the settings in use.
- `settings.json` and `strokes.json` saved with a byte-order mark (mended
  by hand in an editor that adds one) are read instead of counting as
  damaged, and a file Windows refuses to even look at counts as unreadable
  instead of stopping the start.
- A snapshot saved with a byte-order mark loads, and a settings or
  drawings file that isn't UTF-8 text (saved as "Unicode" from Notepad)
  counts as damaged and is kept aside.
- A saved stroke or toolbar state whose tool isn't text (a file mended by
  hand) is skipped like any other damaged entry, instead of stopping
  Vitralis at every start.
- A saved position or point too far for any screen, a file nested too
  deep to read, and a stroke colour that isn't `#rrggbb` (it was drawn
  black) count as damage and are left out, instead of stopping the start.
- A tray message also says when settings start being held back while
  Vitralis runs, and a save the disk refused is never replayed over a
  file that can't be read.
- Typing in the Snapshots list jumps to the snapshot with that name instead
  of running the toolbar's shortcuts (a Z undid a stroke).
- Switching from pan to another mode with the mouse button still held
  applies the pan, instead of leaving the drawings shifted but unsaved.
- The license window and the toolbar no longer wait for the disk while the
  license's clock is noted, and **Restart to update** puts the new exe in
  place without freezing the window (it says **Installing…** meanwhile).
- The toolbar's logo and name sit in the middle of the toolbar: the focus
  dot beside them pushed them a few pixels to the left.
- Esc with the toolbar focused while drawing, panning or deleting leaves
  the mode instead of quitting Vitralis.
- The toolbar showed stroke size 5 at start while drawing 3 px wide.
- Hiding Vitralis with the focus key while a mode was on brought the
  toolbar back saying "Drawing…" with nothing to draw on.
- A drawing or snapshot that couldn't be saved failed silently; a damaged
  `strokes.json` could stop the overlay from painting. Failures are now
  logged, damaged strokes are skipped, and an unreadable file is kept as
  `strokes.json.damaged`.
- The first versions' `strokes.json` (a bare list) lost the primary
  monitor's drawings on the first save of another monitor.
- A focus shortcut the global hook didn't know (some special keys) could
  end Vitralis; such a key is now refused. Quitting no longer depends on
  the hotkey thread being alive.
- Stopping the global mouse-wheel hook could, rarely, end the process or
  hang at quit.
- The tray menu, the Settings title, the color picker's title and the
  Snapshots title were English only; an active mode's label, the
  Show/Hide overlay tooltip and the shortcuts' reset tooltips didn't
  follow a language change.
- A damaged `settings.json` entry (shortcuts or language of the wrong
  kind) could stop Vitralis from starting.
- Closing the toolbar from outside (Alt+F4, `taskkill`) left Vitralis
  running with no toolbar; it now quits cleanly.
- The log no longer holds the address of every request, which carried this
  computer's license activation id.
- Two parts of Vitralis saving settings at once no longer undo each other's
  changes, and an unreadable `settings.json` is logged instead of silently
  ignored.
- A snapshot named like a Windows device (`CON`, `NUL`, `COM1`…) couldn't be
  saved; it is now kept as `_CON`.
- While locked, the license window took the focus back every minute and
  replaced what it said about the last attempt ("That key isn't valid") with
  the opening message; a refused key also hid **Check again**.
- A `licence.dat` damaged in certain ways stopped Vitralis at every start;
  it now counts as no license, like any other damage.
- A temporary file held by another program while the license was saved
  could end the daily license checks until the next start.
- Starting a second Vitralis could delete the update the running one had
  downloaded, so **Restart to update** failed.
- In Settings, a key that already was a shortcut couldn't be given to
  another action: pressing it ran the shortcut instead (D toggled drawing,
  Ctrl+Q quit Vitralis). Esc now cancels, and clicking a second key button
  ends the first one's listening.
- In the Snapshots window, Enter in the name field loaded the selected
  snapshot over the drawing instead of saving, and Delete in the list did
  nothing while the toolbar showed.
- Leaving a mode with the mouse button still held (the focus key, Esc, a
  right click) left a half-drawn stroke on screen that Undo and Clear
  couldn't reach, or a pan that was never applied.
- Hiding the toolbar from the tray while drawing left the screen taking
  every click with no toolbar to stop it.
- Starting Vitralis again while the license window was open did nothing
  visible; the window now comes to the front.
- The Settings, Snapshots and About windows' titles were English only.
- The README and the landing page said drawing ends after each stroke; it
  stays on until a right-click or Esc.
- Running the tests no longer creates `%APPDATA%\Vitralis` on the machine
  they run on.

### Security

- `setuptools` (build only) updated past PYSEC-2026-3447 and
  GHSA-xmj3-9gf7-h52w.
- The activation id could still reach `vitralis.log` inside the reason of a
  failed license check; the address is now left out of it.
- Release signatures are in minisign's format, and the README publishes
  Vitralis's own two release keys, so anyone can check a download with
  `minisign -Vm` (a test keeps the README's keys equal to the app's).
- Update checks and downloads refuse any redirect to an address that isn't
  HTTPS (only the first address was checked before).
- Removed a leaked local folder path from the release builds: the exe no
  longer bundles the `direct_url.json` install record, which named the
  folder it was built in. The 1.3.0 exe on every forge was rebuilt
  without it.

## [1.3.0] - 2026-11-11

### Added

- Vitralis now requires a license key from Clavren (`clavren.breren.com`).
  On first start a license window asks for the key instead of showing the
  overlay; the key is bound to this computer, checked online once a day,
  and keeps working offline for up to 30 days. If the license is revoked,
  expires, is withdrawn, or needs an online check (30 days offline, or the
  clock set back), the overlay closes and the window says why, offering
  **Check again** where a check can unlock it. The saved license is
  encrypted for the Windows account (DPAPI).
- Settings → License: test or full license, valid until, works offline
  until (highlighted under 5 days), and **Check now**. All license texts
  are translated into every UI language.
- The landing page says, under the download button, that Vitralis needs a
  license key and whom to write to for one, in all eight page languages.
- Logging to `%APPDATA%\Vitralis\vitralis.log`.
- A test suite (`uv run pytest`), with a contract test against the real
  license server behind `-m live` and `VITRALIS_LICENCE_TEST_KEY`.

- GitLab and Codeberg source links next to the existing GitHub one in
  the hero CTA row, localized across all eight supported languages,
  each using its own official logo.
- When embedded in an iframe, the landing page listens for a
  `vitralis-preset` `postMessage` from `https://breren.com` and applies
  the visitor's language/theme from it on every load — lets
  `breren.com/vitralis` hand off its current language/theme every time,
  not just on first visit, without touching the URL.
- `docs/index.html` — a static landing page for GitHub Pages
  (`ran-n.github.io/vitralis`), styled with the same Gruvbox palette
  and light/dark toggle as breren.com, with a language picker
  (Galego, English, Español, Português, Français, Deutsch, 中文,
  日本語 — the app's own shipped UI languages) and a download button
  that fetches the latest GitHub release at load time so it never
  goes stale.

### Changed

- The landing page now defaults to dark mode regardless of system
  preference; the visitor's choice is remembered from the first
  toggle onward.
- The download button now sits in its own row above the source links
  and is visually larger, since it's the primary call to action; the
  GitHub/GitLab/Codeberg source links moved to a smaller row below.

### Fixed

- External links (GitHub, GitLab, Codeberg, Breren) now target `_top`
  instead of `_blank`, so when the landing page is running inside
  breren.com's iframe they break out to the same tab instead of
  attempting to load the external site framed — which those sites
  refuse, since it's a top-level navigation now, back/forward and the
  URL bar behave normally.
