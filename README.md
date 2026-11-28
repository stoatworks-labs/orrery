# Orrery

> **AI-assisted project.** This codebase was created with [Claude](https://claude.com/claude-code)
> (Anthropic), directed and reviewed by a human author. The motion is verified
> numerically by an offline harness that drives the real plugin class in a
> headless GL context: it renders frames and measures where every shape actually
> landed against an independent prediction, across five paths and four aspect
> ratios, and checks each mask mode on the rendered picture separately (see
> [Status](#status)). Both plugins load and run in Resolume Arena: the shipped
> Windows build goes through a real Arena 7.27.1 at every release, on software
> rendering and on a machine with no sound device, and v1.0.10 is the first to
> have run in Arena on macOS (7.29, driven by its REST API), where it turned up
> two bugs no offline check could see. Check it in your own rig before you
> trust it in a show.

Primitive shapes moving on deterministic paths, for [Resolume](https://resolume.com)
Arena and Avenue, as a pair of FFGL plugins. They're for quick animated masks, and
for chroma animations driving a pixel map, where you want the chase to land on the
beat and still be on it at the end of the night.

**Video:** [What it does, in 45 seconds](https://www.youtube.com/watch?v=4VJWYmGRwk8)

The [project page](https://stoatworks-labs.com/software/orrery/) has the downloads, the [user guide](https://stoatworks-labs.com/software/orrery/guide/), the video and the [browser demo](https://orrery-demo.stoatworks-labs.com/).

![Shapes on a Lissajous path, hue spread across the set](docs/hero.png)

<sub>Twelve circles on a 3:2 Lissajous, hue spread across the set. Rendered by
`ortest`, the offline harness.</sub>

<!-- downloads:start -->

## Download

**[v1.0.10](https://github.com/stoatworks-labs/orrery/releases/tag/v1.0.10)** — prebuilt for macOS, Windows and Linux. Pick your platform:

<details>
<summary><b>macOS</b> — Universal (Apple Silicon + Intel)</summary>

| Build | Download | Size |
| --- | --- | --- |
| Universal (Apple Silicon + Intel) · .dmg disk image | [`orrery-1.0.10-macos-universal.dmg`](https://github.com/stoatworks-labs/orrery/releases/download/v1.0.10/orrery-1.0.10-macos-universal.dmg) | 518 KB |
| Universal (Apple Silicon + Intel) · .zip archive | [`orrery-macos-universal.zip`](https://github.com/stoatworks-labs/orrery/releases/latest/download/orrery-macos-universal.zip) | 450 KB |
| Universal (Apple Silicon + Intel) · .zip archive (OpenFX — Resolve, Vegas, Nuke) | [`orrery-ofx-macos-universal.zip`](https://github.com/stoatworks-labs/orrery/releases/latest/download/orrery-ofx-macos-universal.zip) | 254 KB |

</details>

<details>
<summary><b>Windows</b> — x64</summary>

| Build | Download | Size |
| --- | --- | --- |
| x64 · .exe installer | [`orrery-1.0.10-windows-x86_64-setup.exe`](https://github.com/stoatworks-labs/orrery/releases/download/v1.0.10/orrery-1.0.10-windows-x86_64-setup.exe) | 275 KB |
| x64 · .zip archive | [`orrery-windows-x86_64.zip`](https://github.com/stoatworks-labs/orrery/releases/latest/download/orrery-windows-x86_64.zip) | 286 KB |
| x64 · .zip archive (OpenFX — Resolve, Vegas, Nuke) | [`orrery-ofx-windows-x86_64.zip`](https://github.com/stoatworks-labs/orrery/releases/latest/download/orrery-ofx-windows-x86_64.zip) | 79 KB |

</details>

<details>
<summary><b>Linux</b> — x64</summary>

| Build | Download | Size |
| --- | --- | --- |
| x64 · .zip archive (OpenFX — Resolve, Vegas, Nuke) | [`orrery-ofx-linux-x86_64.zip`](https://github.com/stoatworks-labs/orrery/releases/latest/download/orrery-ofx-linux-x86_64.zip) | 721 KB |

</details>

All builds, checksums and release notes: [github.com/stoatworks-labs/orrery/releases](https://github.com/stoatworks-labs/orrery/releases).

macOS builds are signed and notarised and open normally. The Windows builds are unsigned, so SmartScreen warns once.

<!-- downloads:end -->

## OpenFX — Resolve, Vegas, Nuke, Natron

The same effect also builds as an OpenFX plugin, so it runs in DaVinci Resolve
(Edit and Color pages, and Fusion), Vegas Pro, Nuke and Natron. It's the same
motion, because the OpenFX build links the same Motion.cpp the harness measures,
and one bundle carries both plugins: the generator and Orrery Mask.

**Resolve's Fusion page reports the frame rate on the effect but not on its clips.**
The first OpenFX builds read a clip's rate, which Fusion leaves out, and failed
every render there. Now Orrery asks the output clip, the source clip and then the
effect, so in Fusion Free sync runs at the timeline's own rate (checked at 24 and 25
fps). It assumes 24 fps, Resolve's default timeline rate, only where a host reports
no rate at all.

Grab the `orrery-ofx-*` zip for your platform from the release and copy
`Orrery.ofx.bundle` (both plugins are in the one bundle) into the standard OpenFX folder, then restart the host:

```
macOS    /Library/OFX/Plugins/
Windows  C:\Program Files\Common Files\OFX\Plugins\
```


Both plugins are in every download: drop them into
`~/Documents/Resolume Arena/Extra Effects` (or the Avenue equivalent) and restart
Resolume. The macOS builds are Developer ID-signed and notarised, so they load
with no Gatekeeper step; the Windows builds are unsigned, and only the installer
trips SmartScreen (see [docs/UNSIGNED.md](docs/UNSIGNED.md)).

## Two plugins

| | |
|---|---|
| **Orrery** | A generator. Shapes over their own background. |
| **Orrery Mask** | An effect. The same shapes over — or cut into — the incoming clip. |

FFGL resolves one `plugMain` per binary, so a source and an effect are two
bundles rather than one bundle with two entries. Both ship together.

## What it is for

- **Quick animated masks.** Shapes over black, used as a luma mask, or layered
  with a blend mode, or applied directly to a clip with `Orrery Mask`.
- **Chroma animations for pixel mapping.** Point Resolume's pixel mapper at a
  composition running Orrery and the shapes become the lights. `Grid` lays shapes
  out on a fixture grid, `Hue Spread` gives every one its own colour, and `Sync`
  locks the whole chase to the track.

## Why the motion never drifts

An instance's placement is a **pure function of (index, phase)**. Nothing is
integrated frame by frame, so nothing accumulates error and nothing slows down
when the show gets heavy, which matters when the output is driving a lighting
rig rather than a screen.

The same property is why beat sync costs nothing extra: phase is just a number,
so `Sync` swaps the host clock for the host's bar position and the shapes lock to
the track with no separate code path. Set it to `Manual` and the Phase parameter
becomes the only driver, so you can hand it to Resolume's own BPM-synced
animation, a keyframe or a MIDI fader.

Phase is carried in double precision, and each path takes only the part of a
turn it needs before anything becomes a float. That matters more than it
sounds: Resolume's clock doesn't start when you open it (Arena 7.29 on macOS
was at 88,113 s a minute after launch), and up to v1.0.9 a float phase that
big could only step in thousandths of a cycle, which is coarser than a frame's
travel, so the shapes juddered, worse the longer the machine had been up.

## Audio

The **Audio** group (FFGL only, as OFX hosts have no audio analysis) takes
Resolume's FFT directly: pick an audio source on the `Audio` parameter, and
every shape gets its own slice of the spectrum, low frequencies first.
`Audio Size` grows each shape with its band; `Audio Bright` fades quiet shapes
towards nothing. On a `Grid` with `Audio Bright` up, the shapes *are* a
spectrum analyser. And because the bands arrive per instance, it does the one
thing Resolume's own per-parameter audio link can't: that link moves one slider
for the whole plugin, and this moves sixty-four shapes independently.

The bands are smoothed fast-up, slow-down (~150 ms release), so a hit lands
the frame it happens and dies away like a meter rather than flickering.

## Shapes

![The eight primitives](docs/shapes.png)

Circle, Square, Triangle, Hexagon, Star, Cross, Ring and Bar, each with
**Roundness**, **Outline**, **Stretch**, **Softness** and **Shade**.

`Softness` at zero gives a hard edge, which is what you want for pixel mapping: a
feathered edge means a fixture sitting on the boundary reads a half-brightness
colour that was never in the design.

`Roundness` sets corner rounding on everything except **Ring**, where it sets the
ring's thickness.

`Shade` lights the shape as though it had been inflated, with **Light** setting
where the light comes from (one full turn over the slider, with a quarter of the
way up being straight down from the top). The normal is read out of the same
distance field that draws the shape, so on a **Circle** it's exactly a sphere; the other
primitives round the way their own field says they should, which makes a **Star**
faceted and a **Triangle** barely domed at all. It's off by default, and a shape
with `Shade` at zero renders exactly as it did before the control existed.

## Paths

![The five paths](docs/paths.png)

| Path | What it does |
|---|---|
| **Orbit** | A circle. With Spread up, a chase around it. |
| **Lissajous** | Two frequency ratios. Whole-number ratios close and repeat; a ratio slightly off a whole number precesses, so the pattern stays interesting for hours. |
| **Drift** | Travel at a heading, wrapping at the edges. Wipes, bars crossing a rig. |
| **Bounce** | Reflection off the frame edges. Scatter detunes the axes per shape for independent wandering. |
| **Grid** | Fixed positions on a grid. The animation is the pulse — made for pixel mapping onto a fixture layout. |

**Spread** distributes the instances along the path in phase, which is what turns
a clump into a chase. **Scatter** blends that even spread towards a hashed one,
from metronome to swarm.

## Mask modes

`Orrery Mask` adds four ways of combining the shapes with the clip:

| Mode | Result |
|---|---|
| **Over** | Shapes drawn on top, in their own colours. |
| **Reveal** | The clip shows **only** where the shapes are. |
| **Hide** | The clip shows **everywhere except** the shapes. |
| **Colourise** | The clip, tinted by the shape colour, inside the shapes. |

Colourise needs a **Colour Mode** other than White to do anything visible:
against a white shape colour it's arithmetically identical to Reveal.

## Presets

The **Preset** control at the bottom of both plugins holds six factory
motions: *Orbiting Dots* (the defaults, named), *Scanner Bar*, *Grid Chase*,
*Breathing Ring*, *Star Confetti* and *Lissajous Trace*. Picking one copies its
values into the sliders. It leaves Sync, Phase, Centre, Seed, Mask Mode and Mix
alone.

**Resolume's own preset menu** (the dropdown at the top of each plugin's panel)
carries the same six, which also set the Preset control so the two agree, and
a few that only it has:

| Preset | In | What it is |
|---|---|---|
| **Spotlight** | both | One big soft circle wandering a slow Lissajous. With Mask Mode on Reveal it's a spotlight on the clip, on Hide a hole in it. |
| **Dots Over Layers** | Orrery | The default orbit with no background, over whatever is on the layers below. |
| **Confetti Over Layers** | Orrery | Star Confetti with no background. |

There is nothing to install. The first time Arena or Avenue loads either plugin
it writes both sets into `Documents/Resolume Arena/Presets/Sources/SW Orrery/`
and `Presets/Video Effects/SW Orrery Mask/`, before Resolume reads those
folders, so they're there on the first launch. They're ordinary Resolume
presets: the plugin only ever replaces one it wrote and you haven't changed, so
an edited preset keeps your edit and a deleted one stays deleted. Delete the
folder to get them back, or set `STOATWORKS_ARENA_PRESETS=off` to stop the
plugin writing anything. None of them store Sync, Phase, Centre, Seed, Mask
Mode, Mix or the audio controls, and Shade goes back to off.

The preset XML is committed under `presets/arena/` and compiled into the
plugin. Its source is `presets/arena.json` (generated from `source/Presets.h`
by `tools/arena_presets_table.py`) and `presets/arena-extra.json`, built by
`stoatworks-backend/resolume-presets`.

## Build

```bash
git clone --recursive https://github.com/stoatworks-labs/orrery
cd orrery
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
cmake --install build      # straight into Resolume's plugin folder
```

You'll need CMake 3.15+ and a C++17 compiler. The Resolume FFGL SDK comes in as a
submodule; on Windows, GLEW comes from vcpkg.

## Status

**Measured offline, and checked in a real Arena at every release.**
`tools/verify.sh` builds universal, checks both bundles with `lipo` and `nm`,
then renders actual frames and measures them:

| Check | What it proves |
|---|---|
| `ortest --motion` | 47 instances landed within 1.5 px of an independent prediction, across 5 paths and 4 aspect ratios |
| `ortest --round` | circles stay round to 0.00% and correctly sized to 0.01%, at 1:1, 16:9, portrait and 2.39:1 |
| `ortest --mask` | each of the 4 mask modes does what it says, measured inside a shape and outside it |
| `ortest --late` | at 1 s, at Arena's clock (88,113 s) and at ten days, the phase is the clock times the speed to a millionth of a cycle, in Free and Bar sync, and every path, the spin and the hue cycle land where they should to 1e-4 of the frame; with a float phase, as v1.0.9 had it, they miss by up to 2% of the frame and the check fails |
| `ortest --alpha` | the source writes straight alpha: a white background at 50% is white at alpha 128, every partly lit pixel of a soft white shape stays white, and an opaque frame is byte for byte what it was; premultiplied output, as v1.0.9 wrote it, fails |
| `tools/sweep.py` | all 46 parameters change the picture — no dead controls |

**In Resolume Arena 7.29 on macOS** (an M4 Max, driven by its REST API),
v1.0.10 loads, all sixteen presets are listed in Resolume's own menu and recall
exactly, and the source's transparency was measured off the composition: a
white background at 50% and 25% over black reads 128 and 64, where v1.0.9 read
64 and 16.

Separately, the shipped Windows build is loaded into Resolume Arena 7.27.1 at
every release, on a virtual machine with software rendering, through the
plugin-bench gate. v1.0.10 passed all 15 of its checks that can run there (the
2 skipped are the audio controls, for want of a sound device). 42 of the
source's controls and 41 of the Mask's moved the picture; Shade and Light on
both, and the Mask's Opacity, moved it by less than that machine's noise, so the
gate left them inconclusive. All sixteen presets were written on first launch
and recall exactly there too.

What that **doesn't** cover: the Windows check runs on software rendering, so
it says nothing about an NVIDIA or AMD driver, and that machine has no sound
device, so the three audio-driven controls are unverified. The judder was found
by arithmetic, not by eye: nobody has watched the motion on a big clock in
Resolume. I haven't reviewed how the parameter groups land in Resolume's
inspector, and whether `Bar` sync locks against a real transport still needs a
real transport.

## Diagnostics

A shader that won't compile looks, from the outside, just like a plugin
that does nothing. If that happens:

    ~/Library/Logs/orrery/orrery.YYYY-MM-DD.log

<!-- attributions:start -->
This project is built on other people's work — see [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
<!-- attributions:end -->

## Licence

MIT — see [LICENSE](LICENSE).

The distance functions are the standard analytic forms derived and published by
[Inigo Quilez](https://iquilezles.org/articles/distfunctions2d/); the
normalisation constants, and everything else here, are this project's own.
