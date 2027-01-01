# 132 — The appearance gate fails by chance for the scan history

Status: done
Phase: PCI-07, correction of [ticket 39](39-visual-regression-gate.md). Size: S. Blocked by: nothing.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## What happened

The [CI run 53163995758](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53163995758) of `51401d383` failed with "view history,
light theme, 390 px: 622 pixels differ, all in the area 330x25 at 30,1058". The runs before and after it passed with the same report code.

## Cause

The second table of the scan history scrolls in a box of its own, and its header has `position: sticky`. The header starts at 1043.34 pixels.
The browser places such a header one pixel too high in some runs. The rows below it do not move.

| Test on Windows, browser 156.0.8078.4 as in the CI, view `history`, light, 390 px | Pictures with the wrong header |
|---|---|
| Capture as before | 19 of 128 |
| Header without `position: sticky`, beside it (the repair) | 0 of 128 |
| Window one pixel lower than the page | 21 of 128 |

- The position of the header in the document is the same in good and in wrong pictures, so the layout does not vary. Only the drawing does.
- The wrong place stays for at least half a second. So the rule "two pictures in a row are equal" does not find it.
- Failures come in groups in one browser process, and many processes have none. A test with few processes proves nothing here.
- Each header cell can be a layer of its own. In the CI run of the first attempt only the second cell was one pixel too high.
- Not the cause: waiting longer, more frames, new layers, and the browser switches for threaded scrolling and for late images.

Not known: which step inside the browser rounds in two ways. It was not read in the source of the browser.

## First attempt: failed

`97fdcf9a3` photographed such a page in a window as high as the page. On Windows this gave 0 of 128 wrong pictures and the same 102 images as
before. On GitHub it failed in [16 of 16 runs](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53171832766): `history`, 390 px,
both themes, always with the same 187 and 184 pixels. The header was still a layer, now always rounded in the wrong way on Linux.
All other gates of that [Linux job](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53171829408) passed.

## Before and after

| | Before | After |
|---|---|---|
| Table headers in the pictures | `position: sticky`, sometimes a layer of their own | `position: relative`, never a layer. The report itself is not changed |
| Tolerance, views, window | | Not changed |
| Reference images | | Six are new, approved by the owner on 2027-01-01, see below |

**Six images change.** In `history`, both themes and three widths, the header was cut at the round corners of its box as a layer. Now it is cut
with the box. 3 to 8 pixels at these corners differ from the former images, by 3 or 4 of 255. The gate allows 2. The new images are those of
[CI run 53173180043](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53173180043). The owner saw and approved them on 2027-01-01, and `2eef53547` has them alone. Without a layer these pixels cannot stay, and a layer is the cause.

## Checks

- Windows, browser of the CI: 64 pictures from eight processes are one image. Of the 102 images only the six of `history` change.
- Linux in WSL, browser 147.0.7727.15: 12 pictures of each of the six are one image. In the other 96 no new difference from the approved images.
- The self-test of the gate finds its planted changes. Planted into `history` by hand: a header one pixel lower, and a side bar of `99vh`. Both are found.
- `tests/test_report_appearance.py`.
- GitHub, `f7653ad86`, before the new images: [16 of 16 runs](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53173183239) named the same six images with the same numbers of pixels.
- GitHub, `2eef53547`: [16 of 16 runs](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53175300672) of the gate passed on four runners, with the self-test in each. The full
  [offline CI](https://github.com/romanoff5/piarun-cloud-security/actions/runs/53175296533) passed on both systems.

## Limits

A view that scrolls a table cannot be photographed in this way. A lost `position: sticky` is not seen by the gate; it was not seen before either.

## Rollback

Revert the commit. The gate fails by chance again.
