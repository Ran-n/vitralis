<!--
+ Authors: 	Ran# <ran.hash@proton.me>
+ Created: 	2026/11/15 16:41:04.658676
+ Revised: 	2026/12/22 16:00:39.781457
-->

# Developing Vitralis

[README](../README.md) · [User guide](user-guide.md) · **Development guide** · [Design decisions](design-decisions.md)

How to run Vitralis from source, test it, build it and release it. New here? Start with
[Run from source](#run-from-source), then [Tests](#tests). [CONTRIBUTING.md](../CONTRIBUTING.md) says how to
propose a change; [design-decisions.md](design-decisions.md) says why some things are the way they are.

## Contents

- [Run from source](#run-from-source)
- [Layout](#layout)
- [Tests](#tests)
- [Build](#build)
- [Checking the updater and the installer](#checking-the-updater-and-the-installer)
- [Releases](#releases)

## Run from source

Python 3.13 and [uv](https://docs.astral.sh/uv/), on Windows. Clone from any forge:

| Forge | HTTPS | SSH |
|---|---|---|
| GitHub | `https://github.com/Ran-n/vitralis.git` | `git@github.com:Ran-n/vitralis.git` |
| GitLab | `https://gitlab.com/Ran-n/vitralis.git` | `git@gitlab.com:Ran-n/vitralis.git` |
| Codeberg | `https://codeberg.org/ran-n/vitralis.git` | `git@codeberg.org:ran-n/vitralis.git` |

```
git clone https://github.com/Ran-n/vitralis.git
cd vitralis
uv sync
uv run vitralis
```

Logs go to `%APPDATA%\Vitralis\vitralis.log`, errors nothing else caught included. Only one Vitralis runs per
Windows account. Run from source, Vitralis is a build from source: it never checks for updates.

## Layout

| Folder | What it holds |
|---|---|
| `src/vitralis` | the app: overlay (`canvas`, `renderer`), toolbar and its windows, settings, persistence |
| `src/vitralis/media/logo` | the logos: `icon.png` (toolbar, windows, exe), `icon_title.png` (the README's header), `breren-logo.svg` (Breren's original logo, the README's footer; it follows the reader's light or dark theme) and `breren-logo-dark.svg` (the same logo in its dark-background colours, for About: Qt ignores the theme switch) |
| `src/vitralis/media/icons` | the toolbar's icons and the language flags |
| `src/vitralis/licence` | the license gate and its Clavren client |
| `src/vitralis/updates` | the updater: rules, release target and file names, signatures, forges, download, install, its Settings section |
| `src/vitralis/sign.py` | `vitralis-sign`, the release signing tool |
| `packaging/ci.sh` | the CI checks (locked install, format, lint, tests with the coverage gate), which CI and a local `bash packaging/ci.sh` both run |
| `packaging/windows` | the Inno Setup installer, `build-installer.ps1` and `test-installer.ps1` |
| `tests` | the tests; `tests/rendered` drives the real windows, `tests/updates/golden` holds the forges' answers |
| `tests/rendered/baselines` | the reviewed pictures of the real windows, which are also the README's pictures (`hero.png`, drawn by `tests/rendered/hero.py`, is its first) |
| `docs` | the landing page (served by GitHub, GitLab and Codeberg Pages) and these guides |

## Tests

```
uv run pytest
```

Before you push, run the checks CI runs:

```
bash packaging/ci.sh
```

It does a locked install (`uv sync --locked`), then the format check and the linter, then the tests with the coverage gate (branch coverage of `src/vitralis`). GitHub runs all of it on Windows; GitLab's Linux runner runs `bash packaging/ci.sh lint`, the install, format check and lint, because the tests need Windows; to save its free CI minutes it runs only for `main`, tags, merge requests and a pipeline started by hand, while GitHub checks every push. CI's only extra is the setup of its runner (checkout, uv); the checks themselves are the script's.

The tests never touch your own `%APPDATA%\Vitralis`: each one gets a data folder of its own.

The contract tests against the real license server are left out of the default run. `uv run pytest -m live` checks that the server refuses an unknown key; with a Vitralis test license's key in an environment variable it also activates and checks that license (never write a key in the repository; each run with a key adds an activation named `<computer> (live test)`):

```
VITRALIS_LICENCE_TEST_KEY=BRN-... uv run pytest -m live
```

The rendered tests (`tests/rendered`, Windows only) are left out of the default run too, because they need a real Windows desktop and take about a minute: the real toolbar, its windows and a small overlay run in a process of their own, with a license and an update feed held in memory. Their windows are cloaked, so nothing shows on your screen, in the taskbar or in Alt+Tab, and they never take the focus; `VITRALIS_SHOW_TEST_WINDOW=1` shows them, to watch a run. Their scratch data folder is under `%PUBLIC%
itralis-tests` (deleted afterwards), not your Temp folder, because a path under your profile would put your user name in the pictures, and every state the test copy reports, with every text on its windows, is searched for your user name: a hit fails the test before a picture is taken. Look at every picture before approving it all the same. They click and drag by posting window messages and look at the windows with `PrintWindow`, so your mouse, keyboard, running Vitralis and its data are left alone. Each test checks the pixels a click leaves and what it saved, and the windows are compared with the reviewed pictures in `tests/rendered/baselines` (the test copy draws one pixel per pixel whatever the monitors' scaling, so the pictures don't follow your screens):

```
uv run pytest -m desktop --no-cov
VITRALIS_SHOW_TEST_WINDOW=1 uv run pytest -m desktop --no-cov   # with the windows on the screen
```

After a deliberate change of look, write the pictures again, look at each one, and commit them with the change (what differs on a failure is written to `tests/rendered/failures`):

```
VITRALIS_UPDATE_BASELINES=1 uv run pytest -m desktop --no-cov
```

## Build

```
uv run build
```

It builds the one-file exe `dist/vitralis-<version>-windows-x86_64-portable.exe` (PyInstaller, from the spec it writes into `build/`, filtered so the exe never carries a `direct_url.json` install record, which names the folder it was built in; see [build_exe.py](../src/vitralis/build_exe.py)) and then the installer `dist/vitralis-<version>-windows-x86_64-setup.exe` with [packaging/windows/build-installer.ps1](../packaging/windows/build-installer.ps1), which needs [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`; it looks on PATH and in Inno Setup's usual folders, or takes `-Compiler` or `ISCC`). `uv run build --no-installer` builds only the exe. Without `VITRALIS_RELEASE_TARGET=windows-x86_64` the exe is a build from source, which never updates itself; releases are built by the [release workflow](../.github/workflows/release.yml) with it set (see [Releases](#releases)).

Test an installer for real, in a scratch folder it cleans up after itself (it refuses to run over an installed Vitralis; see the script for how to test beside one):

```
powershell -File packaging/windows/test-installer.ps1 -Installer dist/vitralis-<version>-windows-x86_64-setup.exe
```

## Checking the updater and the installer

The in-app updater's whole path runs in the tests against a release server
on localhost (`tests/updates`): the check against both forges' golden
answers, the proof (checksum and signature) before any byte of the exe, the
download and its limits, and a real running exe swapped on Windows. A copy
run from source can be pointed at your own server and key for a manual try;
the packaged exe ignores all of these:

- `VITRALIS_RELEASE_TARGET=windows-x86_64`: act as a release build
- `VITRALIS_UPDATE_SOURCES=<github-url>|<gitlab-url>`: ask these instead
  (plain HTTP allowed)
- `VITRALIS_UPDATE_KEY=<public key>`: trust this key instead of the release
  keys
- `VITRALIS_UPDATE_DIR=<folder>`: download here

`packaging/windows/test-installer.ps1` installs a built installer for real
into a scratch folder under `build/`, checks the exe, the Settings → Apps
entry, both shortcuts and `vitralis.exe --version`, installs again over
itself, uninstalls and fails if anything is left (the release workflow runs
it too). With Vitralis installed, build and test one with an identity of
its own: pass `-AppId <new GUID> -AppName "Vitralis Installer Test"
-AppKey "Software\Vitralis Installer Test"` to both scripts, plus
`-AppMutex VitralisInstallerTest` to `build-installer.ps1` and
`-OutputDirectory` to keep it apart from `dist/`. Never release an
installer built that way. A new app language needs an installer one too: a
`[Languages]` line and its `StartWithWindows` and `AppLanguage` messages in
`packaging/windows/vitralis.iss` (the tests check they match).

Never change `INSTALLER_GUID` in `src/vitralis/installed.py`:
Windows tells installs apart by it.

## Releases

A release has four files, each with a BLAKE3 `.b3` and a `.minisig`, its
signature by the release key in [minisign](https://jedisct1.github.io/minisign/)'s
format: twelve files in all. The updater installs nothing without a valid
`.minisig` (see [design-decisions.md](design-decisions.md)), and anyone can
check one by hand with `minisign -Vm <file> -P <key>` and the keys the README
publishes.

| Built on | File |
|----------|------|
| `windows-latest` | `vitralis-<version>-windows-x86_64-portable.exe` (portable; what the updater downloads) |
| `windows-latest` | `vitralis-<version>-windows-x86_64-setup.exe` (installer) |
| `windows-latest` | `vitralis-<version>-py3-none-any.whl` |
| `windows-latest` | `vitralis-<version>.tar.gz` |

The exe's name comes from `vitralis.updates.target.asset_name`; the
workflow asks `uv run vitralis-asset-name windows-x86_64` instead of
spelling it out.

Vitralis trusts two release keys, `RELEASE_KEYS` in
`src/vitralis/updates/signature/__init__.py`: the first signs every release,
the second is a backup. A secret key is one line of hex, never in the
repository, CI, a forge or a plain file that stays around:

| Key | Where it lives |
|---|---|
| Signing key | `~/.release-keys/vitralis-release-signing.key.gpg`, encrypted to the maintainer's GPG key (the `GPG` line of `CONTRIBUTORS`), and a copy in the maintainer's KeePass |
| Backup key | Only the maintainer's KeePass, apart from the signing key, so one loss or theft never takes both |

`uv run vitralis-sign` has five commands: `keygen <secret-file>` makes a
key and prints its public half (it never overwrites a file), `public
<secret-file>` prints it again in hex and in minisign's form, `sign
<secret-file> <asset>...` writes each `<asset>.minisig`, `verify <asset>...`
checks each against `RELEASE_KEYS`, and `keys` prints the built-in keys in
minisign's form, signing key first (a test checks the README shows the same).
`<secret-file>` may be `-`: in a terminal you paste the key (it isn't shown);
otherwise it is read from standard input, so the key never rests in a file.
Sign from Bash (Windows PowerShell 5.1 re-encodes piped text):

```sh
gpg --batch -q --pinentry-mode error -d ~/.release-keys/vitralis-release-signing.key.gpg   | uv run vitralis-sign sign - <asset>...
keepassxc-cli show -s -a Password <database.kdbx> "Vitralis release key"   | uv run vitralis-sign sign - <asset>...      # another maintainer, from KeePassXC
```

Assets are signed as the checkout's version, so sign from the tag.

1. Promote **Unreleased** in the changelog to `## [X.Y.Z]` and set the
   version (`uv version X.Y.Z`); run `uv run pytest --cov`, `-m live` (with
   the test key) and `-m desktop`.
2. Push the tag `vX.Y.Z`. [release.yml](../.github/workflows/release.yml) fails
   at once if the tag and `pyproject.toml` disagree, then builds the exe and
   the installer as release builds, tests the installer, adds the wheel and
   the sdist, checksums and attests all four, and creates a **draft** GitHub
   release with the eight files and that version's changelog section.
3. Download the draft's files, check each with `b3sum --check <file>.b3`,
   and check each is what the workflow built from this tag:
   `gh attestation verify <file> --repo Ran-n/vitralis`. Sign nothing that
   fails either check.
4. From the tag's checkout, sign the four files (not the `.b3` files) with
   the GPG pipe above, check them with `uv run vitralis-sign verify <file>...`
   (and, if you have it, `minisign -Vm <file> -P <signing key>`), and add the
   four `.minisig` files to the draft (`gh release upload vX.Y.Z *.minisig`).
   If `sign` answers "isn't a file of Vitralis X.Y.Z, the version of this
   checkout" with the old version, an earlier local `uv run build` left
   `src/vitralis/_version.py` behind (ignored by git, it wins over the
   package metadata): delete it and sign again.
5. Attach the same twelve files to the GitLab release
   (`glab release create vX.Y.Z <files>`) and the Codeberg one. GitLab must
   have every file, `.b3` and `.minisig`: the updater asks it on every check,
   beside GitHub. Codeberg caps the account's release files at 1.5 GiB; when
   it refuses one, free space as the maintainer's release rules say and, if
   it still won't fit, leave that file out and say in the Codeberg notes
   that it is on GitHub and GitLab (1.4.0's installer is missing there for
   this reason).
6. Publish the GitHub draft. The updater only sees published releases that
   aren't pre-releases.

If the signing key is lost or stolen: sign the next release with the backup
key, and in that release replace `RELEASE_KEYS` with the backup and a newly
generated key. Everyone who installs it stops trusting the old key; until
they do, a stolen key can still sign for them, so ship that release at once.
Losing both keys means everyone downloads the next version by hand, so never
regenerate either casually.
