# linux — patches for mainline Linux

One upstream, every family's mainline kernel. Ours under `tvbian/`, other distributions' under
theirs, each by family, each folder with its own `README.md`. A copy adapted to our tree or an older
kernel stays with its source, in a version folder or noted in the README that lists it.

| Folder                | Holds                                                    |
| --------------------- | -------------------------------------------------------- |
| `tvbian/common/`      | ours that every family's kernel takes                    |
| `tvbian/<family>/`    | ours for that family: `rockchip`, `amlogic`, `allwinner` |
| `armbian/<family>/`   | Armbian's; `common/` for the kernel-wide ones            |
| `libreelec/<family>/` | LibreELEC's                                              |
| `mainline/common/`    | mainline's own commits, backported to an older kernel    |
| `posted/common/`      | posted upstream, not yet merged, as the list has them    |

Rockchip's vendor kernel is another upstream: `patches/linux-vendor-rockchip/`.
