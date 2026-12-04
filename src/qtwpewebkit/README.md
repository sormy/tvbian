# QtWpeWebKit

QtWebEngine's API over [WPE WebKit](https://wpewebkit.org): a Qt web engine that renders on GLES 2
GPUs, which Chromium, QtWebEngine and Firefox have left for GLES 3. WPE WebKit still renders with
GLES 2 and plays video through GStreamer's hardware decoders; QtWpeWebKit puts it in Qt.

## Where it runs

| SoC    | GPU                  | Falkon on it                                         |
| ------ | -------------------- | ---------------------------------------------------- |
| RK3528 | Mali-450 on Lima     | browses, YouTube; H.264, HEVC and VP9 4K60 full rate |
| H313   | Mali-G31 on Panfrost | H.264 1080p60 full rate; VP9 4K60 decoded at 60      |
| S905L3 | Mali-450 on Lima     | HEVC 1080p60 full rate                               |

Any GPU with EGL and dma-buf import should do; without one, frames come by CPU.

## How

- `src/`: WPE's platform (display, toplevel, view, input) on Qt's, in process. WebKit's frames
  arrive as dma-bufs, imported as EGLImages and drawn in a `QOpenGLWidget`
  (`Qt::AA_ShareOpenGLContexts`).
- `compat/`: QtWebEngine's classes by name, so an application ports by a build switch.
- `webprocess/`: a web-process extension for what WebKit's API does not ask the UI process
  (`docs/interception.md`).
- `videoplane/`: a GStreamer sink in each web process, its video's frames on the display's planes.
- Needs WPE WebKit 2.54 with WPEPlatform. Video goes on a plane only with WebKit's hole-punch quirk
  `tvbian`, which hands the decoded frames to the embedder; without it, the GPU draws the video.

## Build and test

```sh
cmake -S . -B build -G Ninja -DBUILD_TESTING=ON
cmake --build build
build/qtwpewebkit-demo https://wpewebkit.org
tests/run.sh build               # each test against QtWebEngine and QtWpeWebKit
```

Needs Qt 6 (Widgets, OpenGLWidgets, WebChannel), EGL, GLES 2, Wayland and GStreamer's video library.
The tests run in `cage`, a headless Wayland compositor, and against QtWebEngine where it is
installed; `run.sh` fails when QtWpeWebKit fails a test that QtWebEngine passes or has no build of.
