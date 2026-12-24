# Driver permit knowledge test research (issue #1162)

Parent: #1161 (master plan). Research for the driver permit (DMV written test) exam: test facts for all 50 states and DC,
federal sign standard (MUTCD) adoption, and image rights for sign artwork. Machine-readable facts are in
`site/content/permit_exams.json`. Official sources only (state agency, legislature or administrative code, FHWA).
Anything not verified is left null and listed under Gaps for Muse to check.

## Summary table

| St | Questions | Passing | Min permit age | Manual | Official page |
|---|---|---|---|---|---|
| CA | - | 80% | 15 1/2 (provisional permit, under 18, with driver education certificate); 18 for adult permit | California Driver's Handbook (Web edition, page last modified 2025-09-18 (no edition year stated)) | https://www.dmv.ca.gov/portal/driver-licenses-identification-cards/instruction-permits/ |
| TX | - | 70 percent or better | 15 (with classroom portion of driver education) | Texas Driver Handbook (DL-7) (Revised January 2026) | https://www.dps.texas.gov/section/driver-license/texas-learners-license-teen |
| FL | 50 | 40 of 50 (80%) | 15 (learner's license; TLSAE course required) | The Official Florida Driver License Handbook (rev. 08/2023) | https://www.flhsmv.gov/driver-licenses-id-cards/licensing-requirements-teens-graduated-driver-license-laws-driving-curfews/class-e-knowledge-exam-driving-skills-test/ |
| NY | 20 | 14 of 20, including at least 2 of the 4 road sign questions | 16 (Class DJ learner permit); OKTA online test from 15 years 11 months | New York State Driver's Manual and Practice Tests (MV-21) (MV-21 (5/23)) | https://dmv.ny.gov/book/export/html/1551 |
| PA | 18 | 15 of 18 (83%) | 16 | Pennsylvania Driver's Manual (PUB 95) (PUB 95 (4-21)) | https://www.pa.gov/agencies/dmv/driver-services/pennsylvania-drivers-manual/online-drivers-manual/testing |
| IL | 35 | 80% of a minimum of 35 questions | - | Illinois Rules of the Road (2026 (per document title in search results; not opened)) | https://www.ilga.gov/commission/jcar/admincode/092/092010300000800R.html |
| OH | 40 | 75% (30 of 40) | 15 1/2 | Digest of Ohio Motor Vehicle Laws (Ohio Driver Manual) | https://bmv.ohio.gov/dl-gdl.aspx |
| GA | 40 | 15 of 20 on Road Signs and 15 of 20 on Road Rules | 15 | Georgia Drivers' Manual (2023 to 2024 (per cover image)) | https://dds.georgia.gov/book/export/html/33626 |
| NC | - | Knowledge: 80% correct; Road signs: 9 of 12 | 15 (Limited Learner Permit, after approved driver education) | North Carolina Driver Handbook (Revised December 2026) | https://www.ncdot.gov/dmv/license-id/driver-licenses/new-drivers/Pages/driver-license-tests.aspx |
| MI | 80 | 70% (Segment 1 driver education knowledge test) | 14 years 9 months (Level 1 learner's license; Segment 1 driver ed from 14 years 8 months) | What Every Driver Must Know (Rev. 10/2026) | https://www.michigan.gov/sos/license-id/new-drivers-18-older |
| NJ | 50 | 40 of 50 (80%) | 16 (special learner permit with behind-the-wheel driver training); 17 (examination permit without driver training) | New Jersey Driver Manual (2026 (pages marked Revised 4/2026)) | https://www.nj.gov/mvc/license/knowledgetest.htm |
| VA | 40 | All 10 of 10 sign questions, then 24 of 30 general knowledge (80%) | 15 1/2 | Virginia Driver's Manual (DMV 39) | https://www.dmv.virginia.gov/licenses-ids/exams/know-exam |
| WA | 40 | 32 of 40 (80%) | 15 (enrolled in driver training, knowledge test not required); 15 1/2 (without driver training, must pass knowledge test) | Washington State Driver Guide (Plain-text edition copyright 2025) | https://dol.wa.gov/driver-licenses-and-permits/driver-training-and-testing/do-i-need-take-test |
| AZ | 30 | 80% (24 of 30) | 15 1/2 | Arizona Driver License Manual and Customer Service Guide (99-0117) (Revised February 2022 (per print version 99-0117-print.pdf)) | https://azdot.gov/mvd/services/driver-license-ID/permit-test |
| TN | 30 | 80% (24 of 30) | 15 | Tennessee Comprehensive Driver License Manual (Information current as of July 1, 2022 (per manual notice)) | https://www.tn.gov/safety/driver-services/classd/teengdl/knowledge-test-online.html |
| MA | 25 | 18 of 25 (72%) | 16 | Massachusetts Driver's Manual (Class D) (Revised April 2026) | https://www.mass.gov/how-to/apply-for-a-passenger-class-d-learners-permit |
| IN | - | 80% or higher on each section | 15 (enrolled in BMV-licensed driver education); 16 (without driver education) | Indiana Driver's Manual (Published July 2026) | https://www.in.gov/bmv/licenses-permits-ids/learners-permits-and-drivers-licenses-overview/learners-permit/knowledge-exam |
| MD | 25 | 22 of 25 (88%) | 15 3/4 (15 years 9 months) | Maryland Driver's Manual (DL-002) (October 2026 Edition (DL-002 (10-26))) | https://mva.maryland.gov/licenses-ids/prepare-drivers-license-test/knowledge-tests |
| MO | 25 | 20 of 25 (80%) | 15 | Missouri Driver Guide (Revised August 2026) | https://dor.mo.gov/driver-license/issuance/graduated-driver-license/details.html |
| WI | 50 | Knowledge: 40 of 50 (80%); signs: 12 of 15 (80%) | 15 | Wisconsin Motorists' Handbook (BDS126) (2026) | https://wisconsindot.gov/Pages/dmv/teen-driver/yr-frst-lcns/permit.aspx |
| CO | - | 80% or higher | 15 | Colorado Driver Handbook (DR 2337) (DR 2337 (12/05/24), posted as Jan 2025) | https://dmv.colorado.gov/permits-first-time-driver-license |
| MN | - | 80% or higher | 15 | Minnesota Driver's Manual (June 2026) | https://dps.mn.gov/divisions/dvs/license-and-id/regular-class-d-dl/class-d-dl-new-driver-age-18-and-older |
| SC | - | - | 15 | South Carolina Driver's Manual (2026-04 posting has no revision date; 2026-01 posting says Revised 06/2024) | https://dmv.sc.gov/driver-services/drivers-license/beginner-permits |
| AL | - | - | 15 | Alabama Driver Manual (November 2024 (file dated 12-5-24)) | https://www.alea.gov/dps/driver-license/license-and-id-cards/graduated-driver-license |
| LA | 40 | 80% of 40 questions | 15 | Class D & E Driver's Guide (DPSMV2052 (R08/25)) | https://expresslane.la.gov/omv/drivers/personal-driver-s-licenses/permits |
| KY | - | 80% | 15 | Kentucky Driver Manual (Updated 7-23-26 (per file name)) | https://drive.ky.gov/Drivers/Pages/GDLP.aspx |
| OR | 35 | 28 of 35 (80%) | 15 | Oregon Driver Manual (2026-2027) | https://www.oregon.gov/odot/dmv/pages/online_manual/testing.aspx |
| OK | 20 | 15 of 20 (75%) | 15 (must be in driver ed at 15; optional at 16); written test may be taken from 14 (13 1/2 farm) | Oklahoma Driver Manual | https://oklahoma.gov/service/popular-services/written-test.html |
| CT | 25 | 20 of 25 (80%) | 16 | Connecticut Driver's Manual (2023 (Revised March 2023)) | https://portal.ct.gov/dmv/licenses-permits-ids/take-knowledge-vision-test |
| UT | 50 | 80% or better | 15 | Utah Driver Handbook (2026 (includes new 2026 laws effective May 6, 2026)) | https://dld.utah.gov/written-knowledge-test/ |
| IA | 25 | 20 of 25 (80%) | 14 | Iowa Driver's License Manual (Form M1170 07/23/2026 (printed on back page)) | https://iowadot.gov/dmv-services/frequently-asked-questions-dmv |
| NV | 25 | 20 of 25 (80%) | 15 1/2 | Nevada Driver's Handbook (DMV 700) (March 2024) | https://dmv.nv.gov/wtestteens.htm |
| AR | - | - | 14 | Arkansas Driver License Study Guide, Volume 1 (Edition 10, November 2026 (file dated 11/12/2026)) | https://dps.arkansas.gov/law-enforcement/arkansas-state-police/services-programs/driver-examination/ |
| KS | 25 | - | 14 | Kansas Driving Handbook (Non-Commercial Driver's Manual) (AAMVA 09 Model Test Version, revised February 2022) | https://www.ksrevenue.gov/pdf/dlhb.pdf |
| MS | 20 | 16 of 20 (80%) | 15 (must be enrolled in school) | Mississippi Driver's License Manual (Revised December 2024 (file 1.15.2025)) | https://www.driverservicebureau.dps.ms.gov/Drivers/Learners_Permit |
| NM | - | - | 15 | New Mexico Driver Manual (ver 11.19.19 (uploaded Dec 2020)) | https://www.mvd.newmexico.gov/nm-drivers-licenses-ids/drivers-license/apply-for-a-learners-permit/ |
| NE | 25 | 20 of 25 (80%) | 15 (LPD; may apply 60 days early); School Learner's Permit LPE at 14 | Nebraska Class O Driver's Manual (January 2025) | https://dmv.nebraska.gov/dl/learners-permit |
| ID | 40 | 34 of 40 (85%; may miss up to 6) | 14 1/2 (driver training permit); knowledge test taken before licensing, license at 15 | Idaho Driver's Handbook (July 2026) | https://itd.idaho.gov/wp-content/uploads/2026/04/driver_manual.pdf |
| WV | 25 | 19 of 25 (76%) | 15 | West Virginia Driver's Licensing Handbook (Revised 07/2026) | https://webapps.transportation.wv.gov/TWS/DMV/Drivers_Licensing_Handbook.pdf |
| HI | 30 | 24 of 30 (80%) | 15 1/2 | Official Hawaii Driver's Manual (2020 (posted March 2021)) | https://www.honolulu.gov/csd/online-permit-test/ |
| NH | - | 80% | No learner's permit issued; practice driving from 15 1/2 with proof of age | New Hampshire Driver's Manual | https://www.dmv.nh.gov/drivers-licensenon-driver-ids/driver-licensing-testing-requirements |
| ME | 30 | 24 of 30 (80%) | 15 | Maine Driver's License Manual | https://www.maine.gov/sos/bmv/licenses/exam.html |
| MT | - | - | 14 1/2 (in or completed state-approved traffic education); otherwise 15 with completed driver education or 16 without | Montana Driver Manual (Cover says Revised April 2024; file posted as 25-0100M 05.26) | https://mvdmt.gov/new-driver-license/drivers-under-18/ |
| RI | 40 | 70% (stated by CCRI, whose driver ed final exam serves as the DMV knowledge test) | 16 (driver education may start at 15 years 10 months) | Rhode Island Driver's Manual (April 2024) | https://dmv.ri.gov/licenses-permits-ids/permits-tests/new-license-permits |
| DE | 32 | 26 of 32 (81%) | 16 (GDL Level One permit, under 18) | Delaware Driver Manual (July 2026) | https://dmv.de.gov/DriverServices/drivers_license/index.shtml?dc=dr_lic_written |
| SD | - | 80% or higher | 14 | South Dakota Driver License Manual (Revised 11/2024) | https://www.sd.gov/kb_view.do?sys_kb_id=24f07acd87934350e0410f28cebb35a4&sysparm_class_name=kb_knowledge |
| ND | - | - | 14 | Noncommercial Driver License Manual (Class D) 2025-2027 (Revised 2025 (2025-2027)) | https://www.dot.nd.gov/driver/how-apply-learners-permit |
| AK | - | - | 14 | Alaska Driver Manual (Rev. 10/2025) | https://dmv.alaska.gov/credential-services/instruction-permit/ |
| DC | - | - | 16 | DC DMV Automobile Driver Manual (Publication page dated Jan 22, 2024 (manual hosted on issuu)) | https://dmv.dc.gov/service/knowledge-tests |
| VT | 20 | 16 of 20 (80%) | 15 | Vermont Driver's Manual (VN-007) (2025 (cover); VN-007 07/2024) | https://dmv.vermont.gov/licenses/new/learners-permit |
| WY | - | 80% minimum (WYDOT Driver's Licenses rules, Chapter 1) | 15 (regular learner's permit; restricted permit at 14-15 with Highway Patrol approval) | Rules of the Road, State of Wyoming Driver License Manual (2021) | https://www.dot.state.wy.us/home/driver_license_records/driver-license/testing.html |

## State details

### CA - California
- Agency: California Department of Motor Vehicles (DMV)
- Test name: Class C knowledge test (instruction permit)
- Passing: 80%
- Min permit age: 15 1/2 (provisional permit, under 18, with driver education certificate); 18 for adult permit
- Gdl summary: Under 18: hold permit 6 months and practice 50 hours before the drive test
- Manual title: California Driver's Handbook
- Manual url: https://www.dmv.ca.gov/portal/handbook/california-driver-handbook/
- Manual edition: Web edition, page last modified 2025-09-18 (no edition year stated)
- Languages: Handbook PDF in English, Spanish, Vietnamese, Russian, Armenian, Hindi, Punjabi, Chinese, plus ASL video; test languages not listed
- Online test: eLearning alternative only for renewals; permit knowledge test in office, must start before 4:30 p.m.
- Retake rules: Three attempts before reapplying; minors wait 7 days after a failure (not counting day of failure)
- Official page: https://www.dmv.ca.gov/portal/driver-licenses-identification-cards/instruction-permits/
- Sources: https://www.dmv.ca.gov/portal/driver-licenses-identification-cards/instruction-permits/, https://www.dmv.ca.gov/portal/handbook/california-driver-handbook/the-testing-process/, https://www.dmv.ca.gov/portal/handbook/california-driver-handbook/, https://sa.dmv.ca.gov/dmv/ukp.aspx?pid=1&ruleid=2913, https://www.dmv.ca.gov/portal/driver-licenses-identification-cards/preparing-for-knowledge-and-drive-tests/
- Gaps: Question count not stated on any current CA DMV page checked (instruction-permits, testing-process, prepare-for-tests, ukp rule 2913). Night-hours split of the 50 practice hours not verified. Possible lead: DMV research reports at https://www.dmv.ca.gov/portal/file/evaluation-of-the-class-c-driver-license-written-knowledge-tests/ (may be outdated). Languages for the in-office test not verified.

### TX - Texas
- Agency: Texas Department of Public Safety (DPS), Driver License Division
- Test name: Class C knowledge exam (learner license)
- Passing: 70 percent or better
- Min permit age: 15 (with classroom portion of driver education)
- Gdl summary: Phase One: hold learner (or hardship) license at least 6 months before provisional license; driver education required under 25; Impact Texas Drivers course before driving exam
- Manual title: Texas Driver Handbook (DL-7)
- Manual url: https://www.dps.texas.gov/internetforms/Forms/DL-7.pdf
- Manual edition: Revised January 2026
- Languages: Driver ed schools may request English only or English and Spanish exams
- Online test: Knowledge exam may be taken through certain approved driver education courses instead of at a DPS office
- Retake rules: If knowledge and driving exams are not passed on first attempt the application is held 90 days; after 90 days or three failed exams a new application and fee are required
- Official page: https://www.dps.texas.gov/section/driver-license/texas-learners-license-teen
- Sources: https://www.dps.texas.gov/section/driver-license/texas-learners-license-teen, https://www.dps.texas.gov/internetforms/Forms/DL-7.pdf, https://www.dps.texas.gov/section/driver-license/section-23-request-knowledge-tests-driver-education-schools
- Gaps: Number of questions not stated in DL-7 (Jan 2026) or DPS teen pages. Supervised practice hours (commonly 30 hours) not found in DL-7; check https://www.dps.texas.gov/section/driver-license/texas-learners-license-teen and 37 TAC Chapter 15 / Tex. Educ. Code ch. 1001. In-office test languages not verified.

### FL - Florida
- Agency: Florida Department of Highway Safety and Motor Vehicles (FLHSMV)
- Test name: Class E Knowledge Exam
- Questions: 50
- Passing: 40 of 50 (80%)
- Min permit age: 15 (learner's license; TLSAE course required)
- Gdl summary: Under 18: hold learner's license 12 months or until 18th birthday; 50 hours driving experience, 10 at night, certified by parent/guardian; daylight-only first 3 months
- Manual title: The Official Florida Driver License Handbook
- Manual url: https://www.flhsmv.gov/pdf/handbooks/englishdriverhandbook.pdf
- Manual edition: rev. 08/2023
- Languages: Arabic, Chinese, English, Haitian Creole, Russian, Spanish
- Online test: Under 18 may take it online through approved third-party administrators with a notarized Parent Proctoring Form
- Official page: https://www.flhsmv.gov/driver-licenses-id-cards/licensing-requirements-teens-graduated-driver-license-laws-driving-curfews/class-e-knowledge-exam-driving-skills-test/
- Sources: https://www.flhsmv.gov/driver-licenses-id-cards/licensing-requirements-teens-graduated-driver-license-laws-driving-curfews/class-e-knowledge-exam-driving-skills-test/, https://www.flhsmv.gov/pdf/handbooks/englishdriverhandbook.pdf, https://www.flhsmv.gov/resources/handbooks-manuals/
- Gaps: Knowledge exam retake waiting period/fee not stated; check the exam page above or a service center FAQ. Time limit not stated.

### NY - New York
- Agency: New York State Department of Motor Vehicles (DMV)
- Test name: Written permit test
- Questions: 20
- Passing: 14 of 20, including at least 2 of the 4 road sign questions
- Min permit age: 16 (Class DJ learner permit); OKTA online test from 15 years 11 months
- Gdl summary: Junior permit held at least 6 months before road test; at least 50 hours practice, 15 after sunset
- Manual title: New York State Driver's Manual and Practice Tests (MV-21)
- Manual url: https://dmv.ny.gov/book/export/html/1551
- Manual edition: MV-21 (5/23)
- Languages: Multiple languages at DMV offices; OKTA online test in English and Spanish
- Online test: OKTA program at participating high schools (English and Spanish), age 15y11m+
- Retake rules: OKTA: may retake online as many times as the school allows
- Official page: https://dmv.ny.gov/book/export/html/1551
- Sources: https://dmv.ny.gov/book/export/html/1551
- Gaps: Retake waiting rules for office tests not verified; time limit not stated.

### PA - Pennsylvania
- Agency: Pennsylvania Department of Transportation (PennDOT)
- Test name: Knowledge Test (learner's permit)
- Questions: 18
- Passing: 15 of 18 (83%)
- Min permit age: 16
- Gdl summary: Under 18: hold permit 6 months; 65 hours behind-the-wheel including 10 night and 5 bad weather
- Manual title: Pennsylvania Driver's Manual (PUB 95)
- Manual url: https://www.pa.gov/content/dam/copapwp-pagov/en/penndot/documents/public/dvspubsforms/bdl/bdl-manuals/pa-drivers-manual-non-commercial/english/pub%2095.pdf
- Manual edition: PUB 95 (4-21)
- Languages: Written and audio in English, Spanish, Arabic, Chinese (Mandarin), French, Hindi, Korean, Russian, Ukrainian, Vietnamese, Burmese, Greek, Italian, Japanese, Nepali, Polish, Somali, Urdu
- Retake rules: May retake the following business day
- Official page: https://www.pa.gov/agencies/dmv/driver-services/pennsylvania-drivers-manual/online-drivers-manual/testing
- Sources: https://www.pa.gov/agencies/dmv/driver-services/pennsylvania-drivers-manual/online-drivers-manual/testing, https://www.pa.gov/content/dam/copapwp-pagov/en/penndot/documents/public/dvspubsforms/bdl/bdl-manuals/pa-drivers-manual-non-commercial/english/pub%2095.pdf
- Gaps: passing_pct 83 is computed from 15/18 (83.3%). Online test availability not stated. Time limit not stated.

### IL - Illinois
- Agency: Illinois Secretary of State
- Test name: Written test (Class D)
- Questions: 35
- Passing: 80% of a minimum of 35 questions
- Manual title: Illinois Rules of the Road
- Manual url: https://www.ilsos.gov/content/dam/publications/pdf_publications/dsd_a112.pdf
- Manual edition: 2026 (per document title in search results; not opened)
- Languages: English and any other languages deemed necessary by the Secretary of State
- Retake rules: Rule only bars retakes for 30 days after cheating; general retake rule not stated
- Official page: https://www.ilga.gov/commission/jcar/admincode/092/092010300000800R.html
- Sources: https://www.ilga.gov/commission/jcar/admincode/092/092010300000800R.html
- Gaps: ilsos.gov and ilga.gov statute pages blocked automated fetch. Verify: minimum permit age (625 ILCS 5/6-103, 6-107; https://www.ilsos.gov/departments/drivers/driver-education/instructpermit.html), GDL holding period and supervised hours (https://www.ilsos.gov/departments/drivers/teen-driver-safety/gdl.html), manual edition (open dsd_a112.pdf), actual question count used (rule says minimum 35), signs portion, languages offered, retake rules.

### OH - Ohio
- Agency: Ohio Bureau of Motor Vehicles (BMV)
- Test name: Temporary instruction permit (TIPIC) knowledge test
- Questions: 40
- Passing: 75% (30 of 40)
- Min permit age: 15 1/2
- Gdl summary: Under 18: hold TIPIC at least 6 months; 50 hours driving, at least 10 at night, plus driver education; ages 18-20 log 50 supervised hours
- Manual title: Digest of Ohio Motor Vehicle Laws (Ohio Driver Manual)
- Manual url: https://www.bmv.ohio.gov/forms-general.aspx
- Languages: Arabic, Chinese, English, French, Haitian Creole, Japanese, Russian, Somali, Spanish; ASL video
- Online test: Yes, BMV Online Services from 15 1/2; under 19 needs supervising adult present; max two online attempts in six months
- Retake rules: Wait at least 24 hours after failing; no limit on in-person attempts
- Official page: https://bmv.ohio.gov/dl-gdl.aspx
- Sources: https://bmv.ohio.gov/dl-gdl.aspx, https://otso.ohio.gov/programs/ohio-driver-training/for-drivers/resources/ohio-digest-of-motor-vehicle-laws, https://publicsafety.ohio.gov/who-we-are/resources/digest_of_motor_vehicle_laws
- Gaps: Manual edition/form date not shown on the OTSO or ODPS pages; check the PDF linked from https://www.bmv.ohio.gov/forms-general.aspx. Time limit not stated.

### GA - Georgia
- Agency: Georgia Department of Driver Services (DDS)
- Test name: Knowledge exam (Road Signs and Road Rules)
- Questions: 40
- Passing: 15 of 20 on Road Signs and 15 of 20 on Road Rules
- Min permit age: 15
- Gdl summary: Hold Class CP learner's permit 12 months and one day before Class D; 40 hours supervised driving, 6 at night (sworn by parent/guardian/instructor)
- Manual title: Georgia Drivers' Manual
- Manual url: https://dds.georgia.gov/drivers-manual
- Manual edition: 2023 to 2024 (per cover image)
- Languages: Road rules in some non-English languages; road signs English only
- Retake rules: Next day after first failure; 7 days after second or later
- Official page: https://dds.georgia.gov/book/export/html/33626
- Sources: https://dds.georgia.gov/book/export/html/33626, https://dds.georgia.gov/georgia-licenses-ids-and-permits/new-license-id-or-permit/how-do-i-learners-permit, https://dds.georgia.gov/drivers-manual, https://dds.georgia.gov/teen-driving-laws-faqs
- Gaps: Online/remote test availability not verified. Time limit not stated. Manual PDF direct URL not found.

### NC - North Carolina
- Agency: North Carolina Division of Motor Vehicles (NCDMV, NCDOT)
- Test name: Knowledge test and traffic signs test
- Passing: Knowledge: 80% correct; Road signs: 9 of 12
- Min permit age: 15 (Limited Learner Permit, after approved driver education)
- Gdl summary: Hold Level One permit 9 months before Limited Provisional License; driving log of at least 60 hours, 10 at night; driver ed 30 hours classroom + 6 hours behind the wheel
- Manual title: North Carolina Driver Handbook
- Manual url: https://www.ncdot.gov/dmv/license-id/driver-licenses/new-drivers/Documents/nc-driver-handbook.pdf
- Manual edition: Revised December 2026
- Languages: Multiple languages; oral/audio tests on request
- Retake rules: May retake in seven calendar days
- Official page: https://www.ncdot.gov/dmv/license-id/driver-licenses/new-drivers/Pages/driver-license-tests.aspx
- Sources: https://www.ncdot.gov/dmv/license-id/driver-licenses/new-drivers/Pages/driver-license-tests.aspx, https://www.ncdot.gov/dmv/license-id/driver-licenses/new-drivers/Documents/nc-driver-handbook.pdf, https://www.ncdot.gov/about-us/how-we-operate/policy-process/rules/Documents/19b-ncac-03b-201.pdf, https://www.ncdot.gov/about-us/how-we-operate/policy-process/rules/Documents/19a-ncac-03b-0201-temporary-rule.pdf
- Gaps: Knowledge test question count not stated in handbook or 19A NCAC 03B .0201 (rule gives only 80%). Passing facts come from NCDOT copies of proposed/temporary rule text; confirm current adopted text at the OAH NCAC site for 19A NCAC 03B .0201. Online testing not mentioned.

### MI - Michigan
- Agency: Michigan Department of State (Secretary of State)
- Test name: Knowledge test (teens: Segment 1 driver education test; adults 18+: SOS written test with road signs)
- Questions: 80
- Passing: 70% (Segment 1 driver education knowledge test)
- Min permit age: 14 years 9 months (Level 1 learner's license; Segment 1 driver ed from 14 years 8 months)
- Gdl summary: Level 1: hold 3 months and log 30 hours (2 night) before Segment 2; driving skills test after 50 hours total (10 night), age 15, Level 1 held 6 months
- Manual title: What Every Driver Must Know
- Manual url: https://www.michigan.gov/sos/-/media/Project/Websites/sos/Resources/Forms-and-publications/WEDMK/WEDMK.pdf
- Manual edition: Rev. 10/2026
- Languages: Written test in over 15 languages, audio and written formats
- Online test: Adults 18+ online ($6.50 fee, webcam, up to 2 per calendar day); Operator section about 45 minutes and Signs segment about 15 minutes
- Retake rules: SOS office: failing ends the session, reschedule on a different day; passed results valid one year
- Official page: https://www.michigan.gov/sos/license-id/new-drivers-18-older
- Sources: https://www.michigan.gov/sos/license-id/new-drivers-18-older, https://www.michigan.gov/sos/resources/news/2025/07/02/michigan-secretary-of-state-now-offers-online-drivers-license-testing-for-adults, https://www.michigan.gov/sos/-/media/Project/Websites/sos/Resources/Forms-and-publications/WEDMK/WEDMK.pdf, https://www.michigan.gov/sos/-/media/Project/Websites/sos/01preston/DES__201_Driver_Education_Curriculum_Guide.pdf
- Gaps: questions=80 and 70% are for the teen Segment 1 driver-ed test (pool of about 320; Segment 2 test is 20 questions, 70%) per DES-201 Curriculum Guide. The adult SOS written test question count and passing score are not stated on michigan.gov pages checked; see https://www.michigan.gov/sos/license-id/new-drivers-18-older. Manual is now Rev. 10/2026 (supersedes Oct 2025).

### NJ - New Jersey
- Agency: New Jersey Motor Vehicle Commission (MVC)
- Test name: Knowledge test
- Questions: 50
- Passing: 40 of 50 (80%)
- Min permit age: 16 (special learner permit with behind-the-wheel driver training); 17 (examination permit without driver training)
- Gdl summary: At least 6 months of supervised driving on the permit; at least 50 practice hours including 10 in darkness (effective Feb 2025), certified on a Certification of Supervised Driving form; probationary license at 17.
- Manual title: New Jersey Driver Manual
- Manual url: https://www.nj.gov/mvc/pdf/license/drivermanual.pdf
- Manual edition: 2026 (pages marked Revised 4/2026)
- Languages: Written: English, Arabic, Chinese (Mandarin), French, Spanish, Korean, Polish, Portuguese, Russian, Japanese, Hindi, Albanian, Turkish; ASL per manual; oral tests in English and Spanish; MVC-arranged interpreter for other languages
- Online test: No online option found; taken at MVC
- Official page: https://www.nj.gov/mvc/license/knowledgetest.htm
- Sources: https://www.nj.gov/mvc/license/sample_knowledge_test.htm, https://www.nj.gov/mvc/license/knowledgetest.htm, https://www.nj.gov/mvc/pdf/license/STKResourceGuide2025.pdf, https://www.nj.gov/mvc/about/manuals.htm, https://www.nj.gov/mvc/pdf/license/drivermanual.pdf
- Gaps: Retake wait/limits and time limit not found on MVC pages or manual; check https://www.nj.gov/mvc/license/knowledgetest.htm or call MVC. Online test: none found (confirm).

### VA - Virginia
- Agency: Virginia Department of Motor Vehicles (DMV)
- Test name: Two-part knowledge exam (traffic signs + general knowledge)
- Questions: 40
- Passing: All 10 of 10 sign questions, then 24 of 30 general knowledge (80%)
- Min permit age: 15 1/2
- Gdl summary: Under 18: hold permit at least 9 months; 45 supervised hours, 15 after sunset, certified by parent/guardian. 18+: 60 days or driver ed (from Jan 1 2027: ages 18-20 must hold 90 days and complete driver ed).
- Manual title: Virginia Driver's Manual (DMV 39)
- Manual url: https://www.dmv.virginia.gov/sites/default/files/forms/dmv39.pdf
- Languages: 26 languages including English and ASL (list on exam page)
- Online test: No at-home test; computer test at DMV customer service centers or participating high schools (Remote Testing in Schools); oral exam on request
- Retake rules: Under 18: wait 15 days after a failure; 18+: once per day; after 3 failures must complete the classroom portion of a Virginia-approved driver training school
- Official page: https://www.dmv.virginia.gov/licenses-ids/exams/know-exam
- Sources: https://www.dmv.virginia.gov/licenses-ids/exams/know-exam, https://www.dmv.virginia.gov/licenses-ids/learners/apply, https://www.dmv.virginia.gov/sites/default/files/forms/dmv39.pdf
- Gaps: Manual edition: no printed date in dmv39.pdf (PDF metadata April 2026 only); confirm at https://www.dmv.virginia.gov/sites/default/files/forms/dmv39.pdf. Time limit not stated.

### WA - Washington
- Agency: Washington State Department of Licensing (DOL)
- Test name: Driver knowledge test
- Questions: 40
- Passing: 32 of 40 (80%)
- Min permit age: 15 (enrolled in driver training, knowledge test not required); 15 1/2 (without driver training, must pass knowledge test)
- Gdl summary: Intermediate license at 16: hold permit at least 6 months; at least 40 hours day driving plus 10 hours night driving with a licensed driver of 3+ years experience.
- Manual title: Washington State Driver Guide
- Manual url: https://dol.wa.gov/media/pdf/4740/washington-state-driver-guide-plain-textpdf/download?inline=
- Manual edition: Plain-text edition copyright 2025
- Languages: 12: English, Spanish, Traditional Chinese, Simplified Chinese, Korean, Russian, Vietnamese, Japanese, Arabic, Punjabi, Tagalog, Ukrainian
- Online test: No; taken in person at a driver training and testing location (online practice tests only). Passing score valid 2 years.
- Retake rules: Page says only that there may be a waiting period before retest; fee varies by testing location
- Official page: https://dol.wa.gov/driver-licenses-and-permits/driver-training-and-testing/do-i-need-take-test
- Sources: https://dol.wa.gov/driver-licenses-and-permits/driver-training-and-testing/do-i-need-take-test, https://dol.wa.gov/driver-licenses-and-permits/get-your-first-license-or-permit/get-your-learner-permit, https://dol.wa.gov/media/pdf/4740/washington-state-driver-guide-plain-textpdf/download?inline=
- Gaps: Exact retake waiting period not stated (check WAC 308-104 or https://dol.wa.gov/driver-licenses-and-permits/driver-training-and-testing/do-i-need-take-test). Time limit not stated. Night-hours wording in guide was truncated in fetch ('10 hours of ...'); confirm 10 night hours in the Driver Guide.

### AZ - Arizona
- Agency: Arizona Department of Transportation Motor Vehicle Division (ADOT MVD)
- Test name: Permit (non-commercial knowledge) test
- Questions: 30
- Passing: 80% (24 of 30)
- Min permit age: 15 1/2
- Gdl summary: Hold permit 6 months (or until 18); 30 hours supervised practice including 10 at night (Option 1), or driver education program plus 20 hours including 6 at night per ADOT teen page (Option 2).
- Manual title: Arizona Driver License Manual and Customer Service Guide (99-0117)
- Manual url: https://apps.azdot.gov/files/mvd/mvd-forms-lib/99-0117.pdf
- Manual edition: Revised February 2022 (per print version 99-0117-print.pdf)
- Languages: English, German, Vietnamese, Mandarin, Spanish, Arabic, Russian, Italian, French, Tagalog, Korean; verbal test possible in some cases
- Online test: Permit Test @ Home for Arizona teens under 18 via parent/guardian AZ MVD Now account or participating professional driving school; parent pays $7 application fee and supervises
- Retake rules: Not stated; verbal test may be considered after a failed second or third attempt
- Official page: https://azdot.gov/mvd/services/driver-license-ID/permit-test
- Sources: https://azdot.gov/mvd/services/driver-license-ID/permit-test, https://azdot.gov/mvd/services/driver-services/teen-drivers/permit-and-license-requirements, https://apps.azdot.gov/files/mvd/mvd-forms-lib/99-0117-print.pdf
- Gaps: Retake wait not stated; time limit not stated. Manual edition taken from the print PDF; main 99-0117.pdf blocked automated fetch, confirm cover date at https://apps.azdot.gov/files/mvd/mvd-forms-lib/99-0117.pdf. Option 2 supervised-hours figure (20 incl. 6 night) should be double-checked on the teen page. 24 of 30 is computed from 80%.

### TN - Tennessee
- Agency: Tennessee Department of Safety and Homeland Security
- Test name: Class D learner permit knowledge test
- Questions: 30
- Passing: 80% (24 of 30)
- Time limit: 60 minutes (online test)
- Min permit age: 15
- Gdl summary: Hold learner permit 180 days; 50 hours behind-the-wheel including 10 at night, certified on the 50-Hour Certification form.
- Manual title: Tennessee Comprehensive Driver License Manual
- Manual url: https://www.tn.gov/content/dam/tn/safety/documents/DL_Manual.pdf
- Manual edition: Information current as of July 1, 2022 (per manual notice)
- Languages: Online test: English and Spanish
- Online test: Ages 15-17 via e-Services with parent/guardian proctor using the Tennessee Proctor ID app (QR scan at 30-minute mark); max two online attempts; also offered at Driver Services Centers
- Retake rules: Wait 24 hours after a failure; online test may be taken a maximum of two times
- Official page: https://www.tn.gov/safety/driver-services/classd/teengdl/knowledge-test-online.html
- Sources: https://www.tn.gov/safety/driver-services/classd/teengdl/knowledge-test-online.html, https://www.tn.gov/safety/driver-services/classd/teengdl.html, https://www.tn.gov/content/dam/tn/safety/documents/DL_Manual.pdf
- Gaps: Languages for in-person test at Driver Services Centers not confirmed. Manual edition line says July 1, 2022; PDF was modified Apr 2026, so confirm current edition at https://www.tn.gov/content/dam/tn/safety/documents/DL_Manual.pdf. 24 of 30 is computed from 80%.

### MA - Massachusetts
- Agency: Massachusetts Registry of Motor Vehicles (RMV)
- Test name: Class D learner's permit exam
- Questions: 25
- Passing: 18 of 25 (72%)
- Time limit: 25 minutes
- Min permit age: 16
- Gdl summary: Junior operators (16 1/2 to 18): hold permit at least 6 consecutive months; 40 hours supervised driving (30 if a driver skills development program is completed); RMV-approved driver education required under 18.
- Manual title: Massachusetts Driver's Manual (Class D)
- Manual url: https://www.mass.gov/doc/english-drivers-manual/download
- Manual edition: Revised April 2026
- Languages: 35 languages (online exam available in all languages listed in the Driver's Manual)
- Online test: Yes: online within 60 days of the Service Center visit, desktop/laptop with camera (no phones/tablets); or at the Service Center
- Retake rules: $30 retake fee paid through myRMV; instructions given at end of failed exam. Cheating = fail plus 60-day license/permit ban.
- Official page: https://www.mass.gov/how-to/apply-for-a-passenger-class-d-learners-permit
- Sources: https://www.mass.gov/how-to/apply-for-a-passenger-class-d-learners-permit, https://www.mass.gov/doc/learners-permit-knowledge-test-faqs/download, https://www.mass.gov/doc/learners-permit-exam-overview/download, https://www.mass.gov/info-details/junior-operator-license-jol-requirements, https://www.mass.gov/doc/english-drivers-manual/download
- Gaps: None major. 72% is computed from 18 of 25. Any retake wait period not stated.

### IN - Indiana
- Agency: Indiana Bureau of Motor Vehicles (BMV)
- Test name: Knowledge exam (traffic maneuvers + traffic signs sections)
- Passing: 80% or higher on each section
- Min permit age: 15 (enrolled in BMV-licensed driver education); 16 (without driver education)
- Gdl summary: Hold learner's permit 180 days; at least 50 hours supervised driving including 10 at night.
- Manual title: Indiana Driver's Manual
- Manual url: https://www.in.gov/bmv/licenses-permits-ids/files/drivers-manual.pdf
- Manual edition: Published July 2026
- Languages: English plus Arabic, Burmese, Chin, Croatian, French, German, Haitian Creole, Hindi, Japanese, Korean, Mandarin (Simplified Chinese), Polish, Punjabi, Russian, Serbian, Spanish, Swahili, Tagalog, Vietnamese; ASL interpreter on request
- Online test: No; computer-based exam at a BMV branch (arrive at least 30 minutes before close)
- Retake rules: Wait until the next business day after a failed knowledge exam
- Official page: https://www.in.gov/bmv/licenses-permits-ids/learners-permits-and-drivers-licenses-overview/learners-permit/knowledge-exam
- Sources: https://www.in.gov/bmv/licenses-permits-ids/learners-permits-and-drivers-licenses-overview/learners-permit/knowledge-exam, https://www.in.gov/bmv/licenses-permits-ids/learners-permits-and-drivers-licenses-overview/learners-permit/, https://www.in.gov/bmv/licenses-permits-ids/files/Drivers_Manual_Chapter_1.pdf, https://www.in.gov/bmv/licenses-permits-ids/files/Drivers_Manual_Chapter_9.pdf, https://www.in.gov/bmv/files/practice-knowledge-exam.pdf, https://www.in.gov/bmv/licenses-permits-ids/files/drivers-manual.pdf
- Gaps: Question count per section (and total) NOT published on any BMV page, manual, or practice exam found (practice exam has 6 sign + 10 traffic, but that is a sample, not the real exam). Indiana Administrative Code 140 IAC 7 (https://iar.iga.in.gov/code/current/140/7) could not be read (JavaScript app); a human should check it or call BMV. Time limit not stated.

### MD - Maryland
- Agency: Maryland Motor Vehicle Administration (MVA)
- Test name: Learner's permit knowledge test
- Questions: 25
- Passing: 22 of 25 (88%)
- Time limit: 20 minutes
- Min permit age: 15 3/4 (15 years 9 months)
- Gdl summary: Under 18: hold permit at least 9 months without a violation before a provisional license; at least 60 practice hours with a supervising driver, including 10 at night.
- Manual title: Maryland Driver's Manual (DL-002)
- Manual url: https://mva.maryland.gov/media/148/download
- Manual edition: October 2026 Edition (DL-002 (10-26))
- Languages: 17: English (Plain Language), Spanish, French, Nepali, Korean, Traditional Chinese, Vietnamese, Yoruba, Tagalog, Amharic, Arabic, Russian, Urdu, Hindi, Farsi, Portuguese, American Sign Language (video)
- Online test: Computer test at MVA office locations; no at-home option found
- Retake rules: May retake the next day after a failure
- Official page: https://mva.maryland.gov/licenses-ids/prepare-drivers-license-test/knowledge-tests
- Sources: https://mva.maryland.gov/news/maryland-learners-permit-exam-now-available-17-languages-including-american-sign-language, https://mva.maryland.gov/your-mva-guide/teens-new-drivers/learners-permit, https://mva.maryland.gov/licenses-ids/prepare-drivers-license-test/knowledge-tests, https://mva.maryland.gov/media/148/download
- Gaps: The 88% passing score comes from the Feb 2024 MVA press release; the knowledge-tests page does not restate it. 22 of 25 is computed. Night-hours wording in manual was truncated in fetch ('At least 10 practice ...'); confirm in https://mva.maryland.gov/media/148/download.

### MO - Missouri
- Agency: Missouri Department of Revenue (tests given by Missouri State Highway Patrol)
- Test name: Written test plus road sign recognition test (with vision test)
- Questions: 25
- Passing: 20 of 25 (80%)
- Min permit age: 15
- Gdl summary: Hold instruction permit at least 182 days; 40 hours of driving instruction including at least 10 hours at night.
- Manual title: Missouri Driver Guide
- Manual url: https://dor.mo.gov/forms/Driver%20Guide.pdf
- Manual edition: Revised August 2026
- Online test: No; at a Missouri State Highway Patrol driver examination station (touch screen, paper, or read aloud by examiner)
- Retake rules: Any written test may be taken up to two times per day until passed
- Official page: https://dor.mo.gov/driver-license/issuance/graduated-driver-license/details.html
- Sources: https://dor.mo.gov/faq/driver-license/general.html, https://dor.mo.gov/driver-license/issuance/graduated-driver-license/details.html, https://dor.mo.gov/pdf/Chapter2.pdf, https://dor.mo.gov/forms/Driver%20Guide.pdf, https://apps.mshp.dps.mo.gov/MSHPWeb/PatrolDivisions/DVSD/DE/faqs.html, https://dor.mo.gov/forms/4869.pdf
- Gaps: Road sign recognition test: number of signs and passing requirement not published (study sheet Form 4869 lists 16 signs but is not the test); ask MSHP Driver Examination (573-751-2341) or check https://apps.mshp.dps.mo.gov/MSHPWeb/PatrolDivisions/DVSD/DE/faqs.html. Test languages not found. Time limit not stated.

### WI - Wisconsin
- Agency: Wisconsin Department of Transportation Division of Motor Vehicles (WisDOT DMV)
- Test name: Knowledge test (traffic laws) plus highway signs test
- Questions: 50
- Passing: Knowledge: 40 of 50 (80%); signs: 12 of 15 (80%)
- Time limit: About 45 minutes (approximate, per handbook)
- Min permit age: 15
- Gdl summary: Under 18: hold permit at least 6 months; at least 50 hours of driving experience, 10 in darkness. 18+: 7 days.
- Manual title: Wisconsin Motorists' Handbook (BDS126)
- Manual url: https://wisconsindot.gov/documents/dmv/shared/bds126-motorists-handbook.pdf
- Manual edition: 2026
- Online test: Ages 15-17 who finished classroom driver ed (school notifies DMV), at home with parent/guardian supervision via vendor KnowTo Drive, $10 per attempt; free at DMV Customer Service Centers
- Retake rules: Each knowledge test may be attempted 5 times in 12 months, only 2 of those online; one online attempt per day; $10 per online retest
- Official page: https://wisconsindot.gov/Pages/dmv/teen-driver/yr-frst-lcns/permit.aspx
- Sources: https://wisconsindot.gov/documents/dmv/shared/bds126-motorists-handbook.pdf, https://wisconsindot.gov/Pages/dmv/teen-driver/yr-frst-lcns/permit.aspx, https://wisconsindot.gov/Pages/about-wisdot/newsroom/news-rel/032025knowledgetest.aspx, https://www.wisconsindot.gov/Documents/dmv/shared/bds348.pdf
- Gaps: Test languages not listed (only a Spanish page link); check https://wisconsindot.gov/Pages/dmv/teen-driver/yr-frst-lcns/permit.aspx. Questions=50 is the rules/knowledge test only; the separate signs test has 15.

### CO - Colorado
- Agency: Colorado Department of Revenue, Division of Motor Vehicles (DMV)
- Test name: Written driver license knowledge test (instruction permit)
- Passing: 80% or higher
- Min permit age: 15
- Gdl summary: Under 18: hold permit 12 full months (or until 18th birthday); 50 hours supervised driving incl. 10 at night (DR 2324 log). Driver ed required under 16 (30-hour course at 15-15 1/2; 30-hour course or 4-hour driver awareness at 15 1/2-16).
- Manual title: Colorado Driver Handbook (DR 2337)
- Manual url: https://dmv.colorado.gov/sites/default/files/documents/DR_2337_Jan2025.pdf
- Manual edition: DR 2337 (12/05/24), posted as Jan 2025
- Languages: English and Spanish (DR 2252 English, DR 2273 Spanish); interpreter allowed (applicant provides); sign language translation; read-aloud available
- Online test: Yes, @Home Driving Knowledge Test; under 19 need a proxy 19+; first attempt no state fee, later attempts $17.65; bring proof of passing to DMV for permit
- Retake rules: Per 1 CCR 204-30 Rule 8 (third-party testers): max two tests per day, up to four DR 2252/2273 attempts at testing orgs; missing more than 50% on first attempt means wait until next day
- Official page: https://dmv.colorado.gov/permits-first-time-driver-license
- Sources: https://dmv.colorado.gov/permits-first-time-driver-license, https://dmv.colorado.gov/minor-permit, https://dmv.colorado.gov/press-release/aspiring-drivers-can-now-take-dmvs-driving-knowledge-test-online, https://dmv.colorado.gov/drivereducation, https://dmv.colorado.gov/sites/default/files/documents/DR_2337_Jan2025.pdf, https://www.sos.state.co.us/CCR/GenerateRulePdf.do?ruleVersionId=7605
- Gaps: Question count and time limit not stated on any official page found (check handbook DR 2337 and 1 CCR 204-30 Rule 8 at https://www.sos.state.co.us/CCR/GenerateRulePdf.do?ruleVersionId=7605). 80% pass score is from Rule 8 sec 402(b)(4), written for third-party (BOSTO) testing of DR 2252/DR 2273; confirm it applies at DMV offices too. Retake rules for DMV-office tests not stated.

### MN - Minnesota
- Agency: Minnesota Department of Public Safety, Driver and Vehicle Services (DVS)
- Test name: Class D knowledge test (instruction permit)
- Passing: 80% or higher
- Time limit: No time limit at a state exam station; 30 or 40 minutes with a third-party proctor
- Min permit age: 15
- Gdl summary: Hold permit 6 months (under 18); 50 hours supervised incl. 15 at night, or 40 hours incl. 15 at night if parent attends the supplemental parent class.
- Manual title: Minnesota Driver's Manual
- Manual url: https://assets.dps.mn.gov/files/dvs/dvs-class-d-drivers-manual-english.pdf
- Manual edition: June 2026
- Languages: English, ASL, Somali, Hmong, Russian, Vietnamese, Karen, and Spanish
- Online test: At approved third-party proctor sites, which may charge up to $10; the state gives a 30-minute limit on its 18 and older page and 40 minutes on its under 18 page
- Retake rules: One test per day; the first two tests are free at a state exam station; after two failed tests each retest costs $10
- Official page: https://dps.mn.gov/divisions/dvs/license-and-id/regular-class-d-dl/class-d-dl-new-driver-age-18-and-older
- Sources: https://assets.dps.mn.gov/files/dvs/dvs-class-d-drivers-manual-english.pdf, https://www.revisor.mn.gov/rules/7410.4760/, https://dps.mn.gov/divisions/dvs/license-and-id/regular-class-d-dl/class-d-dl-new-driver-age-18-and-older, https://dps.mn.gov/divisions/dvs/license-and-id/regular-class-d-dl/class-d-dl-new-driver-under-age-18
- Gaps: Question count not stated on any official page found (check https://dps.mn.gov/divisions/dvs/license-and-id/regular-class-d-dl/class-d-dl-new-driver-under-age-18 and the manual testing section). The state's 18 and older page and under 18 page disagree on the proctored time limit (30 or 40 minutes; checked 2026-12-24).

### SC - South Carolina
- Agency: South Carolina Department of Motor Vehicles (SCDMV)
- Test name: Beginner's permit knowledge test
- Min permit age: 15
- Gdl summary: Hold beginner's permit 180 days (under 18; 30 days if 18+); under 17 need 40 hours supervised driving incl. 10 after dark (Form 447-CM).
- Manual title: South Carolina Driver's Manual
- Manual url: https://dmv.sc.gov/sites/scdmv/files/2026-04/Driver's%20Manual.pdf
- Manual edition: 2026-04 posting has no revision date; 2026-01 posting says Revised 06/2024
- Online test: No; official test in person at an SCDMV branch (before 4 p.m., $2) or a third-party One Stop tester; free practice test online
- Official page: https://dmv.sc.gov/driver-services/drivers-license/beginner-permits
- Sources: https://dmv.sc.gov/driver-services/drivers-license/beginner-permits, https://dmv.sc.gov/sites/scdmv/files/2026-04/Driver's%20Manual.pdf, https://dmv.sc.gov/sites/scdmv/files/2026-01/Drivers%20Manual.pdf, https://dmv.sc.gov/sites/scdmv/files/2025-12/DMVB-35_0.pdf
- Gaps: Question count, passing score, time limit, languages, and knowledge-test retake rules not found on dmv.sc.gov pages or manual (manual Section 12 has only sample questions). Check https://dmv.sc.gov/driver-services/drivers-license/beginner-permits and SC Code Title 56 Ch 1 / SCDMV regulations (https://www.scstatehouse.gov). Note DMVB-35 (Rev. 06-2021) gives different skills-test retake waits than the manual.

### AL - Alabama
- Agency: Alabama Law Enforcement Agency (ALEA), Driver License Division
- Test name: Written knowledge examination (Stage I learner license)
- Min permit age: 15
- Gdl summary: Under 18: hold learner license at least 6 months before Stage II; 50 hours supervised driving certified on ALEA form (or approved driver ed course instead).
- Manual title: Alabama Driver Manual
- Manual url: https://www.alea.gov/sites/default/files/Updated%20ALEA%20Driver's%20Manual%2012-5-24.pdf
- Manual edition: November 2024 (file dated 12-5-24)
- Languages: English plus Arabic, Chinese, Farsi, French, German, Japanese, Korean, Russian, Spanish, Thai, Vietnamese; oral exams available
- Official page: https://www.alea.gov/dps/driver-license/license-and-id-cards/graduated-driver-license
- Sources: https://www.alea.gov/dps/driver-license/license-and-id-cards/graduated-driver-license, https://www.alea.gov/sites/default/files/Updated%20ALEA%20Driver's%20Manual%2012-5-24.pdf
- Gaps: Question count, passing score, time limit, online option, and retake rules not stated on ALEA pages or the manual ($5 test fee is stated). Check https://www.alea.gov/dps/driver-license and ALEA admin code Chapter 760-X-20 area (https://admincode.legislature.state.al.us).

### LA - Louisiana
- Agency: Louisiana Office of Motor Vehicles (OMV)
- Test name: Knowledge test (learner's permit)
- Questions: 40
- Passing: 80% of 40 questions
- Min permit age: 15
- Gdl summary: 38-hour driver ed course required before permit (TIP from 14); hold learner's permit 180 days and until age 16; 50 hours supervised incl. 15 at night.
- Manual title: Class D & E Driver's Guide
- Manual url: https://public.powerdms.com/LADPSC/documents/347039
- Manual edition: DPSMV2052 (R08/25)
- Online test: Not offered online; knowledge test given by OMV or the driver education provider
- Official page: https://expresslane.la.gov/omv/drivers/personal-driver-s-licenses/permits
- Sources: https://expresslane.la.gov/omv/drivers/personal-driver-s-licenses/permits, https://expresslane.la.gov/omv/resources/driver-manuals/, https://public.powerdms.com/LADPSC/documents/347039, https://expresslane.la.gov/omv/media/qa0jml1m/louisiana-graduated-dl-program.pdf
- Gaps: Time limit, test languages, and retake rules not found (check https://public.powerdms.com/LADPSC/documents/347039 chapter 1). Online-test status inferred from absence on permits page; confirm.

### KY - Kentucky
- Agency: Kentucky State Police (testing) / Kentucky Transportation Cabinet (licensing)
- Test name: Written test (instruction permit)
- Passing: 80%
- Min permit age: 15
- Gdl summary: Hold permit 180 days (and be 16) before intermediate license; 60 hours supervised incl. 10 at night; 4-hour GDL course required under 18.
- Manual title: Kentucky Driver Manual
- Manual url: https://wp.kentuckystatepolice.ky.gov/wp-content/uploads/2026/07/Kentucky-Driver-Manual_Updated_7-23-26.pdf
- Manual edition: Updated 7-23-26 (per file name)
- Languages: About 30 languages incl. Arabic, Chinese, French, German, Japanese, Korean, Russian, Spanish, Vietnamese; tablet audio in English and several languages; oral test by appointment
- Online test: No online test found; taken with Kentucky State Police (Telegov scheduling)
- Retake rules: Failed written test: return the next available day
- Official page: https://drive.ky.gov/Drivers/Pages/GDLP.aspx
- Sources: https://drive.ky.gov/Drivers/Pages/GDLP.aspx, https://wp.kentuckystatepolice.ky.gov/wp-content/uploads/2026/07/Kentucky-Driver-Manual_Updated_7-23-26.pdf, https://wp.kentuckystatepolice.ky.gov/wp-content/uploads/2023/11/Kentucky-Driver-Manual-10-11-2023.pdf
- Gaps: Question count and time limit not stated (check https://drive.ky.gov/Drivers/Pages/GDLP.aspx FAQ). Older 10-11-2023 manual says permit age 16; current drive.ky.gov and 7-23-26 manual say 15, so 15 used.

### OR - Oregon
- Agency: Oregon Department of Transportation, Driver and Motor Vehicle Services (DMV)
- Test name: Class C knowledge test
- Questions: 35
- Passing: 28 of 35 (80%)
- Min permit age: 15
- Gdl summary: Under 18: hold permit at least 6 months; 50 hours supervised with approved driver ed, or 100 hours without.
- Manual title: Oregon Driver Manual
- Manual url: https://www.oregon.gov/odot/forms/dmv/37.pdf
- Manual edition: 2026-2027
- Languages: Online: English and Spanish. Office: also Arabic, Chinese, Japanese, Korean, Russian, Vietnamese; audio assistance available
- Online test: Yes (DMV2U); webcam laptop/desktop; two attempts per 24 hours, four online max; $7 per test
- Retake rules: Office: same-day retest if resources allow; online limits above; cheating means no retest for 90 days
- Official page: https://www.oregon.gov/odot/dmv/pages/online_manual/testing.aspx
- Sources: https://www.oregon.gov/odot/dmv/pages/online_manual/testing.aspx, https://www.oregon.gov/odot/dmv/teen/pages/permit.aspx, https://www.oregon.gov/odot/forms/dmv/37.pdf, https://www.oregon.gov/odot/dmv/pages/online_parent_guide_to_teen_driving/11_rules_for_graduated_licensing.aspx
- Gaps: Time limit not stated.

### OK - Oklahoma
- Agency: Service Oklahoma
- Test name: Written knowledge test
- Questions: 20
- Passing: 15 of 20 (75%)
- Time limit: 60 minutes (online)
- Min permit age: 15 (must be in driver ed at 15; optional at 16); written test may be taken from 14 (13 1/2 farm)
- Gdl summary: Hold learner permit at least 180 days; 50 hours supervised incl. 10 at night with licensed driver 21+.
- Manual title: Oklahoma Driver Manual
- Manual url: https://oklahoma.gov/content/dam/service-oklahoma/Documents/OklahomaDriverManual.pdf
- Languages: English only
- Online test: Yes; computer with camera and mic; under 18 need adult proxy; two online attempts then in person
- Retake rules: Unlimited attempts; $4 added per failed attempt; after two online failures test in person
- Official page: https://oklahoma.gov/service/popular-services/written-test.html
- Sources: https://oklahoma.gov/service/popular-services/written-test.html, https://oklahoma.gov/service/all-pages/learner-permit.html
- Gaps: Manual edition not stated; current manual PDF would not load (https://oklahoma.gov/content/dam/service-oklahoma/Documents/OklahomaDriverManual.pdf); a 2023-labeled copy also exists.

### CT - Connecticut
- Agency: Connecticut Department of Motor Vehicles (DMV)
- Test name: Knowledge test (learner's permit)
- Questions: 25
- Passing: 20 of 25 (80%)
- Min permit age: 16
- Gdl summary: Hold permit 120 days (commercial or secondary school training) or 180 days (home training); 40 hours supervised practice driving plus required classroom training.
- Manual title: Connecticut Driver's Manual
- Manual url: https://portal.ct.gov/dmv/-/media/DMV/DMV-PDFs/Drivers-Manual-English.pdf
- Manual edition: 2023 (Revised March 2023)
- Languages: Albanian, Arabic, Mandarin Chinese, English, French, Italian, Polish, Portuguese, Russian, Spanish, Vietnamese; paper test in some other languages on request
- Online test: No; in person by appointment at select DMV offices
- Retake rules: Wait 7 days and pay $40 to reschedule after a failed knowledge test
- Official page: https://portal.ct.gov/dmv/licenses-permits-ids/take-knowledge-vision-test
- Sources: https://portal.ct.gov/dmv/licenses-permits-ids/take-knowledge-vision-test, https://portal.ct.gov/DMV/Easy-Answers/Easy-Answers-Webpages/Learners-Permit---16-and-17-Year-Olds, https://portal.ct.gov/dmv/licenses-permits-ids/ct-drivers-manuals/ct-drivers-manual-2023?language=en_US, https://portal.ct.gov/dmv/-/media/DMV/DMV-PDFs/Drivers-Manual-English.pdf
- Gaps: Time limit not stated. Training hours table on the Easy Answers page was garbled; 40 hours practice driving read from it, confirm at https://portal.ct.gov/DMV/Easy-Answers/Easy-Answers-Webpages/Learners-Permit---16-and-17-Year-Olds

### UT - Utah
- Agency: Utah Department of Public Safety, Driver License Division
- Test name: Written knowledge test (learner permit)
- Questions: 50
- Passing: 80% or better
- Time limit: Untimed (generally 30 to 45 minutes)
- Min permit age: 15
- Gdl summary: Hold permit 6 months (and until 16 if 15); 40 hours supervised incl. 10 after sunset.
- Manual title: Utah Driver Handbook
- Manual url: https://dld.utah.gov/wp-content/uploads/Driver-Handbook-2026.pdf
- Manual edition: 2026 (includes new 2026 laws effective May 6, 2026)
- Languages: Arabic, Dari, French, Korean, Mandarin Chinese, Portuguese, Somali, Spanish, Swahili, Tagalog, Tongan, Ukrainian, Vietnamese (some with audio); approved interpreter otherwise
- Online test: No; taken at a Driver License Division office
- Retake rules: Up to two tests per day; fee covers three attempts within 12 months, then a new fee
- Official page: https://dld.utah.gov/written-knowledge-test/
- Sources: https://dld.utah.gov/written-knowledge-test/, https://dld.utah.gov/learner-permit/, https://dld.utah.gov/wp-content/uploads/Driver-Handbook-2026.pdf
- Gaps: Online-test status inferred from absence on official pages. 50 questions is for never-licensed applicants (previously licensed: 25, open book).

### IA - Iowa
- Agency: Iowa Department of Transportation (Iowa DOT) Motor Vehicle Division
- Test name: Permit knowledge test
- Questions: 25
- Passing: 20 of 25 (80%)
- Min permit age: 14
- Gdl summary: Instruction permit (or permit plus special minor's restricted license) must be held a total of 12 months before an intermediate license at 16; Iowa-approved driver ed required; clean record 6 consecutive months. Parent guide: at least 2 hours supervised night driving to advance to intermediate. Total supervised hour count not verified.
- Manual title: Iowa Driver's License Manual
- Manual url: https://iowadot.gov/media/7308/download?inline=
- Manual edition: Form M1170 07/23/2026 (printed on back page)
- Languages: Practice test offered in English and Spanish; languages of actual test not verified
- Online test: Yes: at home with a parent/guardian proctor (Iowa-licensed) if within 30 days of 14th birthday and under 18, computer (not phone/tablet), link expires after 72 hours; or at participating schools (Skip the Trip); otherwise by appointment at DMV/county treasurer
- Retake rules: Admin code 761-604.9(4): retest at the department's discretion; no fixed wait verified
- Official page: https://iowadot.gov/dmv-services/frequently-asked-questions-dmv
- Sources: https://iowadot.gov/dmv-services/frequently-asked-questions-dmv, https://iowadot.gov/drivers-licenses-ids/driver-education/online-permit-test-skip-trip, https://iowadot.gov/drivers-licenses-ids/get-or-renew-drivers-licenses-ids-permits/under-18-permit-license-or-id/instruction-permit-under-age-18, https://iowadot.gov/drivers-licenses-ids/get-or-renew-drivers-licenses-ids-permits/under-18-permit-license-or-id/intermediate-license, https://iowadot.gov/drivers-licenses-ids/driver-education/manuals-practice-tests/take-practice-test, https://iowadot.gov/media/7308/download?inline=, https://iowadot.gov/media/14165/download?inline=, https://www.legis.iowa.gov/docs/iac/chapter/761.604.pdf
- Gaps: Time limit, test languages, retake wait and total supervised hours not found; FAQ notes the online test can end early once 80% is reached. Check https://iowadot.gov/drivers-licenses-ids/get-or-renew-drivers-licenses-ids-permits/under-18-permit-license-or-id for GDL hours.

### NV - Nevada
- Agency: Nevada Department of Motor Vehicles
- Test name: Written knowledge test (Class C instruction permit)
- Questions: 25
- Passing: 20 of 25 (80%)
- Time limit: 60 minutes online; no time limit in person
- Min permit age: 15 1/2
- Gdl summary: Permit held at least 6 months before license if under 18; 50 hours supervised driving incl. 10 at night (100 hours incl. 10 at night if no driver ed school within 30 miles); driver ed required; 6 months violation-free.
- Manual title: Nevada Driver's Handbook (DMV 700)
- Manual url: https://dmv.nv.gov/pdfforms/dlbook.pdf
- Manual edition: March 2024
- Languages: Online: English, Spanish. In person: English, Spanish, audio; oral exam on request
- Online test: Yes for teens: KnowTo Drive Nevada online test, 60 minutes, English/Spanish
- Retake rules: Online: retake next day (after 24 hours if disqualified); $10 retest fee; $25 initial testing fee
- Official page: https://dmv.nv.gov/wtestteens.htm
- Sources: https://dmv.nv.gov/wtestteens.htm, https://dmv.nv.gov/pdfforms/dlbook.pdf
- Gaps: None major. In-person retake wait not stated beyond $10 retest fee.

### AR - Arkansas
- Agency: Arkansas State Police Driver Examination (testing); DFA Revenue Offices (issuance)
- Test name: Driver license knowledge exam (instruction permit)
- Min permit age: 14
- Gdl summary: Instruction permit at 14 (valid 2 years). Learner's license 14-16 and intermediate license 16-18 require knowledge, vision and skills tests; intermediate license restricted (21+ licensed driver) for 6 months from permit issue or until 16th birthday. No supervised hour count found.
- Manual title: Arkansas Driver License Study Guide, Volume 1
- Manual url: https://media.ark.org/dps/Arkansas-DL-Study-Guide-English_11122026.pdf
- Manual edition: Edition 10, November 2026 (file dated 11/12/2026)
- Languages: Study guides in English, Spanish (01/2018), Vietnamese (02/2024); oral test appointment type for learning differences; audio testing available
- Online test: No official online exam found; official practice test web/app (AR Driver Testing) only
- Retake rules: $5.00 fee per written exam (Act 1289 of 2015); retake wait not found
- Official page: https://dps.arkansas.gov/law-enforcement/arkansas-state-police/services-programs/driver-examination/
- Sources: https://dps.arkansas.gov/law-enforcement/arkansas-state-police/services-programs/driver-examination/, https://media.ark.org/dps/Arkansas-DL-Study-Guide-English_11122026.pdf, https://www.dps.arkansas.gov/wp-content/uploads/2020/05/Audio-Testing-Instructions.pdf
- Gaps: Question count and passing score not stated in study guide or DPS page. ASP Audio Testing Instructions PDF (now 404 at https://www.dps.arkansas.gov/wp-content/uploads/2020/05/Audio-Testing-Instructions.pdf) said test takers may skip 2 questions and finish once they reach 20 correct answers, suggesting 20 correct needed (likely 25 questions, 80%) but not explicit. Ask ASP Driver Exam (https://dps.arkansas.gov/law-enforcement/arkansas-state-police/services-programs/driver-examination/). Retake wait and time limit also unverified.

### KS - Kansas
- Agency: Kansas Department of Revenue, Division of Vehicles
- Test name: Written (knowledge) test
- Questions: 25
- Min permit age: 14
- Gdl summary: Instruction permit at 14; must hold 1 year before restricted license (K.S.A. 8-2,101); 25 supervised hours at 15, 50 hours with 10 at night by 16 (affidavit). Driver ed completion (DE-99) can replace the written test.
- Manual title: Kansas Driving Handbook (Non-Commercial Driver's Manual)
- Manual url: https://www.ksrevenue.gov/pdf/dlhb.pdf
- Manual edition: AAMVA 09 Model Test Version, revised February 2022
- Languages: Spanish handbook available (https://www.ksrevenue.gov/pdf/dlhb-sp.pdf); test languages not verified
- Online test: Yes: KnowTo Drive Online at ks.knowtodrive.com (launched April 1, 2021), laptop/desktop; $10 first test, $8.50 retest
- Retake rules: $8.50 per online re-test; wait period not found
- Official page: https://www.ksrevenue.gov/pdf/dlhb.pdf
- Sources: https://www.ksrevenue.gov/pdf/dlhb.pdf, https://www.ksrevenue.gov/dovgdl.html, https://www.ksrevenue.gov/dovteenfaq.html, https://www.ksrevenue.gov/press/2021/pr04062021.html, https://www.ksrevenue.gov/dovdlfaq.html, https://www.ksrevenue.gov/pdf/dlhb-sp.pdf
- Gaps: Passing score not found on ksrevenue.gov or handbook; check Kansas Administrative Regulations art. 92-52 (https://sos.ks.gov/publications/pubs_kar_Regs.aspx?KAR=92-52-1&Srch=Y, failed to load) or ask KDOR. Time limit, test languages and retake wait also unverified.

### MS - Mississippi
- Agency: Mississippi Department of Public Safety, Driver Service Bureau
- Test name: Computerized exam (learner's permit knowledge exam)
- Questions: 20
- Passing: 16 of 20 (80%)
- Min permit age: 15 (must be enrolled in school)
- Gdl summary: Learner's permit held 12 months before Class R license (17+ may get both same day); permit valid 2 years, $7. Parent/guardian/teacher affidavit of at least 50 hours supervised driving accepted in lieu of skills exam.
- Manual title: Mississippi Driver's License Manual
- Manual url: https://www.driverservicebureau.dps.ms.gov/sites/default/files/2025-02/1.15.2025%20Revised%20MDPS%20Driver's%20Manual.pdf
- Manual edition: Revised December 2024 (file 1.15.2025)
- Languages: Headset audio option reads questions aloud; Spanish manual available; test languages not verified
- Online test: No, in person only
- Retake rules: 2023 manual: retake the following business day; after 3 failed attempts wait 30 days. Cheating or banned items: test cancelled, no retest for 6 months.
- Official page: https://www.driverservicebureau.dps.ms.gov/Drivers/Learners_Permit
- Sources: https://www.driverservicebureau.dps.ms.gov/Drivers/Learners_Permit, https://www.driverservicebureau.dps.ms.gov/sites/default/files/2025-02/1.15.2025%20Revised%20MDPS%20Driver's%20Manual.pdf, https://www.driverservicebureau.dps.ms.gov/sites/default/files/2023-07/MDPS%20Driver's%20Manual_23_0.pdf, https://www.driverservicebureau.dps.ms.gov/node/358
- Gaps: Question count (20, Appendix B), 80% pass and retake rules come from the 2023 manual; the current Dec 2024 manual no longer states them. Confirm with DSB at https://www.driverservicebureau.dps.ms.gov/Drivers/Learners_Permit. Time limit unverified.

### NM - New Mexico
- Agency: New Mexico Taxation and Revenue Department, Motor Vehicle Division (MVD)
- Test name: MVD Knowledge Exam
- Min permit age: 15
- Gdl summary: Instructional permit at 15 with enrollment in approved driver ed (incl. DWI component); hold at least 6 months (each violation adds 30 days); 50 hours supervised incl. 10 at night with a 21+ driver licensed 3+ years.
- Manual title: New Mexico Driver Manual
- Manual url: https://www.mvd.newmexico.gov/wp-content/uploads/2020/12/English-Drivers-Manualver11.19.19.pdf
- Manual edition: ver 11.19.19 (uploaded Dec 2020)
- Online test: Not found; MVD-contracted driver ed schools may give the exam
- Retake rules: MVD Procedures Manual ch. 2: no more than twice in a single week; after 3 failures (written or road) wait 6 months from application date
- Official page: https://www.mvd.newmexico.gov/nm-drivers-licenses-ids/drivers-license/apply-for-a-learners-permit/
- Sources: https://www.mvd.newmexico.gov/nm-drivers-licenses-ids/drivers-license/apply-for-a-learners-permit/, https://www.mvd.newmexico.gov/wp-content/uploads/2020/12/English-Drivers-Manualver11.19.19.pdf, https://www.mvd.newmexico.gov/chapter-2-non-commercial-license/, https://www.srca.nm.gov/parts/title18/18.019.0005.html
- Gaps: Question count, passing score, languages and time limit not on any MVD page, manual or 18.19.5 NMAC (80% rule there is CDL-only, 18.19.5.111). Ask MVD or check https://www.mvd.newmexico.gov/resources/mvd-procedures-manuals/. Confirm whether a newer driver manual than ver 11.19.19 exists.

### NE - Nebraska
- Agency: Nebraska Department of Motor Vehicles
- Test name: Class O written test (Learner's Permit LPD)
- Questions: 25
- Passing: 20 of 25 (80%)
- Min permit age: 15 (LPD; may apply 60 days early); School Learner's Permit LPE at 14
- Gdl summary: POP at 16 requires LPE/SCP/LPD held at least 6 months (fewer than 3 points) plus either a DMV-approved driver safety course or a 50-hour certification with 10 hours between sunset and sunrise. LPD valid 1 year.
- Manual title: Nebraska Class O Driver's Manual
- Manual url: https://dmv.nebraska.gov/sites/default/files/doc/Class%20O%20Drivers%20Manual-English%201-2025.pdf
- Manual edition: January 2025
- Languages: Tablet written and audio versions in English, Spanish, ASL; 24-question non-verbal picture test (miss up to 4) for others
- Online test: No; automated testing machines at DMV offices
- Retake rules: Not the same day; tests 1-5 one day between tests; after 6th failure take approved driver training course or wait 90 days. Passed written test valid 6 months.
- Official page: https://dmv.nebraska.gov/dl/learners-permit
- Sources: https://dmv.nebraska.gov/dl/learners-permit, https://dmv.nebraska.gov/sites/default/files/doc/DLE%20ENTIRE%20MANUAL%2023Dec2024.pdf, https://dmv.nebraska.gov/sites/default/files/doc/Class%20O%20Drivers%20Manual-English%201-2025.pdf
- Gaps: Time limit not stated. Test facts come from the DMV examiner manual (Dec 23, 2024).

### ID - Idaho
- Agency: Idaho Transportation Department (ITD), Division of Motor Vehicles
- Test name: Class D knowledge test
- Questions: 40
- Passing: 34 of 40 (85%; may miss up to 6)
- Min permit age: 14 1/2 (driver training permit); knowledge test taken before licensing, license at 15
- Gdl summary: Under 17: driver ed (30 hr class, 6 hr behind wheel, 6 hr observation) from 14 1/2; driver training permit becomes Supervised Instruction Permit; at least 6 months supervised driving and 50 hours incl. 10 at night; license at 15.
- Manual title: Idaho Driver's Handbook
- Manual url: https://itd.idaho.gov/wp-content/uploads/2026/04/driver_manual.pdf
- Manual edition: July 2026
- Languages: English, Arabic, Chinese, Farsi, French, Korean, Russian, Serbo-Croatian, Spanish, Swahili, Vietnamese, ASL
- Online test: Not found
- Retake rules: Wait 3 days after failing and pay the knowledge test fee again ($5.00)
- Official page: https://itd.idaho.gov/wp-content/uploads/2026/04/driver_manual.pdf
- Sources: https://itd.idaho.gov/wp-content/uploads/2026/04/driver_manual.pdf, https://itd.idaho.gov/wp-content/uploads/2025/04/3506_gdlfactsheet.pdf, https://itd.idaho.gov/dmv/young-drivers/, https://itd.idaho.gov/guide/taking-the-drivers-test/
- Gaps: Time limit unverified. For under-17 applicants the knowledge test is taken at the licensing stage (not to get the driver training permit); site copy should not call it a permit test without that note.

### WV - West Virginia
- Agency: West Virginia Division of Motor Vehicles
- Test name: Knowledge examination (Level 1 GDL instruction permit)
- Questions: 25
- Passing: 19 of 25 (76%)
- Time limit: Timed; unanswered questions at the limit count as incorrect (length not stated)
- Min permit age: 15
- Gdl summary: Level 1 permit 15 to under 18; held 6 months (180 days conviction-free) before Level 2 at 16; 50 hours certified incl. 10 at night (or driver ed card).
- Manual title: West Virginia Driver's Licensing Handbook
- Manual url: https://webapps.transportation.wv.gov/TWS/DMV/Drivers_Licensing_Handbook.pdf
- Manual edition: Revised 07/2026
- Languages: Audio version with headphones for reading impaired; other languages not verified
- Online test: DMV site lists 'Online Driver's License Testing'; details not verified
- Retake rules: $7.50 fee per attempt; wait period not found
- Official page: https://webapps.transportation.wv.gov/TWS/DMV/Drivers_Licensing_Handbook.pdf
- Sources: https://webapps.transportation.wv.gov/TWS/DMV/Drivers_Licensing_Handbook.pdf, https://dmv.wv.gov/graduated-drivers-licensing-gdl, https://dmv.wv.gov/driver-services/drivers/drivers-licensing-handbooks, https://dmv.wv.gov/driver-services/drivers/sample-drivers-test, https://code.wvlegislature.gov/17B-2-7/
- Gaps: Handbook says 'at least 25 questions' and 19 of 25 to pass. Time limit length, languages, online testing details and retake wait unverified; check https://dmv.wv.gov/driver-services/drivers/sample-drivers-test menu link 'Online Driver's License Testing'.

### HI - Hawaii
- Agency: Hawaii DOT (rules) with county driver licensing offices (e.g., City and County of Honolulu CSD)
- Test name: Class 3 instruction permit written knowledge test
- Questions: 30
- Passing: 24 of 30 (80%)
- Time limit: 60 minutes (online test)
- Min permit age: 15 1/2
- Gdl summary: Permit at 15 1/2; hold 180 days before provisional license at 16; supervising driver 21+; 11 pm-5 am only with parent/guardian. No supervised hour count found.
- Manual title: Official Hawaii Driver's Manual
- Manual url: https://hidot.hawaii.gov/highways/files/2021/03/2020-Hawaii-Drivers-Manual_5.375x8.375_Revised-FInal_WEB.pdf
- Manual edition: 2020 (posted March 2021)
- Languages: Online: English and Spanish; HAR 19-122-10 allows oral exams and other director-approved languages
- Online test: Yes, webcam remote test per county (Honolulu $12, Hawaii County $11, Kauai $20, Maui $25); computer only
- Retake rules: Honolulu online: max twice per day, full fee each time, wait 7 days after a knowledge failure. Hawaii County: wait 7 days after fail or disqualification.
- Official page: https://www.honolulu.gov/csd/online-permit-test/
- Sources: https://www.honolulu.gov/csd/online-permit-test/, https://www.honolulu.gov/csd/graduated-driver-licensing-program-gdl/, https://www.vrl.hawaiicounty.gov/driver-s-licensing/online-written-test, https://hidot.hawaii.gov/highways/files/2020/10/19-122-Ramseyer-8-3-20-FB.pdf, https://hidot.hawaii.gov/highways/files/2021/03/2020-Hawaii-Drivers-Manual_5.375x8.375_Revised-FInal_WEB.pdf
- Gaps: 80% pass rule is from HAR 19-122-10(f) as shown in the 2020 Ramseyer amendment draft; confirm against the current adopted HAR at https://hidot.hawaii.gov. In-office time limit and any newer manual edition unverified.

### NH - New Hampshire
- Agency: New Hampshire Department of Safety, Division of Motor Vehicles
- Test name: Knowledge exam (no learner's permit)
- Passing: 80%
- Time limit: Up to 60 minutes (Saf-C 1005.02(a))
- Min permit age: No learner's permit issued; practice driving from 15 1/2 with proof of age
- Gdl summary: NH does not issue learner's permits. From 15 1/2 a teen may practice with a parent/guardian or licensed adult 25+ in the front seat, carrying proof of age. Driver ed required under 18, plus 40 hours additional supervised driving; license (Youth Operator) at 16 after vision, knowledge and road tests.
- Manual title: New Hampshire Driver's Manual
- Manual url: https://www.dmv.nh.gov/sites/g/files/ehbemt416/files/inline-documents/nhdm.pdf
- Languages: English, French, Spanish, Arabic, Mandarin, Portuguese, Farsi, ASL; optional audio with headphones
- Online test: No; appointment required at DMV
- Retake rules: Wait 10 calendar days after a failed exam; caught cheating: no sooner than 30 days (Saf-C 1005.02(b))
- Official page: https://www.dmv.nh.gov/drivers-licensenon-driver-ids/driver-licensing-testing-requirements
- Sources: https://www.dmv.nh.gov/drivers-licensenon-driver-ids/driver-licensing-testing-requirements, https://www.dmv.nh.gov/drivers-licensenon-driver-ids/apply-your-first-drivers-licensenon-driver-id/driver-education/learning-to-drive, https://www.dmv.nh.gov/drivers-licensenon-driver-ids/driver-licensing-requirements-minors, https://www.gc.nh.gov/rules/state_agencies/saf-c1000.html
- Gaps: Confirmed: no learner's permit (DMV Learning to Drive page). Exact question count not published; Saf-C 1005.01 says 'up to 50' multiple choice questions. Night-hour split of the 40 supervised hours not verified. Manual PDF failed to load, edition unknown: check https://www.dmv.nh.gov/sites/g/files/ehbemt416/files/inline-documents/nhdm.pdf. The knowledge test is a license test, not a permit test.

### ME - Maine
- Agency: Maine Bureau of Motor Vehicles (Secretary of State)
- Test name: Driver's license knowledge test (learner's permit)
- Questions: 30
- Passing: 24 of 30 (80%)
- Min permit age: 15
- Gdl summary: Learner's permit must be held 6 months before license (under 21); 70 hours of driving including 10 at night (29-A MRSA 1304). Permit valid 2 years.
- Manual title: Maine Driver's License Manual
- Manual url: https://www.maine.gov/sos/sites/maine.gov.sos/files/inline-files/Maine%20Driver%20License%20Manual_1.pdf
- Official page: https://www.maine.gov/sos/bmv/licenses/exam.html
- Sources: https://www.maine.gov/sos/bmv/licenses/exam.html, https://legislature.maine.gov/statutes/29-A/title29-Asec1304.html
- Gaps: maine.gov BMV pages and manual PDFs returned 403 to automated fetch, except the older exam page (30 questions, 24 correct). Not verified: time limit, languages, online option, retake wait, manual edition (a copy at https://www.maine.gov/sos/sites/maine.gov.sos/files/content/assets/motoristhandbook.pdf is titled Rev 11/23 in search results but could not be opened). Also confirm the newer page https://www.maine.gov/sos/bmv/driver-licenses-and-ids/car-license/drivers-license-exam still says 30/24.

### MT - Montana
- Agency: Montana Department of Justice, Motor Vehicle Division (MVD)
- Test name: Written knowledge test (Non-Commercial Learner Permit, NCLP)
- Min permit age: 14 1/2 (in or completed state-approved traffic education); otherwise 15 with completed driver education or 16 without
- Gdl summary: NCLP must be held 6 consecutive months (MVD page: 6 months + 1 day) for drivers under 18; 50 hours supervised driving including 10 at night.
- Manual title: Montana Driver Manual
- Manual url: https://mvdmt.gov/wp-content/uploads/2026/05/25-0100M-Montana-Driver-Manual-English-05.26.pdf
- Manual edition: Cover says Revised April 2024; file posted as 25-0100M 05.26
- Official page: https://mvdmt.gov/new-driver-license/drivers-under-18/
- Sources: https://mvdmt.gov/new-driver-license/drivers-under-18/, https://mvdmt.gov/wp-content/uploads/2026/05/25-0100M-Montana-Driver-Manual-English-05.26.pdf, https://mvdmt.gov/new-driver-license/adult-driver-license/
- Gaps: Question count, passing score, time limit, languages, online option and retake rules not stated on MVD pages or in the manual. Check ARM 23.3.207 Examinations Failed (https://rules.mt.gov/gateway/RuleNo.asp?RN=23.3.207, would not load) and ARM subchapter 23.3.1 for written test scoring, or call MVD 406-444-1772. Note manual permit age wording (14 1/2 / 15 / 16) differs slightly from the under-18 page (15 without traffic ed, 14.5 with).

### RI - Rhode Island
- Agency: Rhode Island Division of Motor Vehicles (DMV)
- Test name: Computerized knowledge exam (Limited Learner/Instruction Permit)
- Questions: 40
- Passing: 70% (stated by CCRI, whose driver ed final exam serves as the DMV knowledge test)
- Time limit: 90 minutes maximum
- Min permit age: 16 (driver education may start at 15 years 10 months)
- Gdl summary: Permit must be held 6 months before the road test (under 18; 30 days if 18+); 50 hours supervised driving including 10 at night.
- Manual title: Rhode Island Driver's Manual
- Manual url: https://dmv.ri.gov/media/966/download?language=en
- Manual edition: April 2024
- Languages: Available in other languages upon request
- Online test: No; taken at the DMV main office in Cranston by online reservation (or as the CCRI driver ed final exam)
- Official page: https://dmv.ri.gov/licenses-permits-ids/permits-tests/new-license-permits
- Sources: https://dmv.ri.gov/licenses-permits-ids/permits-tests/new-license-permits, https://dmv.ri.gov/media/966/download?language=en, https://www.ccri.edu/workforce/transportation/DriverEd.html
- Gaps: Passing score for the DMV-administered computerized exam not found on dmv.ri.gov; 70% comes from CCRI (state community college that runs RI driver ed). Confirm with DMV manual section I (https://dmv.ri.gov/media/966/download?language=en) or RI regs. Retake waiting period after failing the knowledge exam not stated.

### DE - Delaware
- Agency: Delaware Division of Motor Vehicles (DelDOT DMV)
- Test name: Class D knowledge test
- Questions: 32
- Passing: 26 of 32 (81%)
- Min permit age: 16 (GDL Level One permit, under 18)
- Gdl summary: Level One permit holder supervised at all times for the first 6 months; sponsor certifies 50 hours of driving including 10 at night. Adults: road test no sooner than 10 days (DMV page) / 30 days (manual) after passing the knowledge exam.
- Manual title: Delaware Driver Manual
- Manual url: https://dmv.de.gov/forms/driver_serv_forms/pdfs/dr_frm_manual.pdf
- Manual edition: July 2026
- Official page: https://dmv.de.gov/DriverServices/drivers_license/index.shtml?dc=dr_lic_written
- Sources: https://dmv.de.gov/DriverServices/drivers_license/index.shtml?dc=dr_lic_written, https://dmv.de.gov/DriverServices/faqs/index.shtml?dc=dr_faq_general, https://dmv.de.gov/forms/driver_serv_forms/pdfs/dr_frm_manual.pdf, https://dmv.de.gov/DriverServices/drivers_license/index.shtml?dc=dr_lic_apply
- Gaps: CONFLICT: the written-test page says 32 questions / 26 correct, but the DMV FAQ says 30 questions / 24 correct. Confirm which is current. Time limit, languages, online option and knowledge-test retake wait not found. Adult road test wait differs (10 days on dr_lic_apply page vs 30 days in manual). Check https://dmv.de.gov/DriverServices/faqs/index.shtml?dc=dr_faq_general and the manual testing section.

### SD - South Dakota
- Agency: South Dakota Department of Public Safety, Driver Licensing Program
- Test name: Knowledge test (instruction permit)
- Passing: 80% or higher
- Min permit age: 14
- Gdl summary: Instruction permit held 275 continuous days (180 with approved driver education) before restricted minor's permit; 50 hours supervised driving including 10 in inclement weather and 10 at night (SDCL 32-12-11, 32-12-12).
- Manual title: South Dakota Driver License Manual
- Manual url: https://www.sd.gov/sys_attachment.do?sys_id=d5f0bacd87934350e0410f28cebb35bf
- Manual edition: Revised 11/2024
- Languages: Manual and application in English and Spanish; test languages not stated
- Online test: Not stated; testing appointments must be scheduled at a driver exam station
- Retake rules: May not retest before the next working day; 3 attempts per fee within 6 months; caught cheating means a minimum 2-week wait
- Official page: https://www.sd.gov/kb_view.do?sys_kb_id=24f07acd87934350e0410f28cebb35a4&sysparm_class_name=kb_knowledge
- Sources: https://www.sd.gov/kb_view.do?sys_kb_id=24f07acd87934350e0410f28cebb35a4&sysparm_class_name=kb_knowledge, https://www.sd.gov/sys_attachment.do?sys_id=d5f0bacd87934350e0410f28cebb35bf, https://sdlegislature.gov/Statutes/32-12-11, https://sdlegislature.gov/Statutes/32-12-12
- Gaps: Question count, time limit and test languages not found (dps.sd.gov pages blocked automated fetch). Check https://dps.sd.gov/driver-licensing/teen-drivers. 2026 SD bills on driver licensing exist (e.g. https://sdlegislature.gov/Session/Bill/26344/294112?Year=2026); confirm GDL holding period and hours are unchanged.

### ND - North Dakota
- Agency: North Dakota Department of Transportation (NDDOT) Driver License Division
- Test name: Rules of the Road (non-commercial Class D) knowledge test
- Min permit age: 14
- Gdl summary: Ages 14-15: hold permit at least 12 months, complete driver education and 50 hours practice driving. Ages 16-17: hold permit at least 6 months.
- Manual title: Noncommercial Driver License Manual (Class D) 2025-2027
- Manual url: https://www.dot.nd.gov/sites/www/files/documents/Drivers%20-%20documents/noncommercial-manual.pdf
- Manual edition: Revised 2025 (2025-2027)
- Languages: Arabic, Chinese, Dari, English, French, Nepali, Pashto, Russian, Serbo-Croatian, Somali, Spanish, Swahili, Turkish, Vietnamese; automated ASL and audio testing at 8 offices
- Online test: Yes, online knowledge test at nd.knowtodrive.com (then an appointment to get the permit)
- Retake rules: One attempt per day; $5 per attempt
- Official page: https://www.dot.nd.gov/driver/how-apply-learners-permit
- Sources: https://www.dot.nd.gov/driver/how-apply-learners-permit, https://www.dot.nd.gov/sites/www/files/documents/Drivers%20-%20documents/noncommercial-manual.pdf
- Gaps: Question count, passing score and time limit not stated on NDDOT page or manual. Check NDAC 37-08 (https://ndlegis.gov/information/acdata/html/37-08.html) or the NDDOT online study guide.

### AK - Alaska
- Agency: Alaska Department of Administration, Division of Motor Vehicles (DMV)
- Test name: Written knowledge test (instruction permit)
- Min permit age: 14
- Gdl summary: Ages 16-17 must hold permit 6 months before provisional license; 40 hours certified driving including 10 in progressively challenging conditions (bad weather, night). Permit valid 2 years, renewable once.
- Manual title: Alaska Driver Manual
- Manual url: https://dmv.alaska.gov/media/t5ef5vi2/dlman.pdf
- Manual edition: Rev. 10/2025
- Languages: Online KnowToDrive test offers multiple languages and audio playback; at DMV a reader may read questions to applicants who understand English but cannot read
- Online test: Yes, ak.knowtodrive.com (fees may apply)
- Retake rules: If failed, may retake the following day
- Official page: https://dmv.alaska.gov/credential-services/instruction-permit/
- Sources: https://dmv.alaska.gov/credential-services/instruction-permit/, https://dmv.alaska.gov/media/t5ef5vi2/dlman.pdf
- Gaps: Question count, passing score and time limit not in manual or permit page. Check Alaska regs 2 AAC 90 or the online test page https://dmv.alaska.gov/credential-services/credential-services/credential-cards/online-knowledge-test/ (rendered empty).

### DC - District of Columbia
- Agency: DC Department of Motor Vehicles (DC DMV)
- Test name: GRAD / Learner Permit Knowledge Test
- Time limit: 75 minutes (GRAD / learner permit test); 60 minutes for standard non-commercial test
- Min permit age: 16
- Gdl summary: Learner permit held at least 6 months and 40 hours supervised driving (tutor 21+) before provisional license; 10 hours night driving certified before full license with conditions.
- Manual title: DC DMV Automobile Driver Manual
- Manual url: https://dmv.dc.gov/publication/dc-dmv-automobile-driver-manual
- Manual edition: Publication page dated Jan 22, 2024 (manual hosted on issuu)
- Languages: English, Amharic, Arabic, Cantonese, French, German, Japanese, Korean, Mandarin, Portuguese, Russian, Spanish, Tagalog, Thai, Vietnamese; from Dec 15, 2025 also Turkish, Hungarian, Finnish, Danish, Indonesian, Dutch, Farsi, Italian, Swedish; audio-assisted tests available
- Online test: Yes, virtual proctored test by appointment (standard and GRAD tests only), or at a Test Proctoring Center; fee charged pass or fail
- Retake rules: Wait three full calendar days; after 6 failures within 12 months, no 7th attempt until 12 months after the first failure; cheating means 60-day wait. Passing result must be used within 14 business days.
- Official page: https://dmv.dc.gov/service/knowledge-tests
- Sources: https://dmv.dc.gov/service/knowledge-tests, https://dmv.dc.gov/service/learner-permits-and-provisional-licenses, https://dmv.dc.gov/service/obtain-real-id-learner-permit, https://dmv.dc.gov/publication/dc-dmv-automobile-driver-manual, https://dmv.dc.gov/sites/default/files/dc/sites/dmv/publication/attachments/form_40_hours.pdf, https://code.dccouncil.gov/us/dc/council/code/sections/50-1401.01, https://dmv.dc.gov/node/1119121, https://dmv.dc.gov/release/dc-dmv-introduces-virtual-knowledge-test-option-new-drivers
- Gaps: Question count and passing score not stated on DC DMV pages. Check the manual (issuu link on https://dmv.dc.gov/publication/dc-dmv-automobile-driver-manual) or 18 DCMR chapter 1 at dcregs.dc.gov.

### VT - Vermont
- Agency: Vermont Department of Motor Vehicles (Agency of Transportation)
- Test name: Learner's permit knowledge test (online)
- Questions: 20
- Passing: 16 of 20 (80%)
- Min permit age: 15
- Gdl summary: Learner's permit held at least 1 year before junior license; 40 hours practice driving including 10 at night (in addition to driver education).
- Manual title: Vermont Driver's Manual (VN-007)
- Manual url: https://dmv.vermont.gov/sites/dmv/files/documents/VN-007-Drivers_Manual.pdf
- Manual edition: 2025 (cover); VN-007 07/2024
- Online test: Yes, test is online only through mydmv.vermont.gov (no longer taken in DMV offices)
- Retake rules: Wait at least one day after failing; unlimited attempts
- Official page: https://dmv.vermont.gov/licenses/new/learners-permit
- Sources: https://dmv.vermont.gov/licenses/new/learners-permit, https://dmv.vermont.gov/sites/dmv/files/documents/VN-007-Drivers_Manual.pdf
- Gaps: Time limit and test languages not stated (manual offered in audio and interactive versions; parent may read test for IEP students). Check https://mydmv.vermont.gov test instructions.

### WY - Wyoming
- Agency: Wyoming Department of Transportation (WYDOT) Driver Services
- Test name: Class C written test (automated testing system)
- Passing: 80% minimum (WYDOT Driver's Licenses rules, Chapter 1)
- Min permit age: 15 (regular learner's permit; restricted permit at 14-15 with Highway Patrol approval)
- Gdl summary: Learner's permit held at least 10 days; intermediate permit at 16 requires 50 hours behind the wheel including 10 at night.
- Manual title: Rules of the Road, State of Wyoming Driver License Manual
- Manual url: https://www.dot.state.wy.us/files/live/sites/wydot/files/shared/Driver_Services/Help%20Documents%20and%20Manuals/2021%20Drivers%20License%20manual_ClassC_web.pdf
- Manual edition: 2021
- Languages: English only; interpreter allowed for non-commercial written tests; oral (audio by phone) option available
- Online test: No; taken at a driver exam office when applying for the permit
- Retake rules: Same written test may be taken only twice in one day. Manual also says applicants who miss 13 or more questions must wait three days to retest.
- Official page: https://www.dot.state.wy.us/home/driver_license_records/driver-license/testing.html
- Sources: https://www.dot.state.wy.us/home/driver_license_records/driver-license/testing.html, https://www.dot.state.wy.us/home/driver_license_records/driver-license/learner-permits.html, https://www.dot.state.wy.us/files/live/sites/wydot/files/shared/Driver_Services/Help%20Documents%20and%20Manuals/2021%20Drivers%20License%20manual_ClassC_web.pdf, https://wyoleg.gov/ARULES/2009/AR09-008dot.pdf
- Gaps: Question count and time limit not stated. The 80% rule is from the 2009 filed WYDOT Chapter 1 rules (https://wyoleg.gov/ARULES/2009/AR09-008dot.pdf); confirm the current rule at rules.wyo.gov. The '13 or more questions' three-day wait sits in the manual's skills-test paragraph, so confirm it applies to the written test.

## National: MUTCD adoption and sign image rights

## Driver's permit practice tests (#1162) - national MUTCD research

Researched 2026-12-04. Official sources only (FHWA MUTCD site, Federal Register via govinfo.gov, eCFR, US Code via govinfo.gov). Every page below was fetched on 2026-12-04.

### 1. MUTCD 11th Edition: dates and adoption deadline

| Item | Fact | Source |
|---|---|---|
| 11th Edition final rule published | December 19, 2023 (88 FR 87672, FHWA Docket FHWA-2020-0001, RIN 2125-AF85) | https://www.govinfo.gov/content/pkg/FR-2023-12-19/html/2023-27178.htm |
| 11th Edition effective date | January 18, 2024 ("DATES: Effective on January 18, 2024") | https://www.govinfo.gov/content/pkg/FR-2023-12-19/html/2023-27178.htm |
| Manual's own date | December 2023 | https://mutcd.fhwa.dot.gov/kno_11th_Edition.htm |
| Adoption rule | "States and other Federal agencies shall adopt changes issued by the FHWA to the National MUTCD within two years from the effective date of the final rule." 23 CFR 655.603(b)(3) | https://www.ecfr.gov/current/title-23/part-655#p-655.603(b)(3) |
| State adoption deadline, 11th Edition | January 18, 2026. FHWA: "by January 18, 2026 States will be required to adopt the National Manual or have a State MUTCD/supplement that is in substantial conformance with the National Manual." | https://mutcd.fhwa.dot.gov/resources/state_info/index.htm |
| Substantial conformance | State MUTCD or supplement must conform at minimum to the national Standard statements; FHWA Division Administrators approve. 23 CFR 655.603(b)(1) | https://www.ecfr.gov/current/title-23/part-655#p-655.603(b)(1) |
| Auto-adopt states | States that adopt automatically on the effective date may be allowed to install devices from existing inventory / approved plans that comply with the previous MUTCD during the two-year period. 23 CFR 655.603(b)(3) | https://www.ecfr.gov/current/title-23/part-655#p-655.603(b)(3) |

#### NEW since the 11th Edition: Revision 1 (important for question wording)

| Item | Fact | Source |
|---|---|---|
| Current edition | "11th Edition of the MUTCD with Revision 1, dated December 2025" is the current official edition | https://mutcd.fhwa.dot.gov/kno_11th_Editionr1.htm |
| Revision 1 final rule | Published March 5, 2026, 91 FR 10771, FHWA Docket FHWA-2024-0074, RIN 2125-AG15 | https://www.govinfo.gov/content/pkg/FR-2026-03-05/html/2026-04365.htm |
| Revision 1 effective date | March 5, 2026 (effective immediately; technical corrections and editorial changes only, "no substantive impact") | https://www.govinfo.gov/content/pkg/FR-2026-03-05/html/2026-04365.htm |
| 23 CFR 655.601(d)(2)(i) now reads | "MUTCD, 11th Edition, December 2023, with Revision 1 incorporated, FHWA, December 2025" | https://www.govinfo.gov/content/pkg/FR-2026-03-05/html/2026-04365.htm |
| Revision 1 adoption deadline | Not stated by FHWA. Applying the two-year rule in 655.603(b)(3) to the March 5, 2026 effective date gives March 5, 2028 (my derivation, not an FHWA statement). | https://www.ecfr.gov/current/title-23/part-655#p-655.603(b)(3) |
| Structure | Revision 1 keeps the same Part/Chapter/Section numbering. I diffed every "Section X.NN" entry in the Dec 2023 TOC against the Rev 1 TOC: 954 identical section titles. | https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/11thcovtoc.pdf and https://mutcd.fhwa.dot.gov/pdfs/11th_Editionr1/11thcovtocr1.pdf |

Recommended citation for question Source URLs: https://mutcd.fhwa.dot.gov/kno_11th_Editionr1.htm (current) plus the chapter PDF, e.g. https://mutcd.fhwa.dot.gov/pdfs/11th_Editionr1/Chapter2br1.pdf

### 2. State adoption status

FHWA page: https://mutcd.fhwa.dot.gov/resources/state_info/index.htm (HTML last-modified Mar 5, 2026)

**The page is NOT current for the 11th Edition.** It says: "This webpage will be updated at the end of the 2-year adoption period for the 11th Edition to reflect the States adoption of the National MUTCD." As of 2026-12-04 (almost 11 months after the Jan 18, 2026 deadline) it has not been updated. The only data it shows is a map titled "Adoption of the 2009 MUTCD." The map image (https://mutcd.fhwa.dot.gov/resources/images/states/statesmutcdmap.gif) has a server last-modified date of Jan 2, 2014, so it reflects 2009-edition status as of roughly 2014. The per-state links on that page (e.g. https://mutcd.fhwa.dot.gov/resources/state_info/alabama/al.htm) all return FHWA's "page was not found" page; I checked all 52.

**So 11th Edition adoption status is unknown from FHWA for all 50 states + DC.** Each one needs checking on the state DOT site. The table below is the 2009-edition status only. Read it as "which model the state used last cycle", which usually but not always carries over.

How I read the map: the legend uses red = national MUTCD, blue = national MUTCD + State supplement, green = State MUTCD. I checked this against the alt text in a commented-out image map in the page source, and it matches for every state listed there except Utah (alt text says national; map shows green / State MUTCD). The map is the displayed, newer data. AK, DC, HI, ME, NH, NJ, and PR come from map color only.

Codes: N = national MUTCD; N+S = national MUTCD with State supplement(s); S = State MUTCD.

| State | 2009-edition status (FHWA map) | Edition shown | 11th Ed status |
|---|---|---|---|
| Alabama | N+S | 2009 | unknown |
| Alaska | N+S | 2009 | unknown |
| Arizona | N+S | 2009 | unknown |
| Arkansas | N | 2009 | unknown |
| California | S | 2009 | unknown |
| Colorado | N+S | 2009 | unknown |
| Connecticut | N | 2009 | unknown |
| Delaware | S | 2009 | unknown |
| District of Columbia | N+S | 2009 | unknown |
| Florida | N | 2009 | unknown |
| Georgia | N | 2009 | unknown |
| Hawaii | N | 2009 | unknown |
| Idaho | N+S | 2009 | unknown |
| Illinois | N+S | 2009 | unknown |
| Indiana | S | 2009 | unknown |
| Iowa | N+S | 2009 | unknown |
| Kansas | N | 2009 | unknown |
| Kentucky | N | 2009 | unknown |
| Louisiana | N | 2009 | unknown |
| Maine | N | 2009 | unknown |
| Maryland | S | 2009 | unknown |
| Massachusetts | N+S | 2009 | unknown |
| Michigan | S | 2009 | unknown |
| Minnesota | S | 2009 | unknown |
| Mississippi | N | 2009 | unknown |
| Missouri | S | 2009 | unknown |
| Montana | N | 2009 | unknown |
| Nebraska | N+S | 2009 | unknown |
| Nevada | N+S | 2009 | unknown |
| New Hampshire | N | 2009 | unknown |
| New Jersey | N | 2009 | unknown |
| New Mexico | N | 2009 | unknown |
| New York | N+S | 2009 | unknown |
| North Carolina | N+S | 2009 | unknown |
| North Dakota | N+S | 2009 | unknown |
| Ohio | S | 2009 | unknown |
| Oklahoma | N+S | 2009 | unknown |
| Oregon | N+S | 2009 | unknown |
| Pennsylvania | N+S | 2009 | unknown |
| Rhode Island | N | 2009 | unknown |
| South Carolina | N+S | 2009 | unknown |
| South Dakota | N | 2009 | unknown |
| Tennessee | N+S | 2009 | unknown |
| Texas | S | 2009 | unknown |
| Utah | S (map; older alt text said N) | 2009 | unknown |
| Vermont | N | 2009 | unknown |
| Virginia | N+S | 2009 | unknown |
| Washington | N+S | 2009 | unknown |
| West Virginia | N+S | 2009 | unknown |
| Wisconsin | N+S | 2009 | unknown |
| Wyoming | N+S | 2009 | unknown |
| (Puerto Rico, not in scope) | N+S | 2009 | unknown |

Totals for 50 + DC (2009 map): N = 17, N+S = 24, S = 10 (CA, DE, IN, MD, MI, MN, MO, OH, TX, UT).

Practical note for questions: permit-test sign questions should use national MUTCD sign designs. The 10 State-MUTCD states and the N+S states are where state-specific signs or wording may differ (e.g. California's CA MUTCD), so check before writing state-wave questions.

### 3. Image rights for sign artwork

| Point | Fact | Source |
|---|---|---|
| MUTCD is public domain | FHWA FAQ: "The MUTCD is in the public domain and as such it is not copyrighted. Individuals can use material from the online version of the MUTCD, such as tables, figures, and text quotations, without seeking permission from the FHWA." FHWA asks that you cite the source as the MUTCD, 11th Edition, published by FHWA, ideally with section and paragraph. | https://mutcd.fhwa.dot.gov/knowledge/faqs/faq_general.htm |
| Statute | 17 USC 105: "Copyright protection under this title is not available for any work of the United States Government..." | https://www.govinfo.gov/content/pkg/USCODE-2023-title17/html/USCODE-2023-title17-chap1-sec105.htm |
| SHS | No explicit FHWA copyright statement for SHS found on the SHS pages. It is an FHWA publication (US Government work), so 17 USC 105 applies by the same reasoning. This is an inference; no FHWA page says it about SHS specifically. | https://mutcd.fhwa.dot.gov/kno-shs_2024.htm |
| High-res figures | FHWA FAQ: the MUTCD Team "can provide, on request, copies of any MUTCD figure in high-resolution PDF or EPS format." | https://mutcd.fhwa.dot.gov/knowledge/faqs/faq_general.htm |

Official download locations:

- **11th Edition sign files (PDF, EPS, SVG) - use these.** SHS 2024 Edition phased releases. "Full-size, vector-based, undimensioned sign layouts in PDF, EPS, and SVG formats." Each release is a ZIP with one subfolder per sign designation, in all sizes: https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/index.htm
  - Release 1 (6/7/2024), new warning signs, 92.6 MB: https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/zip_files/2024_SHS_Release_1-New_Warning_Sign_Vector_Graphics.zip
  - Release 2 (9/27/2024), regulatory/TTC/school, 181 MB: https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/zip_files/2024_SHS_Release_2-New_Regulatory_TTC_School_Signs_Vector_Graphics.zip
  - Release 3 (12/20/2024), regulatory/warning/TTC/school, 2 files (265 MB + 401 MB): https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/zip_files/2024_SHS_Release_3-Regulatory_Warning_TTC_School_Signs_Vector_Graphics_1-of-2.zip and ..._2-of-2.zip
  - Release 4 (3/12/2025), regulatory/warning/TTC/school, 297 MB: https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/zip_files/2024_SHS_Release_4-Regulatory_Warning_TTC_School_Signs_Vector_Graphics.zip
  - Release 5 (8/29/2025), guide signs, 417 MB: https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/zip_files/2024_SHS_Release_5-Guide_Signs_Vector_Graphics.zip
  - Release 6 (2/10/2026), regulatory + guide, 566 MB: https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/zip_files/2024_SHS_Release_6-Signs_Vector_Graphics.zip
  - Each release also has dimensioned page PDFs and appendix PDFs on the same page.
- **Older signs (2009-era designs, EPS + PDF ZIPs per sign, no SVG):** https://mutcd.fhwa.dot.gov/shsm_interim/index.htm
- **SHS 2004 Edition PDFs** (Regulatory, Warning, Guide, School, etc.) and the 2012 Supplement: https://mutcd.fhwa.dot.gov/ser-shs_millennium.htm (2012 Supplement: https://mutcd.fhwa.dot.gov/SHSe/shs_2004_2012_sup.pdf)
- FHWA says the phased releases are used along with SHS 2004 + 2012 Supplement until the full 2024 SHS is published. Several standard signs were discontinued by the 11th Edition and are obsolete: https://mutcd.fhwa.dot.gov/kno-shs_2024.htm

Caveats:

1. **Coverage gap.** The full 2024 SHS is still "in progress." A sign that was not changed in the 11th Edition may only exist in the 2009-era files (EPS/PDF, no SVG), so it would need converting. Check each sign against the 11th Ed / Rev 1 figure before using an old file, since some signs are obsolete.
2. **Fonts.** The SHS "Standard Alphabets" PDF is FHWA material: https://mutcd.fhwa.dot.gov/SHSe/Alphabets.pdf. Commercial digital font files that copy those alphabets are third-party products with their own licenses. FHWA's vector layouts are for vinyl cutting. If any SVG keeps live text that references a font instead of outlined paths, rendering it may require a licensed font. Outline the text, or check that the paths are already outlined. Not verified file by file; I did not download the multi-hundred-MB ZIPs.
3. **State-specific signs.** Signs that appear only in a State MUTCD or supplement (e.g. California) are state works. State government works are not covered by 17 USC 105, so check each state's terms before reusing them.
4. **File size.** The release ZIPs are 92 MB to 566 MB each. Extract only the signs needed, and convert/optimize the SVGs before committing them to the site.
5. Not an FHWA endorsement: cite FHWA as the source, but do not imply that FHWA endorses the site. This is general good practice, not an FHWA-stated rule.

### 4. Main sign categories in the 11th Edition (for national batches)

Sources: the 11th Edition TOC (https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/11thcovtoc.pdf; Rev 1 TOC has the same numbering, https://mutcd.fhwa.dot.gov/pdfs/11th_Editionr1/11thcovtocr1.pdf) and the chapter list at https://mutcd.fhwa.dot.gov/kno_11th_Editionr1.htm

Functional classes, Section 2A.03: "A. Regulatory signs give notice of traffic laws or regulations. B. Warning signs give notice of a situation that might not be readily apparent. C. Guide signs show route designations, destinations, directions, distances, services, points of interest, and other geographical, recreational, or cultural information." Shapes are in Section 2A.05 / Table 2A-1 (octagon = STOP only; downward triangle = YIELD only; circle = Grade Crossing Advance Warning W10-1; pennant = NO PASSING ZONE W14-3; pentagon = School S1-1; crossbuck = R15-1; diamond = warning). Colors are in Section 2A.06 / Table 2A-2.

| Category | Where | Good permit-test topics |
|---|---|---|
| General sign principles | Ch. 2A (2A.03 classification, 2A.05 shapes, 2A.06 colors) | shape/color meaning |
| Regulatory | Ch. 2B (Regulatory Signs, Barricades, and Gates) | STOP R1-1 (2B.04), YIELD R1-2 (2B.05), right of way 2B.06-2B.20, Speed Limit R2-1 (2B.21), movement/lane control 2B.26-2B.31 |
| Warning and object markers | Ch. 2C | curves W1 (2C.05-2C.12), hills W7 (2C.14), road narrows/one lane bridge (2C.17-2C.19), divided highway (2C.20-2C.21), dead end/no outlet (2C.24), low clearance (2C.25), object markers (2C.70) |
| Guide, conventional roads | Ch. 2D | route markers, destination/distance |
| Guide, freeways and expressways | Ch. 2E | exits, interchanges |
| Toll road | Ch. 2F | |
| Preferential and managed lane | Ch. 2G | HOV/managed lanes |
| General information / general service / specific service / TODS | Ch. 2H, 2I, 2J, 2K | services (blue), info |
| Changeable message | Ch. 2L | |
| Recreational and cultural interest | Ch. 2M | brown signs |
| Emergency management | Ch. 2N | evacuation routes |
| Pavement markings | Part 3 (3B pavement/curb, 3C crosswalks, 3D circular intersections) | line colors, crosswalks, roundabouts |
| Traffic signals and beacons | Part 4 (4E indications, 4F steady operation, 4G flashing, 4I pedestrian, 4J pedestrian hybrid beacons, 4L RRFB, 4S flashing beacons, 4T lane-use control) | signal meanings |
| Temporary traffic control / work zones | Part 6 (6D flaggers, 6F TTC signs general, 6G TTC regulatory, 6H TTC warning, 6I TTC guide, 6K channelizing devices) | orange signs, flaggers, cones/drums |
| School areas | Part 7 (7B.01 design, 7B.02 school area, 7B.03 school crossing, 7B.04 school bus stop, 7B.05 school speed limit) | school zone signs |
| Railroad and light rail grade crossings | Part 8 (8B.03 Crossbuck R15-1, 8B.04 crossbuck with STOP/YIELD, 8B.06 advance warning W10, 8B.07 DO NOT STOP ON TRACKS) | crossbuck, RR advance sign |
| Bicycle facilities | Part 9 (9B regulatory, 9C warning, 9D guide, 9E markings, 9F signals) | bike lanes, share-the-road style signs |
| Automated vehicles | Part 5 | probably skip for permit tests |

Chapter PDFs (Rev 1): https://mutcd.fhwa.dot.gov/pdfs/11th_Editionr1/Chapter2ar1.pdf through Chapter2nr1.pdf, and part3r1.pdf ... part9r1.pdf under the same folder.

### Gaps / follow-ups

- 11th Edition adoption status (and Rev 1) is unknown for all 50 states + DC. FHWA has not updated its state page. Each state DOT traffic engineering site needs checking. FHWA's page itself tells readers to contact the state DOT for supplement or State MUTCD information.
- Revision 1 adoption deadline: March 5, 2028 is derived from the CFR rule, not stated by FHWA.
- SHS public-domain status: inferred from 17 USC 105 plus the MUTCD FAQ. No SHS-specific statement found.
- SVG font/outline status not checked inside the release ZIPs because of their size.
