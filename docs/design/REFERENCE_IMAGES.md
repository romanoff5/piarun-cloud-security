# Reference images of the report

The CI compares the look of the HTML report with approved images. A change that nobody approved fails the gate `report_appearance`
of the [offline CI](../../.github/workflows/offline.yml).

## What is compared

| | |
|---|---|
| Images | `tests/appearance/images`: 17 views, dark and light theme, 1440, 768 and 390 pixels wide, so 102 images |
| Views | `tools/appearance/views.py`. A view is a kind of page: dashboard, navigation, findings, resource, dialog, and so on |
| Report | Today's templates, scripts and styles with fixed synthetic results, `tests/appearance/results.json`. A new rule or a changed text of a rule changes no image |
| Browser | The build that the pinned Playwright release was made for. The CI downloads it once in its online setup and checks its SHA-256. An installed Chrome is never used |
| Fonts | Liberation Sans and Liberation Mono of the Ubuntu 24.04 package `fonts-liberation`, checked by SHA-256. The browser sees no other font |
| System | Linux only. Windows draws text in another way, so its job does not compare |

**Where the checksum of the browser comes from.** It is trust on first use: no checksum of the publisher was compared. It was
recorded on 2026-12-31 from a download of version 156.0.8078.4 from `cdn.playwright.dev` to the owner's laptop. The CI run
[52977843627](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52977843627) downloaded the same bytes on the same day
over another network. The gate also compares the version that the browser reports. After a change of the browser, write the new date
and source here.

Two images are equal if no pixel differs by more than 2 of 255 in red, green or blue. One other pixel is enough to fail. In each run the
gate also plants a slightly changed colour, a title that moved by one pixel and a missing icon, and fails if it does not find them.

It fails as well if an image is missing, if an image belongs to no view, if a view cannot be opened, and if the browser or a font is
missing or has another checksum.

**Tables in a scroll box.** The scan history has a table that scrolls in a box of its own, and its header has `position: sticky`. On a page
that is higher than the window, the browser draws this header one pixel too high or too low in some runs, and then keeps it there. For such a
page the gate first makes the window as high as the page. Elements that are measured by the window, such as the side bar, keep the height
that they have at 900 pixels. Other pages are photographed as before. See
[ticket 132](../../.scratch/pci-01r/issues/132-sticky-header-in-reference-images.md).

To repeat the gate 16 times on GitHub, start `.github/workflows/targeted.yml` by hand with the check `appearance`.

## When the gate fails

The log names each place, for example `view dashboard, light theme, 768 px: 312 pixels differ, all in the area 24x13 at 40,96`. The run
keeps the artifact `report-appearance` for seven days:

- `differences`: the approved image, the new one, and the different pixels in magenta.
- `new`: the new images under the names of the reference images.

If the change is not wanted, repair the report.

## How to approve a change

1. Look at every image in `differences`.
2. Copy the files of `new` to `tests/appearance/images`.
3. Commit them **in a commit of their own**, after the one that changes the report. Say what changed and who approved it.

The owner approves. To see the result before `main`, push the change as a branch `ticket-NUMBER` and start the workflow by hand.

The images can also be made on Ubuntu 24.04, for example in WSL, with the same browser and fonts:

```
python tools/appearance/environment.py ~/report-browser
python -B tools/verify_report_appearance.py --browser ~/report-browser --update
```

Do not make them with another browser. The gate would fail.

## Changes that need new images on purpose

- **New Playwright release:** it brings another browser. Change `PLAYWRIGHT`, `BROWSER_VERSION` and `BROWSER_SHA256` in
  `tools/appearance/environment.py`. A test fails if you forget it. Replace the images in one commit, without a change of the report.
- **New view:** add it to `VIEWS`. **Removed view:** delete its images, or use `--update`.
- **New results schema:** `python tools/appearance/data.py` makes the synthetic results again.

## Limits

- One sample of AWS. The pages of single resource types and of the other providers are not photographed; they share the layout and the styles.
- Not photographed: print, which `tools/verify_report_design.py` checks, the page buttons of SQLite reports, and native messages of the browser.
- The images show Liberation fonts. Readers on Windows see Segoe UI, on other systems Arial or its replacement.
- A look that is equal but wrong stays unseen. The other checks of the [design system](DESIGN_SYSTEM.md#checks) stay as they are.
