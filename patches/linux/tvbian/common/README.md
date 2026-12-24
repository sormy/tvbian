# linux/common — kernel patches every family's kernel takes

A patch here fixes a driver no single family owns: the GPU, videobuf2, the JPEG parser, the
DesignWare watchdog, the PL330 DMA engine. Each kernel's series lists the ones its code has. A
folder holds the copy for a kernel line whose code differs: `7.3/` for the 7.3 kernels, `6.1/` for
Rockchip's 6.1; the top level is the 6.18 copy, which the other lines take where it applies.

Ours live here; Armbian's, the table's other rows, in `../../armbian/common/`, with the same version
folders.

| Patch                                                                  | Holds                                          | From                 |
| ---------------------------------------------------------------------- | ---------------------------------------------- | -------------------- |
| `media-videobuf2-dma-contig-dmabuf-cpu-access-sync`                    | dma-buf CPU access syncs non-coherent buffers  | ours                 |
| `drv-media-v4l2-core-v4l2-jpeg-fix-segment-length-handling-in-the-...` | JPEG header segment lengths                    | Armbian `sunxi`      |
| `drm-lima-let-a-faulted-core-finish-its-bus-transactions-...`          | a faulted core's bus drained before its reset  | Armbian `sunxi`      |
| `drm-lima-flush-the-L2-cache-and-TLB-after-growing-the-heap`           | the heap's growth seen by the GPU              | Armbian `sunxi`      |
| `drm-lima-do-not-handle-a-GP-MMU-fault-as-an-out-of-heap-condition`    | an MMU fault not taken for heap exhaustion     | Armbian `sunxi`      |
| `drm-lima-cancel-a-pending-heap-recovery-in-the-timeout-handler`       | no heap recovery on a reset core               | Armbian `sunxi`      |
| `drm-lima-do-not-use-the-scheduler-entity-when-saving-an-error-task`   | an error task's name from the task             | Armbian `sunxi`      |
| `drm-lima-devfreq-cooling-energy-model`                                | the GPU a power actor for the power allocator  | ours                 |
| `drm-lima-end-a-context-s-PP-queue-before-its-GP-queue`                | no PP job run after its GP job was killed      | ours, to propose     |
| `general-dw-wdt-1`, `-2`, `-4` to `-7`                                 | the watchdog's reset held across suspend       | Armbian `rockchip64` |
| `general-pl330-04-bigger-mcode-buffer`, `-06-fix-buffer-underruns`     | cyclic DMA without underruns                   | Armbian `rockchip64` |
| `7.3/general-pl330-01`, `-02`, `-05`                                   | periodic and interleaved transfers, runtime PM | Armbian `rockchip64` |
| `mmc-sdio-find-the-entry-a-present-function-matches`                   | another bus's driver finds the SDIO radio      | ours, TVBian only    |
| `drm-panfrost-raise-the-job-timeout-to-5-seconds`                      | a long fragment job not reset at 500 ms        | ours                 |

| Variant                                            | Differs                                                    |
| -------------------------------------------------- | ---------------------------------------------------------- |
| `6.1/drm-lima-let-a-faulted-core-finish-...`       | 6.1's `mmu resume` log line in its context                 |
| `6.1/drm-lima-cancel-a-pending-heap-recovery-...`  | `cancel_work_sync()` twice: 6.1 has no `disable_work_sync` |
| `6.1/drm-lima-do-not-use-the-scheduler-entity-...` | `strscpy()` with its size, as 6.1 takes it                 |
| `7.3/drm-panfrost-raise-the-job-timeout-to-5-...`  | 7.3's `MAX_JM_CTX_PER_FILE` line in its context            |
| `6.1/general-dw-wdt-2-check-reset-deassert-error`  | 6.1's probe unwinds by `goto out_disable_pclk`             |
| `general-dw-wdt-6`                                 | its comment: remove, not devres, asserts the reset         |
| `6.1/mmc-sdio-find-the-entry-a-present-function-…` | 6.1 declares `sdio_register_driver()`, not a macro         |

On 7.3 (`rk35xx-next2`) the stable release 7.3.11 holds the reset across suspend itself, as `-4`,
`-5` and `-7` do, so next2 takes `-1`, `-2`, `7.3/general-dw-wdt-3`, which needs
`devm_reset_control_get_optional_shared_deasserted()`, and Armbian's own `7.3/general-dw-wdt-6`
after it, whose resume still deasserts the reset after the clocks; our
`watchdog-dw-wdt-stop-at-power-off` follows them as its `7.3` copy, returning where `dw-wdt-3`
removed the `out_assert_rst` label. The 6.x kernels lack that helper and keep the series without
`-3`. On Rockchip's 6.1 and 6.12, `pl330-01`, `-02` and `-05`: Rockchip's driver has them.
