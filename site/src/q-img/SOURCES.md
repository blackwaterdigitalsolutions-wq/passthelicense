# Question images (#1164)

Images shown above a question. A bank row names one in its `Image` column (with `Image Alt`);
the build copies only the files a built question uses to `/assets/q-img/`.

## Rules
- File names: lower-case letters, digits and dashes, ending in .svg (preferred), .png or .webp.
  Example: `stop-sign.svg`. Name signs by what they are, not by question ID.
- At most 100 KB per file. The validator and the build both stop on a missing or oversized file,
  or on a row with an image and no alt text.
- Alt text describes what is shown without giving away the answer
  ("Red eight-sided sign with white border", not "Stop sign" when the question asks what it means).
- Add the image file in the same PR as the rows that use it, and list it below.

## Sources
Road sign artwork comes from the FHWA Standard Highway Signs (SHS) files for the MUTCD 11th edition:
https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/index.htm
The MUTCD is a U.S. government work in the public domain (17 U.S.C. 105; FHWA MUTCD FAQ:
https://mutcd.fhwa.dot.gov/knowledge/faqs/faq_general.htm). Caveats from research #1162:
- Convert any live text in an SVG to outlines (commercial highway fonts have their own licenses).
- Signs found only in a state's own manual are state works; do not use them unless the state allows it.
- Note the SHS sign code for each file (for example R1-1 for STOP).

| File | Sign code | Source file |
|---|---|---|
| all-way-plaque.svg | R1-3P | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R01-03P All-Way (plaque) 30x12.svg |
| be-prepared-to-stop.svg | W3-4 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W03-04 Be Prepared to Stop 30x30.svg |
| bicycle-warning.svg | W11-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W11-01 Bicycle 30x30.svg |
| center-lane-left-turn-only.svg | R3-9b | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R03-09b Two-Way Left Turn Only (post-mounted) 24x36.svg |
| cross-road.svg | W2-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W02-01 Intersection Warning - Crossroad 30x30.svg |
| curve-advisory-speed.svg | W1-2R + W13-1P | Composite: curve-warning.svg above advisory-speed-plaque.svg |
| curve-warning.svg | W1-2R | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W01-02R Horizontal Alignment - Curve 30x30 2024.svg |
| deer-crossing.svg | W11-3 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W11-03 Large Animal - Deer 30x30.svg |
| detour-ahead.svg | W20-2 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W20-02 Detour (with distance) Ahead 30x30.svg |
| divided-highway-begins.svg | W6-1 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W06-01 Divided Highway 30x30.svg |
| divided-highway-ends.svg | W6-2 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W06-02 Divided Highway Ends 30x30.svg |
| do-not-enter.svg | R5-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R05-01 Do Not Enter 30x30.svg |
| do-not-pass.svg | R4-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R04-01 Do Not Pass 24x30.svg |
| double-arrow.svg | W12-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W12-01 Double Arrow 24x24.svg |
| emergency-stopping-only.svg | R8-7 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R08-07 Emergency Stopping Only 30x24.svg |
| ev-charging-sign.svg | D9-11B | 2024_SHS_Release_6-Signs_Vector_Graphics.zip: D09-11b Electric Vehicle Charging 18x18.svg |
| flagger-ahead.svg | W20-7 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W20-07 Flagger 30x30.svg |
| gas-sign.svg | D9-7 | 2024_SHS_Release_6-Signs_Vector_Graphics.zip: D09-07 Gas 24x24.svg |
| hill.svg | W7-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W07-01 Hill 30x30.svg |
| hospital-sign.svg | D9-2 | 2024_SHS_Release_6-Signs_Vector_Graphics.zip: D09-02 Hospital 24x24.svg |
| interstate-shield.svg | M1-1 | 2024_SHS_Release_5-Guide_Signs_Vector_Graphics.zip: M01-01 Interstate Route (1, 2 digits) 24x24.svg |
| keep-off-median.svg | R11-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: R11-01 Keep Off Median 24x30.svg |
| keep-right-except-to-pass.svg | R4-16 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R04-16 Keep Right Except to Pass 24x30.svg |
| keep-right.svg | R4-7 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: R04-07 Keep Right 24x30.svg |
| lane-ends.svg | W4-2R | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W04-02R Lane Ends 30x30.svg |
| left-or-straight-lane.svg | R3-6L | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R03-06L Optional Movement Lane Control - Thru and Turn 30x36.svg |
| left-turn-only-lane.svg | R3-5L | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R03-05L Mandatory Movement Lane Control - Turn Only 30x36.svg |
| lights-on-with-wipers.svg | R16-5 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: R16-05 Lights On When Using Wipers 24x30.svg |
| low-clearance.svg | W12-2 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W12-02 Low Clearance Advance 30x30.svg |
| max-min-speed-limit.svg | R2-4a | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R02-04a Combined Maximum and Minimum Speed Limits 24x48.svg |
| merge.svg | W4-1R | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W04-01R Merge 30x30.svg |
| narrow-bridge.svg | W5-2 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W05-02 Narrow Bridge 30x30.svg |
| no-left-turn.svg | R3-2 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R03-02 Movement Prohibition - No Left Turn 24x24.svg |
| no-parking.svg | R7-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R07-01 No Parking Any Time 12x18.svg |
| no-passing-zone.svg | W14-3 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W14-03 No Passing Zone 40x40x30.svg |
| no-right-turn.svg | R3-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R03-01 Movement Prohibition - No Right Turn 24x24.svg |
| no-straight-through.svg | R3-27 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R03-27 Movement Prohibition - No Straight Through 24x24.svg |
| no-turn-on-red.svg | R10-11 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R10-11 No Turn on Red 24x30.svg |
| no-u-turn.svg | R3-4 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R03-04 Movement Prohibition (No U-Turn) 24x24.svg |
| one-lane-bridge.svg | W5-3 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W05-03 One Lane Bridge 30x30.svg |
| one-way.svg | R6-1R | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: R06-01R One Way 36x12.svg |
| pass-with-care.svg | R4-2 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R04-02 Pass With Care 24x30.svg |
| pedestrian-crossing.svg | W11-2 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W11-02 Pedestrian 30x30.svg |
| railroad-advance.svg | W10-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W10-01 Grade Crossing Advance Warning 30x30.svg |
| railroad-crossbuck.svg | R15-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: R15-01 Grade Crossing (Crossbuck) 24x4.5.svg |
| reduced-speed-limit-ahead.svg | W3-5 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W03-05 Reduced Speed Limit Ahead 30x30.svg |
| reverse-curve.svg | W1-4R | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W01-04R Horizontal Alignment - Reverse Curve 30x30 2024.svg |
| road-closed-local-traffic-only.svg | R11-3 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: R11-03 Road Closed - Local Traffic Only 60x30.svg |
| road-closed.svg | R11-2 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: R11-02 Road Closed 48x30.svg |
| road-narrows.svg | W5-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W05-01 Road Narrows 30x30.svg |
| road-work-ahead.svg | W20-1 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W20-01 Road Work (with distance) Ahead 30x30.svg |
| school-sign.svg | S1-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: S01-01 School 30x30.svg |
| school-speed-limit.svg | S5-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: S05-01 School Speed Limit XX When Flashing 24x48.svg |
| side-road.svg | W2-2R | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W02-02R Intersection Warning - Side Road 30x30.svg |
| signal-ahead.svg | W3-3 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W03-03 Signal Ahead 30x30.svg |
| slippery-when-wet.svg | W8-5 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W08-05 Slippery When Wet 30x30.svg |
| slower-traffic-keep-right.svg | R4-3 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R04-03 Slower Traffic Keep Right 24x30.svg |
| speed-limit-night-plaque.svg | R2-1 + R2-3P | Composite: 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R02-01 Speed Limit 24x30.svg above R02-03P Night Speed Limit (Plaque) 24x24.svg |
| speed-limit-sign.svg | R2-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R02-01 Speed Limit 24x30.svg |
| speed-limit-truck-plaque.svg | R2-1 + R2-2P | Composite: 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R02-01 Speed Limit 24x30.svg above R02-02P Truck Speed Limit (Plaque) 24x24.svg |
| stop-ahead.svg | W3-1 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W03-01 Stop Ahead 30x30.svg |
| stop-here-on-red.svg | R10-6 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R10-06 Stop Here on Red 24x36.svg |
| stop-sign-all-way-plaque.svg | R1-1 + R1-3P | Composite: 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R01-01 Stop 30x30.svg above R01-03P All-Way (plaque) 30x12.svg |
| stop-sign.svg | R1-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R01-01 Stop 30x30.svg |
| t-intersection.svg | W2-4 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W02-04 Intersection Warning - T-Intersection 30x30.svg |
| turn-warning.svg | W1-1R | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W01-01R Horizontal Alignment - Turn 30x30 2024.svg |
| two-hour-parking.svg | R7-108 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R07-108 Parking Allowed (Time Limit, Part-Time) 12x18.svg |
| two-way-traffic.svg | W6-3 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W06-03 Two-Way Traffic 30x30.svg |
| us-route-shield.svg | M1-4 | 2024_SHS_Release_5-Guide_Signs_Vector_Graphics.zip: M01-04 U.S. Route (1, 2 digits) - Independent Assembly Use 24x24.svg |
| winding-road.svg | W1-5R | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W01-05R Horizontal Alignment - Winding Road 30x30.svg |
| workers-ahead.svg | W21-1 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_2-of-2.zip: W21-01 Workers 30x30.svg |
| wrong-way.svg | R5-1a | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R05-01a Wrong Way 30x18.svg |
| yield-ahead.svg | W3-2 | 2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip: W03-02 Yield Ahead 30x30.svg |
| yield-sign.svg | R1-2 | 2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip: R01-02 Yield 18x18x18.svg |

## CDL drawings (#1349)
Our own simplified drawings for the CDL tests, made in code (no AAMVA manual figures traced or copied).
Text uses the reader's own sans-serif system font, not a licensed highway font.

| File | Drawn from |
|---|---|
| placard-explosives-1-1.svg | 49 CFR 172.522 (EXPLOSIVES 1.1, hazard word left off) |
| placard-flammable-gas.svg | 49 CFR 172.532 (FLAMMABLE GAS, Division 2.1) |
| placard-non-flammable-gas.svg | 49 CFR 172.528 (NON-FLAMMABLE GAS, Division 2.2) |
| placard-poison-gas.svg | 49 CFR 172.540 (POISON GAS, Division 2.3) |
| placard-flammable.svg | 49 CFR 172.542 (FLAMMABLE, Class 3) |
| placard-flammable-solid.svg | 49 CFR 172.546 (FLAMMABLE SOLID, Division 4.1) |
| placard-dangerous-when-wet.svg | 49 CFR 172.548 (DANGEROUS WHEN WET, Division 4.3) |
| placard-oxidizer.svg | 49 CFR 172.550 (OXIDIZER, Division 5.1) |
| placard-poison.svg | 49 CFR 172.554 (POISON, Division 6.1) |
| placard-radioactive.svg | 49 CFR 172.556 (RADIOACTIVE, Class 7; the word is required) |
| placard-corrosive.svg | 49 CFR 172.558 (CORROSIVE, Class 8) |
| placard-class-9.svg | 49 CFR 172.560 (CLASS 9) |
| placard-dangerous.svg | 49 CFR 172.521 (DANGEROUS; the word is required) |
| cdl-vehicle-tractor-trailer.svg | Generic combination vehicle side view (49 CFR 383.91 Group A) |
| cdl-vehicle-straight-truck.svg | Generic straight truck side view (49 CFR 383.91 Group B) |
| cdl-vehicle-passenger-van.svg | Generic passenger van side view (49 CFR 383.91 Group C) |
| air-pressure-gauge.svg | Generic 0-150 psi supply pressure gauge (CDL Manual 5.1.9) |
| air-pressure-low-warning.svg | Same gauge reading low with a lit red warning lamp (CDL Manual 5.1.11) |

Placards leave off the hazard word except where it is required (RADIOACTIVE, DANGEROUS), so questions
can ask what the colors, symbol and class number mean. Hazard words are optional on the others (49 CFR 172.519).

## NCLEX hot spot images (#1567)
Drawn for this site (no outside artwork). Hot spot areas are defined in the item JSON, not in the image;
the R and L marks are the client's right and left.

| File | Shows |
|---|---|
| nclex-chest-front.svg | Front view of an adult chest outline: clavicles, sternum and ribs (preview sample, #1567) |
