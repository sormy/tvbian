# patchsweep: kernel patches other trees carry and we lack

Other distributions carry kernel patches for our three families. `sweep.py` fetches their trees,
indexes every patch, drops what `patches/` already carries, and lists the rest by family, kernel
line and what each touches. Run it on the host, from the repo checkout. Its work lives in
`build/patchsweep/`.

## The weekly sweep

1. `tools/patchsweep/sweep.py fetch`: each source of `sources.toml`, updated.
2. `tools/patchsweep/sweep.py report`: `report.tsv`, every patch, and `new-since-last.tsv`, the new
   ones since the last report. Read the second.
3. For each family with new patches, prepare a git tree with our series applied, then
   `tools/patchsweep/sweep.py check --tree <tree> --family <family> --line <lines>`. It applies the
   line's new patches in the source's order, commits each that applies, and writes
   `check-<family>-<lines>.tsv`: `applies`, `upstream` (already in the tree) or `conflict`.
4. Adopt what applies, as `AGENTS.md` says: into `patches/<upstream>/`, one copy a patch, a series
   line in every kernel of the family that has the code, backported to the 6.x kernels. A patch not
   taken gets its reason on its family's todo page.

## Sources

`sources.toml` lists each tree. A `paths` entry is a folder of patch files: Armbian's archive and
LibreELEC's projects. A `commits` entry is a branch whose own commits are the patches: those whose
subject its `base` lacks, exported one patch a commit. ophub's trees and Armbian's Rockchip vendor
tree are of that kind. A source's `family = "all"` is sorted by the files each patch touches.

| Column   | Holds                                                                 |
| -------- | --------------------------------------------------------------------- |
| `status` | `new`, or `ours` when `patches/` carries it by subject or added lines |
| `family` | `rockchip`, `amlogic`, `allwinner`, or `kernel` when it touches none  |
| `line`   | the source's kernel line: `6.18`, `7.3`, `mainline`, `vendor-6.1`     |
| `kind`   | `board-dts`, `soc-dtsi`, `bindings`, or the driver area it touches    |
| `origin` | every source that carries it, the first with its path                 |
| `key`    | a hash of the lines it adds, the same patch's key in every source     |
