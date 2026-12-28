# Working in this repo

Rules for anyone, human or agent, changing this repo. Most were learned the hard way. A mistake made
twice becomes a rule; a derail means one is missing, fixed in the same pass. Rules for the owner's
own setup go in `AGENTS.local.md` (gitignored), never in a tool's private memory.

**Read `AGENTS.local.md` before any work, when it exists.**

## What this repo is

TVBian: Debian with our own kernels, drivers and board packages. It is based on Debian, never called
Debian. We carry only what upstream can't know.

- **A board is data, not code**: one `boards/<board>/` directory. A board needing its own code means
  the design is wrong. Its key names the model (`h96max-m20`), never the SoC.
- **Boards stay downstream.** A patch to an upstream that takes patches is sendable as it stands:
  one change, its project's style (`checkpatch.pl --strict` for the kernel), a `Signed-off-by`. A
  fix to a carried patch is folded into it. Imported code stays as its source wrote it.
  Vendor-kernel patches have no upstream path: the least code that is correct on our boxes. A patch
  that works around a fault instead of fixing it has `quirk` in its name. A patch never to be sent
  is marked `TVBian only` in its README, with why.

| Where                       | Holds                                                          |
| --------------------------- | -------------------------------------------------------------- |
| `boards/<board>/`           | `board.conf`, factory trees, our patch and its output, loaders |
| `boards/common/`            | files some boards share, each picking it in `package.list`     |
| `base/`                     | files every box gets (`tvb-base`)                              |
| `packages/<group>/<name>/`  | a package's recipe and `debian/`                               |
| `src/<name>/`               | our own code, buildable alone                                  |
| `patches/<upstream>/`       | patches, and a `README.md` with each one's upstream status     |
| `patches/linux/<source>/`   | mainline patches by source (`tvbian`, `armbian`), by family    |
| `stock/<board>/`            | factory evidence: dumps, logs, partition maps                  |
| `backup/`                   | each board's factory eMMC image (gitignored)                   |
| `docs/*.md`                 | a topic: build, release, service modes, video                  |
| `docs/bring-up/`            | bring-up phases and the regression's checks                    |
| `docs/<board>/`             | `board.md` (facts, numbers), `dtb.md`, worklogs                |
| `docs/<family>/`, `<chip>/` | worklogs for a SoC family or a Wi-Fi/BT chip                   |
| `docs/todo/`                | open work, one page a scope; `README.md` indexes them          |
| `research/<experiment>/`    | dead ends, so nobody walks them again                          |

- **A board keeps only what no other board can use**; shared files go in `base/` or
  `boards/common/`.
- **A tree for a kernel the board doesn't ship yet lives in `boards/<board>/next2/`**, replacing the
  board's own once that kernel does.
- **A board's revision is in `BOARD_ID` alone.** `BOARD_NAME` and `BOARD_HOSTNAME` name the model:
  `tanix-tx1-v2` is `Tanix TX1` at `tanix-tx1.local`.

**Host tools are ours**: `./build.sh tool <name>`, as stock `dtc`, `e2tools` and Amlogic's tools
fall short. On macOS the container runtime is Apple's `container`, never Docker.

**Build only in `./build.sh`'s container.** Different kernels and packages build at once, each with
its own volume. Every container and volume you make is labelled `project=tvbian`; an unlabelled one
is stray.

**Host scratch lives in the checkout's `build/tmp/<name>/`**, one folder a session, git-ignored and
deleted when its work is done: export copies, trees, images, logs. Never in a tool's private
folders, where the owner can't see it grow.

## Claims and evidence

| Mark | Means                                                              |
| ---- | ------------------------------------------------------------------ |
| ✅   | verified on this box, with the number or output to show for it     |
| 🟡   | likely: a ✅ on an identical sibling, or a ✅ layer we don't touch |
| ❓   | never tested, nothing predicts the answer                          |
| 🟠   | works, measurably short of siblings or stock                       |
| ❌   | tested and broken                                                  |
| ➖   | not present on this box                                            |

- **Verification is per board.** A sibling earns ✅ here only if it is identical for that block
  (SoC, chip, tree node) and a quick check on this board agrees.
- **A per-board claim names its source**: file, log line or photo. A sibling's value is a question.
- **Check before asserting.** A doc isn't evidence about hardware. Don't publish a recipe you
  haven't run. Don't round up.
- **A guess names the next probe, never the conclusion.** A cause not yet measured is written as
  unknown, with what was measured; a fix, a todo's cause or a message to another session rests only
  on a probe that could have proved it wrong.
- **What we haven't fixed is ours, unsolved.** A fault we couldn't fix is written as our failure,
  with what was tried, never as the board's limit: while another host handles it, it isn't one.

## Documentation

- **Written for people.** An agent reads the same words.
- **Docs change in the same pass as the code.** Work is done when the docs say what the box does.
- **Docs stand alone.** One that needs another's fact states it. Exceptions: the top READMEs, a
  board's own `board.md`, worklogs naming files, and the bring-up phases.
- **Checklist IDs live in `docs/bring-up/` only**; elsewhere name what the check checks.
- **Todos go on their scope's page** in `docs/todo/`: `README.md` (project-wide, and the index),
  `<family>.md`, `<chip>.md`, `<board>.md`, `<topic>.md`. An item says the goal in a line or two;
  what was tried goes in the page's appendix. A done item is deleted.
- **A theme the owner selects gets its own page**, `docs/todo/<theme>.md`, listed under Themes in
  `README.md`: every item of that theme lives there, ranked as everywhere, not on its scope's page.
  Unselecting a theme folds its items back into their scope pages.
- **Issues and features are kept apart**, each page under `## Issues`, `## Features`, `## Findings`:

  | Section  | Holds                                                                               |
  | -------- | ----------------------------------------------------------------------------------- |
  | Issues   | what we ship is broken, falls short, or waits on a 👤 check; under a rank's heading |
  | Features | what we don't have yet, tests, docs, tools and cleanup too; most wanted first       |
  | Findings | a fault or a gap that no user would notice, and nobody plans to work on             |

- **An issue is ranked when filed**, by what a user of a deployed box meets. The target path is
  booting, staying up, the network, the remote, HDMI picture and sound, video in the players and the
  browser, the desktop and its stream.

  | Rank     | The gap                                                                        |
  | -------- | ------------------------------------------------------------------------------ |
  | Critical | the box fails to boot, hangs, resets or needs a reboot: noticed at once        |
  | High     | a feature on the target path does not work, or shows a wrong picture           |
  | Medium   | a feature off the target path does not work; a target feature measurably short |
  | Low      | polish: a few percent behind the vendor, a log line                            |

  A 👤 check of a target feature not yet seen working on that board is Medium, any other Low. An
  item on hold keeps its rank and says so.

  A finding is a plain bullet without a checkbox, without a rank: what is wrong, where and when it
  was seen, in a line or two. It is not counted as open work. It is fixed when work passes by it,
  and ranked again once a user could meet it.

  A rank weighs how likely a user is to meet the gap: a reset that only hours of a stress test reach
  is not Critical.

  Work follows the issues' ranks, Critical first, across every page, then the features; a lower item
  is taken before a higher one only on the owner's explicit word, when the higher ones wait on
  something, or as a ⚡.

  An item one session can close in about an hour is marked ⚡ and taken before a higher rank's
  longer work. A defect that does not reproduce on demand is Low, says when it was seen and on which
  build, and is closed by a run long enough to have caught it.

- **A defect found, or an ask made mid-work, is written on its todo page at once**, before the next
  step: as an issue, a feature or a finding.
- **A changed todo is cross-checked** against the board's `board.md` and `dtb.md`, the READMEs, and
  `tools/validate/known.conf`.
- **A check is never a todo** unless it waits on a person (👤).
- **Worklogs are written as work happens**, dated, wrong turns included: in the board's, the chip's,
  the feature's, or the family's.
- **Measured numbers live in `board.md`**: they're per unit and decay.
- **No titles from the owner's media**: say "a 4K24 HEVC Main10 film"; tests use synthetic streams.

## Writing docs

- **Facts, short and plain.** The point first, one idea a sentence, a table for anything with parts.
  Cut what restates, what's obvious, what the reader can see.
- **One claim a line**, backed by the command that shows it, not by the story of running it.
- **One subject a doc**, about 300 lines; `board.md` 500, worklogs unlimited.
- **Say where a command runs**: host, box, U-Boot, maskrom.
- **Blocks in the order they're done.** Procedure first, reference table after.
- **A table cell is a label**, not a sentence. One kind of thing a column, one case a row.
- **One name per thing.**
- **Never enumerate the boards**: state the mechanism; per-board answers live in `board.md`.
- **❌ only for what was tried.** A limitation being fixed is current, not permanent.
- **A date on a claim is evidence** (`✅ measured 2026-08-20`); history goes in the worklog.
- **A guide** a user follows is by task, generic across boards and hosts, without internals or ❓.
- `npx prettier --write` every markdown file you touch; in `build/tmp/`, which git ignores, add
  `--ignore-path=` or prettier skips it.

## Commits

**A design choice for a new initiative waits for the owner's review**: a new package, tool, layout
or interface, or a new way of doing something the repo already does. Everything else, kernel
patches, bug fixes, tests, docs and worklogs, is committed without asking once tested and swept.
Pushing always needs the owner's word.

- **Nothing is committed untested; the test is sized by what the change can break**, decided before
  running anything:

  | Change                                                    | Test                                                 |
  | --------------------------------------------------------- | ---------------------------------------------------- |
  | a message, comment or name; behaviour untouched           | it builds on every kernel it ships on                |
  | one code path                                             | the case that reaches it, on each kernel it ships on |
  | a check or limit                                          | at the limit and one step past                       |
  | shared code: a helper, the core, a driver every case uses | that suite on one box                                |
  | a release                                                 | the regression, once per batch                       |

  Whole suites and the regression run only where the table says; never on every edit.

- **A package the release stops building leaves a stub**: an empty package of the same name, kept at
  least six months after the release that ships it, so `apt upgrade` moves a box on from any older
  release; `packages/retired` lists them. A renamed board is the exception: its `board.md` says how
  to move.
- **A change to what a package installs passes the release guard before its push**:
  `./build.sh plan`, then `./build.sh packages`.
- **Sweep the diff three times by reading it**, no subagents or review tools: every hunk belongs to
  this change, and nothing it renames is left stale elsewhere. Still unsure after three: ask.
- **What is not pushed yet ships together.** A change that works with the rest of `main` is
  committed once it is tested against that; it is neither held back nor given a workaround because
  it falls short beside a released kernel or package.
- **One change per commit.** A title; a paragraph only for what the diff can't say.
- **Sessions share one checkout and index.** Never stage over another session's staged work. Say
  before staging and after committing. Before a push, name any other session's commits it carries.
- **Commit only your own paths**: `git commit --only -m <title> -- <paths>`. Never `git stash`, and
  never `--amend` or `reset` unless `git log -1 --format=%h` in the same command shows `HEAD` is the
  commit you just made: another session's may be on top.
- **A build script is edited only while no build runs**: bash reads a script as it runs, and an edit
  under a running build breaks it. `./build.sh plan` empties `build/out/debs/`: ask the other
  sessions before running it.
- **A question from another session's request goes back to that session**, not to the owner here.
- **Waiting for review never stops work**: finished changes queue, and the next item starts.

**Releases.** The full regression runs once per batch of work, not per change. Release-ready means
`docs/bring-up/regression.md` passed, including its hands-on list. Read a run for its numbers:
anything more than 10% worse than last time is a finding, and so is anything suspiciously better.

## Code

- **The bar is what the hardware can do; never cut a corner or drop quality to reach it.** A box
  whose engine and display do 4K60 plays 4K60, YouTube in the browser too. A lower resolution, rate
  or quality is never the fix, nor offered as one: the cost that stands in the way is found and cut.
- **Less code. Names over comments**; a comment says only a non-obvious why, shorter than the code.
- **No wrapper for a trivial thing** unless the owner agrees it is worth having: run the commands; a
  rule, not a script, prevents a misuse.
- **Don't reinvent the wheel.** Look first for a tool or library that does the job already, and use
  it. Our own version needs a good reason, named in the commit: no new dependency, faster, less
  memory, more convenient.
- **Readable top to bottom**: settings first and named, one step a line, no buried literals. Shell
  runs steps and never parses or compares data: a script that does is Python, `black -l 100`; a
  project in another language does it in its own.
- **A fault is fixed in the layer that has it**, never worked around in another. The fix goes into
  the package's source, which is rebuilt. A package too heavy to rebuild weekly on a cheap GitHub
  runner, as Chromium with PGO, is patched in its binary instead, a feature its build leaves out
  too; it is rebuilt only where no binary patch can do it.
- **Follow trusted upstreams; pin only what is unmaintained or risky.** `docs/sources.md` says
  which.
- **A kernel recipe's `series` lists each patch, one path a line**: no loops or globs.
- **A `src/<name>` project stands alone**: builds, tests and installs from its own folder, and names
  nothing outside it. Packaging lives in `packages/`.
- **A slow start is a finding**: count what the program loads and drop what no box uses.
- **Every feature lands with its test** in `tools/validate`: unattended, through the feature's own
  interfaces, skipping where absent, printing the values it found.

### Device trees

- **Translated from the board's own factory tree**, never copied from a sibling's. A sibling's patch
  shows which nodes need work, never their values.
- **What the translator can do, it does**: a vendor node with a mainline counterpart is a rule in
  `tools/dtxpy/bases/`, not a hand edit. A board's patch holds only what no vendor node carries.
- **Nothing vendor is dropped blindly.** A dropped node names what it did on the vendor kernel and
  why mainline needs nothing, from the driver or a runtime diff of pins, GPIOs, regulators and
  clocks. Compare IOMUX registers, not `pinmux-pins`.
- **Keep what the vendor enables; hardcode no size the hardware varies** (RAM, eMMC, Ethernet
  speed). Disable a vendor node only when it does harm, and say so.
- **U-Boot sets only the SoC's Ethernet address and passes vendor storage on.** A radio's address is
  its driver's job.
- **A tree comment is one line**: the board's reason.

### Kernel and drivers

- **Patching the kernel is the main job.** Mainline matches the vendor kernel block for block, then
  adds what the datasheet offers: each display and video layer the chip has is a plane a client can
  take. A tree value short of vendor is a named stopgap.
- **Sweep other trees for patches, every kernel line of a family**: Armbian's
  `patch/kernel/archive/` (`rockchip64`, `meson64`, `sunxi`) and its vendor tree
  `armbian/linux-rockchip`; LibreELEC's `projects/*/patches/linux`; CoreELEC's; ophub's trees
  (`unifreq/linux-*`, `ophub/linux-*`). `src/patch-sweep/` sweeps them, weekly: its README is the
  procedure. A patch we lack is adopted, normalized into our layout, or declined in
  `patches/declined.toml` with why.
- **A mainline kernel takes every patch its family can use**, SoCs and boards we have no box for
  included: coverage beyond what we test. It builds, and the boxes we have still pass.
- **A fix on a 7.x kernel is backported to the family's 6.x kernels** that carry the code, adapted
  where the code differs.
- **A vendor kernel follows its vendor.** We carry a patch on it only to fix a bug.
- **No private uAPI.** A control, ioctl or property only our client would use cannot go upstream, so
  we never add one: a feature uses the interface mainline offers, as its other clients do, or waits
  for one.
- **The datasheet says what the hardware can do.** If the vendor code fails at it, that's a bug; our
  driver makes it work or refuses it, and the refusal is a todo.
- **Refuse rather than show garbage**; garbage beats a crash, a hang or a long freeze. A frame
  decoded with errors is handed out marked damaged.
- **Behaviour the hardware leaves open follows mainline and FFmpeg practice.**
- **A limit is measured** (at the limit and one step past, named in the patch) and **tied to the
  chip it was measured on**, never global. Read a limit the driver reports instead of hardcoding.
- **Neither kernel's numbers are facts**: a size, limit, count or timing in vendor or mainline code,
  mainline's above all, is often a guess. It is measured on the box, past the driver's own clamp,
  before a refusal or a doc relies on it; until then it is the driver's limit, not the hardware's.
- **A size refusal says which limit the stream passed**: its width, its height or its area, in the
  coded size the engine counts (a 1080p H.264 stream is 1088 lines, 68 macroblocks), each with its
  limit.
- **The VA driver knows as little of the hardware as it can**: it passes on what the kernel and
  library report. Enforcing an engine's limit is the kernel's job.
- **Every decode path we ship plays what the VA driver plays**: `ffmpeg` and `ffmpeg9` through
  `v4l2m2m` and `v4l2request`, and Chromium through V4L2 directly. A case one plays and another
  fails is a bug in the failing one, fixed in its source and tested through it. Our tests decode
  through FFmpeg too, so its bug fakes or hides a kernel result.
- **Nothing needs a reboot to recover.** A job that times out resets its block and IOMMU; an
  unrecoverable case is refused. Pulse a busy block's CRU reset only inside the PMU idle request.

### The lowest layer that can do it

1. **Device tree**: hardware description, enablement, pins, LEDs, clocks.
2. **udev rule**: permissions, names, symlinks. Not MAC addresses: those need a generated systemd
   `.link` file.
3. **systemd unit or hook**: the last resort, e.g. the LED that turns on at poweroff.

Don't split one behaviour across layers; if the lower layer can do only part, do it all higher up.

## Hardware

**Boxes are shared between sessions.** Check with the others before a reboot, a kernel or a loader
on a box, and say when it's free. A box vanishing mid-run looks like a hang to them.

### Before you ask a person

- **Read the vendor's side first**: `factory_board.dts`, the vendor kernel's driver, U-Boot, MPP,
  and the box's `board.md`.
- **The newest vendor file wins**: firmware or a config table in a newer SDK replaces ours, unless a
  checksum shows ours differs from every vendor file. Never call a factory file the board maker's
  tuning without that check.
- **Exhaust the box, the repo and `backup/`.** Whatever still needs hands is one step, written as a
  👤 item on its todo page. A timed ask (a button held through a reboot) starts only when the person
  says they're ready.
- **A question blocks only its own item**; everything else goes on.
- **Ask once.** A question the owner has answered is not asked again, in any wording; work on from
  the answer.

### Testing

- **Start from a current baseline**: every box on the last `apt` release, plus local builds of only
  what's under test. Assume a box is stale until checked.
- **A local build of a shadowed package sorts below Debian's**, so nothing pulls it in. A held stack
  goes on whole, every package it shadows; `dpkg-query -W` shows each one is `~0+local`. A held
  package failing over released ones is an artifact of held work, not a todo.
- **A finding names its baseline, checked before it is reported**: the kernel and its build date,
  the packages under test, and how the kernel was entered (a cold boot, or a kexec from which). Off
  the baseline, it is reproduced on the baseline first; one seen only on a stale kernel or after an
  odd kexec is that, not a bug in today's tree.
- **A fix starts from its bug reproduced**, and the same steps confirm it's gone. No blind fixes.
- **Hunt a rare bug with a sharper test, not a longer one.** If a run of minutes doesn't bring it,
  change the test: do more of what the failures had in common, or check for the cause instead of
  waiting for the crash. A long soak only proves a fix.
- **Short runs while iterating**: minutes, on the one case that answers the question. A run of an
  hour or more needs a reason: a fault nothing shorter reaches, or the release's one regression at
  its end.
- **Unattended and fast.** Synthetic EDIDs, emulators and writeback stand in for screens and people.
- **Wait on events, not sleeps**, each wait with a timeout a few times the measured work, that says
  which wait hung.
- **Several boxes can run regression at once**, one `regression.py run` each; polish a new suite on
  one box first.
- **Tests use our FFmpeg**, built on the host. Nothing builds on a box.
- **Probe a fix with a small standalone program** (a screencopy client, a VA encode loop) before
  patching the real application; patch it once the small test shows the gain.
- **Keep free boxes busy**: while one box runs a long test, the next item starts on another.
- **No screen?** Force the connector on with `tools/validate/edid-boe-2256x1504.bin` as its EDID
  override. A result on a `disconnected` connector proves nothing.
- **After a refactor, diff every payload file against a pre-change build.** A path moving between
  packages needs `Replaces` and `Breaks`.

### Booting test kernels and trees

- **Enter a kernel or tree under test by `tools/validate/kexec_once.py`**, from the known-good
  default, with `--kernel=` or `--tree=`. Never a bare `kexec -l`: on arm64 it boots the running
  tree. Any reset falls back to the default. Without kexec, `tools/validate/boot_once.py` boots it
  once. Install the package only after it boots and passes. A kernel so entered that reaches no
  network or cannot write its root reboots to the default after 300 s, by `tvb-base`'s trial guard.
- **A kernel entered by `--kernel=` runs the installed release's modules.** A series change to a
  structure a module shares crashes that module and hangs the reboot (a field added to
  `struct serdev_device_driver` oopsed `hci_uart`): keep such a module out of every run compared by
  `module_blacklist=<module>`, or install the build's modules.
- **kexec doesn't test a boot through U-Boot.** Boot a new kernel through U-Boot once on one box, by
  `boot_once.py`, before any other box does. Serial helps to debug a hang; it isn't required.
- **A kernel line comes up on one board first**, every bring-up phase, before a risky change reaches
  its siblings.
- **Installing a kernel moves the menu default to it.** Point `default` in `extlinux.conf` back at
  the previous kernel's new label, and install the build's module packages with it, or Wi-Fi is
  missing and the box looks hung.
- **Never write a boot file in place**: write beside it, check, then `mv`, joined by `&&`.
- **Never downgrade or remove a package on a box**: an older kernel is entered by
  `kexec_once.py --kernel=`. A held stack's local builds, shadows included, go on a test box without
  asking; a release's baseline takes them off, so they go back on freshly built.
- **A box runs only its own factory DDR blob** without the owner's word: most boxes recover only
  through U-Boot, which runs after DDR init.
- **A job that hung a box once is retried only where the eMMC can be restored**: maskrom path
  proven, backup in `backup/`.
- **A box that won't boot after a tree change**: boot from another card, mount its rootfs and `e2cp`
  the known-good `/usr/lib/tvb/board.dtb` back. On serial, a silent stop is a hang; a repeating
  U-Boot banner is a reset loop.

### On the box

- **After a reboot, read `/usr/lib/tvb/board-id`**: a hostname can briefly reach another box.
- **A hang takes its log along**: the journal lives in RAM and reaches the eMMC when nearly full,
  daily and at shutdown, so a boot that hung keeps its first seconds alone. Before a run that may
  hang a box, `journalctl --flush`, then `journalctl --sync` every few seconds, or `netconsole`. A
  panic's log waits in `/var/lib/systemd/pstore` after a reset, by `ramoops`, but not after a power
  cut.
- **Host keys change**: use `-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null`.
- **`pkill -x` or a PID over SSH**, never `pkill -f`, which kills your own session.
- **FFmpeg in a script piped to `ssh … sh -s` needs `-nostdin`.**
- **`/tmp` is RAM**: big files in `/var/tmp`, and clean up.
- **Name devices by what they are**, never by number: the eMMC by its `boot0`/`boot1`, an SD host by
  its controller path, a sound card by `CARD=<id>`.
- **`/dev/mem` only at the driver's own offsets**, while the device is runtime-active and its clock
  enabled; anything else can hang the box. The same goes for a debugfs regmap: never read a block's
  whole `registers` file.
- **A `cma=` in `BOARD_CMDLINE`** covers the measured worst case plus a margin
  (`/sys/kernel/debug/cma/*/used`).
- **Unlock a locked desktop by restarting its session**, never by signalling `swaylock`.
