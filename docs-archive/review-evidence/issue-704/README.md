# Desktop study rails (#704)

1280 x 800 screenshots from the real built site, with external requests blocked.

| State | Test | Topic |
|---|---|---|
| ![Ohio state rail](state-1280.jpg) | ![Test rail](test-1280.jpg) | ![Topic rail](topic-1280.jpg) |

| Results | Securities |
|---|---|
| ![Topic-score rail](results-1280.jpg) | ![Securities section rail](securities-1280.jpg) |

The state rail uses the existing on-page links, cross-exam switch and official-source links, with a compact summary of the existing verified provider/fee/pass/retake values. The same link nodes return to their original positions below 1080px and for print. Test/topic rails use the existing published exam/state/topic registries. Securities rails include only published exam sections.

Validation: study-rail browser checks cover side-by-side geometry, sticky placement after scrolling, 1079/1080 breakpoint behavior, node identity/restoration, keyboard state routing, print restoration, real result drills and centered narrow pages. Separate baseline comparison found identical element geometry and document heights at 390px and 1079px on Ohio, the insurance test and a topic page. Existing results and print regressions pass. No source facts or launch flags are edited.
