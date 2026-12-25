# patch-sweep: kernel patches other trees carry and we lack

Other distributions carry kernel patches for our three families. `patch-sweep` fetches their trees,
indexes every patch, drops what a patch folder already carries, and lists the rest by family, kernel
line and what each touches. It runs on the host; `--ours` names the patch folder (`patches/`) and
`--work` its own files (`build/patch-sweep/`), both relative to where it runs. In this repo, from
the checkout: `uv run --project src/patch-sweep patch-sweep <command>`. `make check` in its folder
runs its formatters, linters and tests.

## The weekly sweep

1. `patch-sweep fetch`: each source of `sources.toml`, updated, and mainline's commit subjects since
   its `[mainline]` tag, trees left out: what mainline has merged.
2. `patch-sweep report`: `report.tsv`, every patch, and `new-since-last.tsv`, the new ones since the
   last report. Read the second.
3. For each family with new patches, prepare a git tree with our series applied, then
   `patch-sweep check --tree <tree> --family <family> --line <lines>`. It applies the line's new
   patches in the source's order, commits each that applies, and writes
   `check-<family>-<lines>.tsv`: `applies`, `upstream` (already in the tree) or `conflict`.
4. Adopt what applies, as `AGENTS.md` says: into `patches/linux/<source>/<family>/` for mainline,
   `patches/<upstream>/<source>/` otherwise, one copy a patch, a series line in every kernel of the
   family that has the code, backported to the 6.x kernels. A patch not taken gets an entry in
   `patches/declined.toml` with its reason: `report` never offers it again, and prints an entry gone
   stale, its patch dropped by every source or merged upstream since. A file that holds a series is
   judged by every mail's subject, so one folded from several keeps each mail's `Subject:` line, and
   a mail left out is declined by its own subject.

## Sources

`patch_sweep/sources.toml` lists each tree. A `paths` entry is a folder of patch files: Armbian's
archive and LibreELEC's projects. A `commits` entry is a branch whose own commits are the patches:
those whose subject its `base` lacks, exported one patch a commit. ophub's trees and Armbian's
Rockchip vendor tree are of that kind. A source's `family = "all"` is sorted by the files each patch
touches.

| Column   | Holds                                                                                                                                                                                                                                                               |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `status` | `ours` when `patches/` carries it by added lines or every mail's subject; `upstream` when mainline has every subject, a distribution's mark taken off; `in-tree` when a `check` found our tree has it; `declined` when `patches/declined.toml` names it; else `new` |
| `family` | `rockchip`, `amlogic`, `allwinner`, or `kernel` when it touches none                                                                                                                                                                                                |
| `line`   | the source's kernel line: `6.18`, `7.3`, `mainline`, `vendor-6.1`                                                                                                                                                                                                   |
| `kind`   | `board-dts`, `soc-dtsi`, `bindings`, or the driver area it touches                                                                                                                                                                                                  |
| `origin` | every source that carries it, the first with its path                                                                                                                                                                                                               |
| `key`    | a hash of the lines it adds, the same patch's key in every source                                                                                                                                                                                                   |
