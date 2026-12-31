# 39 — Visual regression gate

Status: done
Phase: PCI-07. Size: M. Blocked by: nothing; phase PCI-04 is done.
Approval: owner, 2026-12-31, for this ticket only, with the download, the images in Git and the artifact (E-93). Done on 2026-12-31. The other tickets of PCI-07 have no plan yet.
Charter: [PCI programme charter](../../pci-programme/spec.md). [Conditions for every ticket](../spec.md#conditions-for-every-ticket).

## Goal

A changed appearance is noticed before it is released.

## Scope

- Reference images of all views, both themes, 1440, 768 and 390 pixels, from synthetic data.
- Comparison in CI with one fixed browser and font set. `tools/capture_report_screens.py` is the starting point.

Not in scope: redesign.

## Facts (2026-12-31)

- **Views.** The report has one page that shows and hides its parts. `tools/capture_report_screens.py` had seven views. There are 17 kinds of page: also the open navigation, incomplete findings, an empty filter
  result, a resource list, regions, the attack surface of a service and of a service group, the filter menu, and two more dialogs. The pages of about 130 resource types share the layout of two of them.
- **Data.** In the sample report of the browser gate, the attack surface pages and the coverage table of "Execution Details" are empty. Its counters and texts come from the rules, so a new rule would change images.
- **Browser of the CI.** The runners have an installed Chrome (158 on Linux) that changes with their image, without notice. Playwright 1.64.1, pinned here, was made for the headless shell 156.0.8078.4.
- **Fonts.** The styles ask for Inter, Segoe UI and Arial, and no font is bundled. Windows draws Segoe UI, Linux the Liberation fonts in place of Arial. Images of both systems can never be equal.
- **Drawing.** The arrow of a select changes from the third picture on, unless the browser starts with `--disable-partial-raster`.
- **Size.** 102 images have 6.7 MB as PNG without row filters (lossless WebP is larger). Each approved change of all pages adds as much to the history of Git.

## Decisions

| Question | Decision |
|---|---|
| Views | All 17, in both themes and three widths. Pages are photographed whole, menus and dialogs as the screen shows them |
| Data | Fixed synthetic results in a file, with content for the empty pages. Only the look can change an image |
| Browser | The build of the pinned Playwright release, downloaded in the online setup of the CI and checked by SHA-256, as `actionlint` is. No new Python dependency |
| Fonts | The Liberation fonts of Ubuntu 24.04, checked by SHA-256. The browser sees no other font |
| System | Linux only |
| Tolerance | Up to 2 of 255 in a colour channel, for another processor. One other pixel fails |
| Comparison | In the browser itself. An image library would be a new dependency |
| How a difference is shown | View, theme, width, number of pixels and area in the log; approved, new and marked image in an artifact of the run |
| Proof | Each run plants a changed colour, a moved title and a missing icon, and must find them |

## Tests

- A changed colour, a moved element and a missing icon are found; two equal runs give no difference.

## Acceptance

- An approved change replaces the reference image in its own commit.
- The checks of the design system stay.

## Result (2026-12-31)

- The gate `report_appearance` of the offline CI compares 102 images of 17 views, on Linux. [Reference images](../../../docs/design/REFERENCE_IMAGES.md) says what is fixed and how to approve a change.
- The images were made on Ubuntu 24.04 in WSL with the fixed browser and fonts. GitHub's Linux runner, another computer, draws them without a difference: [CI run](https://github.com/romanoff5/piarun-cloud-security/actions/runs/52977843627), green on Linux and Windows.
- A trial with a real change: the border colour of the badge "Good" in the dark theme, changed by 3 of 255 in red, gives 15 failures. Each names view, theme and width. No image of the light theme fails.
- The self-test in each run finds a changed colour, a title moved by one pixel and a missing icon, in both themes, and no difference between two equal runs.
- The checks of the design system are unchanged. `tools/capture_report_screens.py` uses the same list of views and stays a review aid.

**Limits:** one AWS sample; no print view, SQLite page buttons or other providers. The upload of the images after a failed run has not happened yet; only the workflow validator has checked it.

## Rollback

Revert the commit; nothing else depends on it.
