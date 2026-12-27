<!--
+ Authors: 	Ran# <ran.hash@proton.me>
+ Created: 	2026/11/15 14:27:08.591673
+ Revised: 	2026/12/27 03:35:04.926037
-->

# Design decisions

[README](../README.md) · [User guide](user-guide.md) · [Development guide](development.md) · **Design decisions**

Why Vitralis does some things the way it does. Each record says what the problem was, what was decided, how it
compares with common practice, and what follows from it.

## 1. A self-updating exe, proven by a release-key signature

**Context.** Vitralis ships as one Windows exe, portable or installed, for all users or for one. Users should get
new versions without reinstalling, and every app of its family updates the same way. A download from a forge can be
swapped by whoever controls the forge account, the file host or the network in between; a checksum served next to
the file proves nothing about who made it.

**Decision.** The updater (`src/vitralis/updates`) asks GitHub and GitLab at the same time for the latest
release and takes the newest answer, so one forge being down can't hide a release. A release offers the
portable exe `vitralis-<version>-windows-x86_64-portable.exe` with a `.b3` (BLAKE3) and a `.minisig`: a signature by the
release key in [minisign](https://jedisct1.github.io/minisign/)'s prehashed Ed25519 format, whose trusted
comment is `vitralis-release-v2`, the version, the file name and the hash. Before one byte of the exe is asked
for, the trusted comment must be this release's and its signature must check out against one of the two public
keys built into Vitralis (the signing key and a backup kept apart; the README publishes both). The exe is then
streamed, capped at 200 MiB, 60 s without data and 30 minutes in all, hashed as it comes (BLAKE3 and
BLAKE2b-512), compared with the `.b3`, checked against the file signature, put at the running exe's path (the running one is
moved aside, as Windows allows) and started; Vitralis quits cleanly first. Only release builds, which have
their target compiled in (`VITRALIS_RELEASE_TARGET` at build time), check at all; a build from source never
does. Releases are built and attested by CI, and signed by hand from the tag's checkout: the key never goes
near CI or a forge.

**Compared with common practice.** Most desktop apps rely on an operating-system code-signing certificate
(Authenticode) or an update framework with its own signing (Squirrel, WinSparkle, TUF). A code-signing
certificate costs money every year and proves only who bought it; the frameworks bring an installer format and
a server layout of their own. minisign's format is a common, tiny one (used by many open-source releases), so
anyone can check a download with the stock `minisign` tool and no Vitralis code. Signing the version and the file name along with the hash (as TUF does) stops a
genuine older build, or another file of the release, being served as the new one, which a hash-only signature
allows.

**Consequences.**
- The first download from a release page isn't covered by the signature, only updates are; there is no
  Authenticode signature, so SmartScreen may warn on first run.
- There is no rollback.
- A forge reporting a fake higher version wins the comparison; its download then fails the signature check and
  the error is shown, rather than falling back to the other forge.
- The build attestation proves a file came from the release workflow, not that the workflow was honest;
  reproducible builds would close that.
- Losing the signing key means signing the next release with the backup and shipping a new pair at once;
  losing both means everyone downloads the next version by hand.

## 2. About is its own window, not a section of Settings

**Context.** Every app of the family puts its About section inside Settings where it has one.

**Decision.** Vitralis keeps About as its own panel beside the toolbar (the ⓘ button), with everything the
section holds elsewhere: the app and its description, version and build, author, the publisher Breren with its
logo and site, the licence with the third-party licences, and the links to the source, the releases, the
changelog and the issue tracker.

**Why.** The Settings window has no scrolling and is already about 1,050 pixels tall (shortcuts, language,
updates, licence); another section would push it past a 1080p screen. Its own panel is the closest equivalent,
and it is reached the same way as before.

## 3. Installed for all users, and still updating itself

**Context.** The installer installs for all users by default, in Program Files, where Vitralis, running without
administrator rights, can't replace its own exe. Copies installed for one user must stay as they are. And Vitralis
must never run as an administrator: its exe is a PyInstaller one-file program, which unpacks its libraries into the
user's Temp folder, and PyInstaller's manual says not to give such an exe administrator rights. A first design did,
and a trial showed why: another program of the same user, without administrator rights, could add a DLL to that
folder and rename files in it.

**Decision.** The installer asks for administrator rights (`PrivilegesRequired=admin`) and offers "only for me" in
its first dialog. That dialog has to stay allowed: without it Inno Setup ignores `UsePreviousPrivileges`, and a
newer installer run over a one-user copy would add a second, all-users one.

A copy the installed-apps list says is for all users updates through the release's setup (`updates/setup.py`):

1. It downloads and proves the setup as any update, then opens it so that no other program can write, move or
   delete it, and proves it again through that same handle.
2. It runs it, by the path the handle really leads to, with administrator rights; Windows asks for permission. A no
   leaves Vitralis running and is said in Settings.
3. It keeps the file locked until the setup says it has read and checked itself. Inno Setup's first stage unpacks
   and starts a second one, which opens the setup file again, so letting go as soon as the first started would
   leave a moment to swap the file. After that the second stage has opened the file itself and holds the SHA-256
   hash of everything it will unpack (Inno Setup's own check). It says it has read itself with a file in the
   installed folder, which no program without administrator rights can make.
4. Vitralis quits. The setup waits up to 60 seconds for that, installs, and opens it again through Explorer. The
   desktop's own Explorer does the opening, so it runs as the user who is signed in, without administrator rights.
   Past the wait it stops with nothing changed.
5. The next start knows from a note, and its own version, whether to say "Updated to" or that it didn't go through.

Beyond Inno Setup's own temporary folder (see the first consequence), the setup writes and deletes only in the
installed folder and the places an installer owns, its log included: any folder of the user's can be turned into a
link to another one, whatever was checked before. The note of step 5 is written and deleted by Vitralis itself. The
setup itself never runs Vitralis with its own rights either: "Launch Vitralis" goes through Explorer, and starting
with Windows, one user's choice, is written with Windows's `reg.exe` as the person who ran the installer.

**Compared with common practice.** Browsers install a background service that updates with system rights, so nobody
is asked; that is a permanent privileged program to defend, too much for an app this size. Most other apps download
their setup and run it as an administrator, as here, though not all of them keep it locked meanwhile.

**Consequences.**
- **A program of the user's could still get administrator rights while a setup starts.** Inno Setup 6.7.1 writes its
  second stage to `%TEMP%\is-*.tmp`, closes it and then starts it by its path, holding nothing open. The folder takes
  no writes without administrator rights, but the Temp folder around it is the user's: in a trial, another program of
  the user, without administrator rights, renamed it. A program that did so between the two steps could put a folder
  of its own, with its own file, in that place, and the first stage would start that file as an administrator. The
  trial didn't show that happening; its refused attempts don't rule it out. It is the same exposure as running any
  Inno Setup installer by hand, Vitralis's first installation included, and is accepted for that reason: the update
  adds nothing to it. The sister apps avoid it: their own program, run as an administrator, gives the setup a
  protected Temp folder. Vitralis can't do that, because a PyInstaller one-file exe can't be that helper (see the
  context above).
- Every update of an all-users copy asks for permission once. Without an administrator, it can't be updated.
- The setup isn't signed for Windows, so the prompt says "Unknown publisher".
- When another person's account approves the update, Vitralis stays closed afterwards: the setup never opens it as
  somebody else.
- While another user of the computer has Vitralis running, the update stops after the wait, and uninstalling asks to
  quit it. Vitralis holds its running mark under `Global\` too, so the setup sees it from any session.
- Uninstalling removes the start-with-Windows entry of whoever uninstalls. Another user's stays and does nothing,
  because Windows skips an entry whose program is gone.

## 4. Updates and the language stay within reach while Vitralis is locked

**Context.** Without a valid licence only the licence window shows, and Settings, where updates and the language
are, can't be opened. A bug in the licence check itself could then never be fixed by an update, and someone who
doesn't read the window's language couldn't change it.

**Decision.** The update checks belong to the program, not to the overlay: they start two seconds after every start
and go on every hour, locked or not. While locked they run even when switched off in Settings, and a skipped version
is offered all the same, because there is nowhere to turn either back; once unlocked, both choices hold again. The
licence window shows the offer at its top and **Check for updates now** at its foot, and has one setting, the flag in
its corner that changes the language.

The time of the last check is saved but decides nothing. It used to put the check at start off for up to a day, so a new version
could go unnoticed that long. The next check is kept as a time on the clock, looked at every 30 seconds, because a
timer of an hour may stand still while the computer sleeps.

Before a language is picked, the installer's comes first and the system's second: whoever ran the installer already
answered the question. "System" isn't in the list, because it isn't a language and has no flag.

**Compared with common practice.** Most apps check once a day or at start. An hourly request to each forge's public
release list is small (GitHub allows 60 an hour from one address without signing in) and carries nothing about the user.

**Consequences.**
- Several copies behind one shared address could reach GitHub's limit; GitLab still answers then, and the check is
  tried again 15 minutes later when neither does.
- A licence that ends in the middle of a download no longer stops it: the licence window shows its progress.
