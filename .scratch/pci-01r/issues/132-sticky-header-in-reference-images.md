# 132 — The appearance gate fails by chance for the scan history

Status: ready-for-human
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
| Capture as before, beside the new one | 12 of 128 |
| The same, in another round | 19 of 128 |
| Header without `position: sticky` | 0 of 128 |
| Window as high as the page (the repair) | 0 of 128 |
| Window one pixel lower than the page | 21 of 128 |

- The position of the header in the document is the same in good and in wrong pictures, so the layout does not vary. Only the drawing does.
- The wrong place stays for at least half a second. So the rule "two pictures in a row are equal" does not find it.
- Failures come in groups in one browser process, and many processes have none. A test with few processes proves nothing here.
- Not the cause: waiting longer, more frames, new layers, and the browser switches for threaded scrolling and for late images.

Not known: which step inside the browser rounds in two ways. It was not read in the source of the browser.

## Before and after

| | Before | After |
|---|---|---|
| Page with a table in a scroll box | Photographed in a window of 900 pixels | The window is first made as high as the page. Elements measured by the window keep their height |
| Page that does not fit into that window | - | The view fails with the size |
| Other pages, menus and dialogs | Photographed in a window of 900 pixels | The same |
| Reference images, tolerance, views | | Not changed |

Rejected: a header without `position: sticky` is as stable, but 4 to 9 pixels at the round corners of the box differ from the six approved images.

## Checks

- All 102 images of the former and the new capture are equal, with the fonts of Windows and with Liberation. Made on Windows, so they are not
  compared with the reference images.
- The view `history` in both themes and three widths: one image each in 12 pictures from two browser processes.
- The self-test of the gate finds its planted changes. Planted into `history` by hand: a header one pixel lower, and a side bar of `99vh`. Both are found.
- `tests/test_report_appearance.py`.
- Open: the gate on GitHub, and its 16 repetitions with the check `appearance` of `.github/workflows/targeted.yml`.

## Limits

`tools/capture_report_screens.py`, a review aid without a gate, still takes its pictures in the former way.

## Rollback

Revert the commit. The gate fails by chance again.
