# orrery — orientation for another LLM (or a newcomer)

**What it is:** primitive shapes moving on deterministic paths, as **two** FFGL
2.1 plugins for Resolume Arena/Avenue. `Orrery` is a source that draws shapes
over its own background; `Orrery Mask` is an effect that draws them over — or
cuts them into — the incoming clip. C++17 + GLSL 4.1, CMake, universal macOS
`.bundle` and a Windows `.dll`. Public, MIT, `github.com/stoatworks-labs/orrery`.

It exists for two jobs, and nearly every design decision below is downstream of
the second one:

- **Quick animated masks.** Shapes moving over black, used as a luma mask or
  layered with a blend mode.
- **Chroma animations for pixel mapping.** The composition *is* the fixture
  layout, Resolume's pixel mapper samples it, and the shapes are what the lights
  do. That is why a chase must not drift, why Grid exists, and why a hard edge is
  reachable.

`CLAUDE.md` is the command reference — build, install, verify. This file is the
*why*: read it before touching the motion, the coordinate conventions, or the
blend state.

---

## The one idea

**An instance's placement is a pure function of (index, phase).**

There is no simulation state anywhere: no velocity that gets integrated, no
"previous position", no feedback texture. A bounce is a triangle wave, not a
collision test. A drift is a wrap, not an accumulation.

Four things follow, and all four are the reason it is written this way:

- **It cannot drift.** Integrate a velocity a frame at a time and the speed of
  the motion is whatever the host's frame rate happened to be — and Resolume's
  frame rate drops when the show gets heavy. For a generator whose output is
  driving a lighting rig, a chase that slows down when the projection load goes
  up is not a cosmetic problem, it is the lights coming apart from the music.
- **Beat sync is free rather than bolted on.** Phase is just a number. Give it
  the host clock and the shapes free-run; give it the host's bar phase and they
  lock, with no second code path and nothing to resynchronise.
- **Any frame renders on its own.** `ortest` renders phase 3.25 cold. Nearly
  every test depends on it.
- **Resolution independence is free rather than fought for.**

### What falls out of it

**The motion is C++ only — there is no GLSL mirror, and that is the point.**
Downpour has to carry its rain maths twice, marked `//= mirrored` on both sides,
with a test whose only job is catching the two copies drifting apart. It has to,
because a cell is a function of *every pixel*. Orrery's maths is per *instance*
and there are at most 64 of those, so it is solved once each on the CPU and
uploaded as two `vec4` uniform arrays. One copy, no mirror, no drift, and a
harness that tests the real thing.

If the instance count ever needs to reach into the thousands, *that* is when to
reconsider — and the answer would be a buffer texture, not a second copy of the
maths in GLSL.

**Per-pixel maths is the exception, and there is now more of it.** Anything
evaluated per *pixel* rather than per instance does have to exist twice, because
the OpenFX build rasterises on the CPU and has no shader to borrow: the distance
functions (`shapeDistance` in `source/ofx/OrreryOFX.cpp`, against the GLSL in
`Shaders.cpp`) were the first, and the **Shade** normal and lighting added for
issue #7 are the second. Both copies are marked as such. `--motion` will not
catch them drifting — it measures where a shape landed, not what its interior
did — so a change to either has to be made to both by hand, and the browser demo
carries the GLSL a third time (`demo/tools/check_shaders.py` is what enforces
*that* one, byte for byte).

---

## The traps

Ordered by how much time they will cost you.

**☠️ Resolume's clock is huge, and phase is that clock times the speed.** Arena
7.29 on macOS sent `SetTime` 88,113 s a minute after it launched; its clock
does not count from launch. At the default speed that is a phase of about
13,000 cycles, and up to v1.0.9 the phase reached the motion as a float, which
steps in thousandths of a cycle there: coarser than a frame's travel, so every
shape juddered, worse the longer the machine had been up, and the spin handed
the shader tens of thousands of radians to take the sine of. The harness pins
the phase near zero, so nothing offline saw it. Since v1.0.10 `CurrentPhase`
and `MotionParams::phase` are doubles, and every periodic use is wrapped to
whole turns in double before it becomes a float (`Turns` in Motion.cpp). A new
term driven by phase goes through `Turns` too, and gets a line in
`ortest --late`, whose `--late-negative` (the phase rounded to a float) must
fail.

**☠️ Arena reads a SOURCE's output as straight alpha, and an EFFECT's as
premultiplied.** Measured in 7.29 on 2026-11-28. Everything here blends
premultiplied, which is right for *Orrery Mask*. The *Orrery* source wrote the
same thing up to v1.0.9, so anything partly transparent was dimmed by its own
alpha twice: a white background at 50% over black read 64 in Arena, not 128.
The source now draws into its own buffer and `kResolveFragmentShader` divides
the alpha out on the way to the host. `ortest --alpha` checks it off the
plugin's output (its negative skips the resolve and must fail); an opaque
frame is byte for byte what it was.

**Two coordinate conventions, and mixing them up is invisible at 1:1.** Paths are
placed in **frame space** — 0..1 across the raster on each axis, y down — so a
full-size orbit sweeps the whole of a 16:9 frame instead of leaving dead bars at
the sides, which is what you want when the frame *is* the LED rig. Shapes are
sized in **short-edge fractions**, so a circle is round. Those are the same
number only on a square render. Get it wrong and a square test looks perfect
while every real output draws ellipses. `ortest --round` exists solely for this,
and it checks both the roundness *and* the size — because sizing off the wrong
edge gives a perfectly round circle of entirely the wrong diameter, which the
roundness test alone would pass.

**`sdStar5` comes out positive inside.** Every other distance function here is
negative inside, and everything downstream — the outline's `abs()`, the feather's
`smoothstep`, the coverage — assumes it. Left alone, the star renders as a solid
quad with a star-shaped hole in it: a striking picture, and completely wrong. It
is negated at the end of the function. This was caught by *looking at*
`ortest --shapes`, not by any assertion, which is why that contact sheet is
worth regenerating whenever a shape changes.

**An evenly spread chase is periodic in phase with period 1/N.** With Spread at 1
and 14 instances, advancing Phase by exactly 0.5 moves instance *i* onto where
instance *i+7* was — and since they are all the same colour, the frame comes back
**pixel-identical**. A sweep of 0, 0.5, 1 therefore reports a perfectly working
Phase slider as dead, at the two values anyone would reach for first. This cost
a genuine "is the plugin broken?" moment. `tools/sweep.py` uses 0, 0.137, 0.611,
1 and says why.

**Most parameters are supposed to do nothing in the default configuration.**
`Ratio X` is Lissajous only, `Direction` is Drift only, `Grid Columns` is Grid
only. `Roundness` and `Spin` are invisible on a **circle** — a rotated circle is
the same circle. `Seed` feeds hashes nothing consumes until `Scatter` or `Size
Variation` is up. `Colour` is ignored on Colour Mode White, and White and Solid
are identical while the swatch is still white. `Blend` needs shapes that overlap
at partial opacity — over black, three non-overlapping white shapes are white in
all three modes. Every one of these is a false failure waiting to happen, which
is what `sweep.py`'s `CONTEXT` table is for.

**A ranged parameter cannot have a ranged default.** `SetParamInfo` clamps an
`FF_TYPE_STANDARD` default into 0..1 *before* returning, and `SetParamRange` can
only be called afterwards. There is no `SetParamDefault`. So every host parameter
here is 0..1 and the conversions live in `Controls.cpp`. A default heading of 90
degrees would silently become 1.

**Option parameters do NOT hold 0..1.** They hold the element value the operator
chose — 0, 1, 2… — so they are read through `Option()`, which rounds and clamps.
A stale composition naming an element that no longer exists is the reason for the
clamp.

**The effect has no FBO, on purpose, and the source has exactly one, which is
not an `FFGLFBO`.** The source's one is the resolve buffer in the trap above:
plain `glGenFramebuffers`, allocated with the texture and framebuffer bindings
saved and put back by hand, resized only when the output size changes. Every
mode of the effect — including Reveal and Hide, which look like they need a
mask buffer — is reachable with a background pass and a blend function. Reveal samples the clip *inside the shape
fragment*; Hide draws the clip and punches the shapes out with
`glBlendFunc( GL_ZERO, GL_ONE_MINUS_SRC_ALPHA )`. Reaching for an FBO is the
obvious move and walks straight into two SDK bugs: `FFGLFBO::Release` leaks its
colour texture, and `FFGLFBO::Initialise` allocates under a
`ScopedTextureBinding` whose destructor **clears the binding to 0 rather than
restoring it**, so allocating a buffer silently unbinds the input texture for
exactly the frames on which it was allocated. Orrery never allocates one of
those.

**Every `ffglex::Scoped*` binding clears to 0 on scope exit — it does not
restore.** Which is why the render path uses plain `glUseProgram` and
`glBindTexture` and puts the state back by hand at the end.

**The quad is the only thing being rasterised, so `ShapeBound` is load-bearing.**
A shape that reaches past its own quad is not clipped in a way that looks like
clipping — it loses a corner, and a lost corner on a rotating square reads as the
shape *wobbling*. Erring high costs a few hundred pixels of overdraw per
instance, so the bounds are the true extents rounded up, plus margin for the
outline and the feather.

**The antialiasing width comes from the distance *before* the outline's
`abs()`.** `abs()` creases the field at d = 0, which is the centre line of the
stroke, and `fwidth()` of a crease spikes — putting a dark seam straight down the
middle of every outline.

**`FFGLShader::Set` has no integer-vector overload and reaching for the float one
is silent.** `Set( name, someInt, someInt )` against an `ivec2` resolves to the
`(float,float)` overload and issues a `glUniform2f` against an integer uniform: a
`GL_INVALID_OPERATION` that leaves the uniform at zero with nothing anywhere the
plugin can see. Every uniform here is `float`, `vec2`, `vec3`, `vec4` or a single
`int`. The instance arrays go through a raw `glUniform4fv` on a `FindUniform`
location.

**The GLSL declares `Xform[64]` as a literal**, because the shader is a plain
string. `Orrery.cpp` carries a `static_assert` that `kMaxInstances` is still 64,
so raising one without the other is a build error rather than a uniform-array
overrun.

**The plugin registers itself from a file-scope constructor.** `CFFGLPluginInfo`
is never referenced by name, so in a **STATIC** archive the linker may drop the
whole translation unit — giving a bundle that loads, exports `plugMain`, and
reports that it contains no plugins. `orrery_core` is an **OBJECT** library, and
`SourcePlugin.cpp` / `EffectPlugin.cpp` are listed **directly** in their own
`MODULE` targets. Putting either in the shared library would register both
plugins into both bundles.

**Beat sync recovers a bar count without keeping one.** The host gives a tempo
and a position *within* the current bar, and never says which bar. A counter
would be state. So: the clock estimates how many bars have passed, `barPhase`
gives the exact position inside one, and `round( estimate − barPhase )` is the
integer that reconciles them. Continuous across the bar line, and exact even if
the clock estimate is off by up to half a bar. It can name the wrong *absolute*
bar if the transport did not start at zero, which is invisible because the
animation repeats.

**`flat`, `active`, `filter`, `input`, `output`, `sample` and `common` are GLSL
reserved words**, and a shader that will not compile surfaces only at runtime, as
"the plugin does nothing". That is what `Diag` is for.

**Resolve's Fusion page reports no frame rate on its clips, and a missing property
throws.** Found 2026-10-03 in a real DaVinci Resolve Studio 21.1, on the fleet's
sibling ports (Fusion page: MediaIn → OFX tool → MediaOut, then a render job): the
job failed with "The Fusion composition … could not be processed successfully".
Fusion gives `kOfxImageEffectPropFrameRate` on the effect but on no clip, and leaves
out the clips' unmapped rate and range. The Support library turns a missing property
into a C++ exception (`PropertyUnknownToHost`), and one thrown out of `render` is
`kOfxStatErrMissingHostFeature`: a failed frame. This port read the clip's rate
unguarded, so it failed every frame there.

`framesPerSecond()` in `source/ofx/OrreryOFX.cpp` asks the output clip, the source
clip and the effect, each in its own `try`, and takes the first positive, finite
rate; otherwise 24, Resolve's default timeline rate. In Fusion that is the effect's
rate, which follows the timeline: a raw-API probe plugin read 24 there in a 24 fps
project and 25 in a 25 fps one (2026-10-04). So in Fusion Free sync runs at the
composition's own rate, as the plugin description and the README say. **Read no host
property in an action without a guard**, and never let a clip's frame range bound a
fetch. This port reads no frame range.

Checked against a test host stricter than Fusion, which withholds the effect's rate
too (`ofxprobe --quirks fusion`, a scratch build of resolume-ofx-bridge's probe):
the previous build fails under it with `kOfxStatErrMissingHostFeature`; this one
renders at the 24 fps fallback, byte-identical to a 24 fps host's render and unlike
a 25 or 30 fps one, in the plugin's own context and in General; and a host that
reports a rate gets exactly the output it got before.

**Declare the output frame-varying, or Fusion repeats a generator's first frame.**
`getClipPreferences` calls `setOutputFrameVarying( true )`. Free sync moves the
shapes with the frame's time. Without that declaration a host may treat the output
as fixed while the inputs and parameters hold still. Measured 2026-10-04 in Resolve
Studio 21.1's Fusion page: every fleet generator rendered frames 20-22
byte-identical, none having declared it, and with the declaration they animate.

Orrery's generator was one of them: frozen before, moving after. Its effect, fed by
a MediaIn, was re-rendered every frame either way.

The flag changes no pixels: `ofxprobe` renders byte-identical with and without it,
on a moving sequence, on a still and under `--quirks fusion`.

---

## Checking your work

`tools/verify.sh` runs the lot. The ones that matter check different things:

- **`--motion`** renders real frames and measures where every shape actually
  landed against what `Motion.cpp` said — 47 instances across all five paths and
  four aspect ratios, to within 1.5 px. It exercises the solver, the uniform
  upload, the vertex transform, the aspect correction, the distance function and
  the blend **at once**, and it catches things a mirror test structurally cannot,
  such as the instance array being uploaded off by one. It measures inside a
  window centred on the *prediction*, so a shape that is somewhere else registers
  as an empty window and fails — deliberately, because a nearest-blob search
  would assume the very thing under test.
- **`--round`** is the two-coordinate-conventions trap, above.
- **`--mask`** checks each of the four effect modes on the picture, inside a
  shape and outside it. Its reference clip is *captured* by rendering at zero
  opacity rather than predicted, because predicting it would mean
  reimplementing the UV flip in the test, and a test that reimplements what it
  tests agrees with its own mistakes. Colourise is swept against a **red** shape
  colour, because against white it is arithmetically identical to Reveal and
  would pass whether or not the multiply happened.
- **`sweep.py`** is the only thing that catches a dead control.
- **`--late`** is the big-clock trap, above: the phase, every path, the spin
  and the hue cycle at 1 s, at Arena's clock and at ten days, against the same
  motion with the phase reduced to 0..2 (whole-number ratios and spin make
  every term repeat within two cycles, so the reduced phase is the right
  answer). `--late-negative` must fail.
- **`--alpha`** is the source-alpha trap, above. `--alpha-negative` must fail.

`ortest --shapes` and `--paths` write contact sheets. They assert nothing and are
still worth regenerating after any shape or path change — the inverted star was
found by looking at one.

**In Resolume, by REST, not by its GUI.** Driving the GUI from a session is
unreliable, but Arena's REST API (port 8080) can add either plugin, set every
control and read the composition back. That is how v1.0.10's presets were
checked in Arena 7.29 on macOS, and how the source's alpha was measured (a white
background at 50% and 25% over black: 128 and 64, where v1.0.9 read 64 and 16).
The Windows build goes through the plugin-bench gate in Arena 7.27.1 at every
release; v1.0.10 passed 15, failed 0 and skipped 2 (audio: win-lab has no sound
device), with Shade, Light and the Mask's Opacity inconclusive under that
machine's noise, and its sixteen presets were checked there with the kit's
`check --port 18080`. Still unchecked: how the parameter groups land in the inspector, and
whether Bar sync locks against a real transport.

---

## Things deliberately not done

- **No motion blur, no trails.** Both need history, and history is the one thing
  this design does not have. A trail would be an FBO and a feedback loop, and it
  would take the frame-rate independence with it.
- **No per-instance shape.** One shape kind per plugin instance. Mixing them is
  what a second layer is for, and it would double the branch in the fragment
  shader for something Resolume already composites better.
- **Ring is Circle plus Outline, made explicit.** It earns its place because
  `Roundness` drives its *thickness* — the one shape where that slider means
  something other than corner rounding, and the only reason it is not simply
  dead on a circle.
- **Bounce with Scatter at 0 is a coherent chase, not chaos.** All instances
  share one path and follow each other round it. That is a usable look, and
  Scatter detunes the axes per instance to get the independent wandering people
  picture when they hear "bounce".
- **`Mix` fades the shape layer rather than crossfading the whole effect.** Exact
  at both ends, slightly non-linear in between, because a true crossfade needs
  the framebuffer this plugin deliberately does not allocate.

Related: [downpour](https://github.com/stoatworks-labs/downpour) (the CMake,
harness and Diag patterns came from there), old-cathode, porthole,
resolume-luma-keyer, asciify.

## Factory presets

### The host owns the parameters, and a preset had to learn that

Reported against **vertigo** as its issue #2 and fixed across all seven plugins
on 2026-08-22: choosing a factory preset in Resolume did nothing and the
dropdown snapped straight back to `Custom`.

The pattern was copy-based — `applyPreset` writes the values into `params[]` and
raises `FF_EVENT_FLAG_VALUE` so the host re-reads its sliders — and it rests on
an assumption FFGL never makes. **The host owns parameter state.** It pushes its
own values back down whenever it likes, and nothing obliges it to act on a value
event. Resolume does not: it carries on restating the values it still believes
in, which are the ones from before the preset. Those restatements arrive as
`SetFloatParameter` calls carrying a changed value, so the rule "a covered
parameter changed, therefore the operator has taken over" fired on the host's
own echo, instantly, every time.

Three things now arrive through that one call while a preset is active, and only
the third is a person:

| What arrives | How it is recognised | What happens |
|---|---|---|
| the preset's own values, from a host that honoured the events | matches the preset | ignored — nothing to write |
| the values from *before* the preset, from a host that did not | matches `hostValues[]`, the host's own last word | ignored — writing it would undo the preset |
| a new value from neither | matches neither | written, and the preset falls back to Custom |

`hostValues[]` is the record of what the **host** last sent, which is not what
the plugin is rendering with, and `seedHostValues()` fills it from the defaults
on the first parameter traffic — **before `applyPreset` can run**. Seeding it
afterwards records the preset's own values as the host's opening position, so
the host's very next restatement looks like an edit; that mistake was made once
during the fix and the test caught it.

Two tolerances matter and they are not the same number. `kSame` is **1e-3**, a
host-quantisation allowance rather than a float epsilon — a host that keeps its
parameters shorter than a float hands back a number *near* ours. The pre-existing
"did a covered parameter move?" test below still works to 1e-4, which is why a
value matching the preset is **ignored rather than written**: letting a rounded
copy of our own value into `params[]` would trip that tighter test.

`ortest --presets` drives all three hosts across every preset, with no GL
involved, and runs in `tools/verify.sh`. Against the pre-fix code it fails in
exactly the "ignores value events" column.

`source/Presets.h` is one table of named looks in the host-facing 0..1
parameter space, and it drives **both** builds — the FFGL constructor and the
OFX describe each read it, so a preset cannot drift between Resolume and
Resolve. Element 0 of the dropdown is always **Custom**, which is not in the
table: it means "the sliders are the truth".

The mechanics are deliberately copy-based. Picking a preset copies the table
row into the real parameters — the FFGL side raises `FF_EVENT_FLAG_VALUE` per
changed parameter so the host re-reads its sliders, the OFX side setValues
inside one edit block so undo takes the whole preset back at once. A host that
ignores the events still renders the preset correctly and merely shows stale
knobs. Editing any covered parameter afterwards flips the dropdown back to
Custom — judged by comparing values, not by the change reason, so a host
echoing our own writes cannot un-set the preset.

A preset covers shape, motion, pulse and colour. It leaves alone Sync (the
FFGL build offers beat modes the OFX build cannot, so an index would mean
different things in different hosts), Phase, Centre, Seed, Mask Mode and Mix.
The OFX helpers are null-tolerant because the mask variant has no background
parameters.

Verified by rendering a preset and its hand-set equivalent through the offline
harness and `ofxprobe --edit` (which delivers the set as a real user edit,
with `kOfxActionInstanceChanged`) and comparing byte-for-byte.

## Arena presets

Resolume's own preset menu gets the six factory motions for both plugins and a
few Arena-only ones, written into `Documents/Resolume Arena/Presets/` by the
plugin itself on first load (`source/ArenaPresets.{h,cpp}` and
`cmake/ArenaPresets.cmake`, vendored from `stoatworks-backend/resolume-presets`:
change them there and `sync.sh` them here, never here). They're embedded in
the shared core, so either bundle installs both sets, under one ledger keyed
by OY01. The chain:

- `source/Presets.h` → `tools/arena_presets_table.py` → `presets/arena.json`
  (`--check` fails if they disagree). `keep` is Sync, Phase, Centre, Seed,
  Mask Mode, Mix and the audio controls: no preset stores them. Shade and
  Light aren't in the plugin's table, so an Arena preset resets them.
- `presets/arena-extra.json` holds the Arena-only presets, by hand. Anything a
  preset doesn't name gets the control's default. Mask Mode is kept, so an
  extra can't set it: Spotlight is a spotlight with Reveal, a hole with Hide.
- `arena_presets.py build .` turns both into `presets/arena/**.xml`, which
  CMake embeds. `build . --check` and the table's `--check` are in verify.sh.
- In a running Arena, `arena_presets.py check .` proves every preset is listed
  and recalls exactly, and `shots . --picture <png> --out <dir>` makes a
  contact sheet. Use a scratch composition.

## Notes

`docs/NOTES.md` carries this repo's working notes — current status, decisions
already made, and the traps that have actually bitten. Read it before changing
anything non-obvious. Cross-cutting fleet knowledge lives in
[fleet-notes](https://github.com/stoatworks-labs/fleet-notes).
