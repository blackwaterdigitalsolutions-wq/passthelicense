# CDL knowledge test research (issue #1347)

Parent: #1334 (master plan). State facts for the commercial learner permit (CLP) and CDL knowledge tests in all 50 states and DC.
Machine-readable facts are in `site/content/cdl_exams.json` (hidden until launch #1365). Official sources only (state agency,
legislature or administrative code, eCFR). Anything not verified is null and listed under Gaps for Muse.

## Federal baseline (applies everywhere)

- Minimum age 18; valid up to 1 year; must hold the CLP 14 days before the skills test; only P, S and N endorsements allowed on a CLP (49 CFR 383.25)
- 18 for intrastate driving where the state allows; 21 for interstate commerce (49 CFR 391.11)
- Standard AAMVA knowledge tests: General Knowledge 50, Air Brakes 25, Combination 20, Doubles/Triples 20, Tank 20, HazMat 30, Passenger 20, School Bus 20
- 80% on each knowledge test and each skills test (49 CFR 383.135)
- Entry-level driver training from a provider on the FMCSA Training Provider Registry before the first Class A/B skills test, the B-to-A upgrade, or first P, S or H endorsement (since Feb 7, 2022; 49 CFR Part 380)
- Medical examiner certificate valid up to 24 months (49 CFR 391.45)

Sources: https://www.ecfr.gov/current/title-49/subtitle-B/chapter-III/subchapter-B/part-383, https://www.ecfr.gov/current/title-49/subtitle-B/chapter-III/subchapter-B/part-380, https://www.ecfr.gov/current/title-49/subtitle-B/chapter-III/subchapter-B/part-391

## Manual

Every state uses the AAMVA model CDL manual (2005 test system, sections 1-13 plus the 2022 modernized skills-test sections 11M/12M).
The AAMVA text is copyrighted and licensed to states, so questions are written from our own wording and cite the state-hosted copy
(reference copy: https://in.gov/bmv/files/cdl-manual.pdf). The 2022 modernization changed only the skills test, not the knowledge content.

## State variations worth a question or card

- TX: a state-only Texas Commercial Rules knowledge test is taken first; CDL knowledge exams are English only from June 1, 2026.
- MI: Group A General Knowledge is 70 questions (others use the standard 50).
- WI: School Bus test is 25 questions; Wisconsin also has a 10-question Farm Service test.
- UT, OR, AR, DC: knowledge tests in English only (OR bars translators).
- AR, DC: human trafficking prevention training required (AR Class A; DC before a CLP).
- NH: supervising CDL holder must be 25 or older; AK: supervisor 21+ with a year of licensing.
- CLP validity is 180 days (renewable) in CA, TX, NV and NH instead of the federal maximum of one year.
- Non-domiciled CDLs/CLPs: FMCSA final rule Feb 13, 2026 (effective Mar 16, 2026); several states note pauses.

## Summary table

| St | CLP valid | Knowledge tests | Passing | Languages | Manual |
|---|---|---|---|---|---|
| AK | - | - | - | - | https://dmv.alaska.gov/media/u3lpkfmv/cdlmanual.pdf |
| AL | 360 days; not renewable | - | - | - | https://www.alea.gov/dps/driver-license/driver-license-manuals |
| AR | - | - | - | English | https://media.ark.org/dps/CDL-Manual_March-2025.pdf |
| AZ | Up to 12 months | - | 80 percent | - | - |
| CA | 180 days; renewable once for another 180 days i... | - | - | - | https://www.dmv.ca.gov/portal/file/california-commercial-driver-handbook-pdf/ |
| CO | One year; not renewable | - | - | English, Spanish | https://dmv.colorado.gov/sites/dmv/files/documents/2023_CDL_Manual_DR_2251.pdf |
| CT | 1 year | General Knowledge 50; Hazardous Materials 30; Air Brakes 25; Combination 20; School Bus... | 80% (GK 40/50, HM 24/30, AB 20/25, ot... | About 47 languages including English,... | https://portal.ct.gov/dmv/-/media/dmv/cdl-driver-manual-with-mod-11-and-12-ver-11-20-2024.pdf |
| DC | - | - | - | English | https://dmv.dc.gov/sites/default/files/dc/sites/dmv/publication/attachments/2005%20CDL%20Driver%20Manual%20-July%202014%20-%20FINAL.pdf |
| DE | 1 year | - | - | - | https://dmv.de.gov/forms/driver_serv_forms/pdfs/cdl_manual_modernized.pdf |
| FL | - | - | - | - | - |
| GA | - | - | - | - | - |
| HI | - | - | - | - | - |
| IA | 1 year | - | - | - | https://iowadot.gov/media/326/download?inline |
| ID | 1 year | - | - | - | https://itd.idaho.gov/wp-content/uploads/2026/04/CDL-manual.pdf |
| IL | 12 months from issuance (625 ILCS 5/6-507.5(k)) | - | - | - | - |
| IN | 1 year; knowledge results valid 1 year | - | - | - | https://secure.in.gov/bmv/licenses-permits-ids/commercial-drivers-license-overview/obtaining-a-commercial-learners-permit/cdl-manual |
| KS | - | - | - | - | https://ksrevenue.gov/pdf/cdlhandbook.pdf |
| KY | - | - | - | - | https://wp.kentuckystatepolice.ky.gov/wp-content/uploads/2025/09/2025-CDL-Manual-9-8-2025.pdf |
| LA | Up to 180 days | - | - | - | - |
| MA | 180 days | General knowledge 50 (60 min, pass 40); air brakes 25 (25 min, 20); HazMat 30 (30 min, ... | - | English, Spanish, Portuguese | https://www.mass.gov/how-to/request-a-drivers-manual |
| MD | - | - | - | - | https://mva.maryland.gov/media/203 |
| ME | - | - | - | - | - |
| MI | - | Group A: 70 questions plus a 20-question combination test; Group B and C: 50; T, P, S a... | 80 percent per test | - | https://www.michigan.gov/sos/resources/forms/michigan-cdl-manual |
| MN | - | - | - | - | https://assets.dps.mn.gov/files/dvs/dvs-commercial-drivers-license-manual.pdf |
| MO | - | - | - | - | - |
| MS | - | - | - | - | - |
| MT | 1 year | - | - | - | - |
| NC | 180 days; one renewal of 180 days | - | - | - | - |
| ND | - | - | - | - | https://www.dot.nd.gov/driver/commercial/commercial-driver-license-manual |
| NE | - | - | - | - | https://dmv.nebraska.gov/dl/manuals |
| NH | 180 days | - | - | - | - |
| NJ | - | - | 80% | English, Spanish; HazMat English only... | https://nj.gov/mvc/drivertopics/cdlmanual.htm |
| NM | 1 year | - | 80% per exam | - | - |
| NV | 180 days | - | - | No interpreters for testing | https://dmv.nv.gov/pdfforms/dlbookcomm.pdf |
| NY | - | - | - | English, Spanish, Chinese, Russian; H... | https://dmv.ny.gov/driver-license/commercial-drivers/new-york-state-commercial-drivers-manual |
| OH | Up to 12 months (ORC 4506.06) | - | - | - | https://www.publicsafety.ohio.gov/links/hsy7605.pdf |
| OK | - | - | - | - | https://oklahoma.gov/content/dam/service-oklahoma/Documents/CDLDriverManual.pdf |
| OR | - | - | - | English only; no translators | https://www.oregon.gov/odot/Forms/DMV/36M.pdf |
| PA | Knowledge Test Authorization (KTA) valid one ye... | - | - | - | https://www.pa.gov/agencies/dmv/driver-services/commercial-drivers/pennsylvania-commercial-driver-license-manual |
| RI | Up to 1 year | - | - | - | - |
| SC | - | - | - | - | https://dmv.sc.gov/sites/scdmv/files/2026-08/CDL%20Manual.pdf |
| SD | - | - | - | - | - |
| TN | - | - | - | - | - |
| TX | 180 days or until the Texas license expires, wh... | Texas Commercial Rules, General Knowledge, Combination (Class A), Air Brake (if applica... | - | English only for all CDL knowledge ex... | https://www.dps.texas.gov/internetforms/Forms/DL-7C.pdf |
| UT | - | General Knowledge 50; Combination 20; Air Brakes 25 | 80% | English | https://dld.utah.gov/wp-content/uploads/CDL-Manual.pdf |
| VA | - | - | 80% on the general knowledge exam | General knowledge in several language... | - |
| VT | 1 year | - | - | - | - |
| WA | - | General knowledge 50 (pass 40); combination 20 (16); passenger 20 (16); air brakes 25 (... | - | - | - |
| WI | 180 days, renewable | General Knowledge 50; Combination 20; Air brakes 25; Passenger 20; Doubles/Triples 20; ... | 80% | HazMat and School Bus tests English o... | https://wisconsindot.gov/Pages/dmv/com-drv-vehs/cdl-how-aply/cdl-manual.aspx |
| WV | 1 year, not renewable | - | - | - | https://webapps.transportation.wv.gov/TWS/WVDOTDocumentStorageMigration/PDF/Transportation/DMV/DMVFormSearch/WV-CDL-Manual.pdf |
| WY | 365 days | - | - | - | https://www.dot.state.wy.us/files/live/sites/wydot/files/shared/Driver_Services/Help%20Documents%20and%20Manuals/2015%20Commercial%20DL%20Manual.pdf |

## Gaps

Null fields above. Per-state list (also in each record's `gaps`):

- AK: CLP validity, fee, test lengths, languages; confirm what the page's separate 'Commercial Knowledge' test is (https://dmv.alaska.gov/credential-services/commercial-learners-permit-clp/)
- AL: ages, fees, test lengths, languages (https://alea.gov/dps/driver-license/cdl-frequently-asked-questions)
- AR: CLP age, validity, fee, test lengths (https://dps.arkansas.gov/law-enforcement/arkansas-state-police/services-programs/driver-examination/)
- AZ: test lengths, languages, manual URL (see tests-and-manuals page) (https://azdot.gov/mvd/services/driver-services/commercial-driver-license/license-information/cdl-instruction-permit)
- CA: CLP min age, fees, test lengths, languages not on the page (https://www.dmv.ca.gov/portal/driver-licenses-identification-cards/commercial-driver-licenses/)
- CO: ages, fees, test lengths (https://dmv.colorado.gov/node/10020)
- DC: CLP age, validity, fee, test lengths (https://dmv.dc.gov/service/cdl-knowledge-tests)
- DE: CLP min age, test lengths, languages (https://dmv.de.gov/DriverServices/drivers_license/CDL/)
- FL: flhsmv.gov CDL pages refused automated fetch; Muse to read https://www.flhsmv.gov/driver-licenses-id-cards/commercial-motor-vehicle-drivers/ for CLP validity, fees, test lengths, manual URL (https://www.hillstaxfl.gov/drivers-license-id/commercial-drivers-license/)
- GA: CLP validity, test lengths, languages, manual URL (https://dds.georgia.gov/node/1806)
- HI: CLP validity, test lengths, languages, manual URL; fees for other counties (https://www8.honolulu.gov/csd/?p=3423)
- IA: CLP min age, test lengths, languages (https://iowadot.gov/drivers-licenses-ids/commercial-drivers/get-cdl/commercial-learner-permits-clp)
- ID: CLP min age, test lengths, languages (https://itd.idaho.gov/guide/ten-steps-to-getting-an-idaho-cdl/)
- IL: SOS CDL page: fees, test lengths, languages, manual URL, intrastate age (https://ilga.gov/legislation/ilcs/documents/062500050K6-507.5.htm)
- IN: fees, test lengths, languages (https://secure.in.gov/bmv/licenses-permits-ids/commercial-drivers-license-overview/obtaining-a-commercial-learners-permit)
- KS: CLP age, validity, fee, test lengths, languages (https://ksrevenue.gov/dovcdl.html)
- KY: CLP validity, test lengths, languages (https://drive.ky.gov/Drivers/Pages/CDL.aspx)
- LA: fees, test lengths, languages, manual URL (https://expresslane.la.gov/omv/drivers/commercial-driver-s-licenses-cdl/new-cdl)
- MA: none major (https://www.mass.gov/how-to/apply-for-a-commercial-learners-permit-clp)
- MD: CLP validity and fee, test lengths (https://mva.maryland.gov/licenses-ids/commercial-drivers-license-cdl/get-or-renew-cdl)
- ME: CLP age, validity, fee, test lengths, languages, manual URL (exam page refused fetch: https://www.maine.gov/sos/bmv/driver-licenses-and-ids/commercial-drivers-license/commercial-drivers-license-exam) (https://maine.gov/sos/bmv/driver-licenses-and-ids/commercial-drivers-license)
- MI: CLP validity and fee, languages (https://www.michigan.gov/sos/all-services/cdl-apply)
- MN: CLP validity and fee, test lengths, languages (https://dps.mn.gov/divisions/dvs/license-and-id/cdl-cdl/commercial-learners-permit-clp)
- MO: CLP validity and fee, ages, test lengths, languages, manual URL (https://dor.mo.gov/faq/driver-license/cdl-clp.html)
- MS: CLP age, validity, fee, test lengths, languages, manual URL (https://www.driverservicebureau.dps.ms.gov/node/69)
- MT: CLP age, fee, test lengths, languages, manual URL (https://mvdmt.gov/wp-content/uploads/2023/11/20-0200-CDL-Requirements-Guide.pdf)
- NC: fees, test lengths, languages, manual URL (https://www.ncdot.gov/dmv/license-id/driver-licenses/commercial/Pages/apply-commericial-learner-permit.aspx)
- ND: CLP age, validity, test lengths, languages; non-domiciled fee may be outdated after the Mar 16, 2026 rule (https://www.dot.nd.gov/node/7075)
- NE: CLP age, validity, fee, test lengths, languages (https://dmv.nebraska.gov/node/180)
- NH: CLP fee, test lengths, languages, manual URL (https://www.dmv.nh.gov/drivers-licensenon-driver-ids/commercial-driver-licenses/commercial-driver-learner-permit)
- NJ: test lengths (https://nj.gov/mvc/drivertopics/cdlfaq.htm)
- NM: CLP fee, test lengths, languages, manual URL (https://www.mvd.newmexico.gov/chapter-5-commercial-driver-license/)
- NV: Test lengths, CLP min age (https://dmv.nv.gov/clp.htm)
- NY: CLP validity, min ages, test lengths (https://dmv.ny.gov/driver-license/commercial-drivers/get-a-commercial-driver-license-cdl)
- OH: CLP fee, test lengths, languages (https://www.bmv.ohio.gov/dl-cdl-classes.aspx)
- OK: CLP min age, validity, fees, test lengths, languages (https://oklahoma.gov/service/all-pages/cdl-first-time-applicants.html)
- OR: CLP minimum age (page reads as 21 for some uses, 18 intrastate - confirm), CLP validity, fees, test lengths (https://www.oregon.gov/ODOT/DMV/Pages/DriverID/CDLget.aspx)
- PA: min ages, fees, test lengths, languages (https://www.pa.gov/agencies/dmv/faqs/driver-licensing-faqs/cdl-learners-permit-faqs)
- RI: CLP fee, test lengths, languages, manual URL (https://dmv.ri.gov/licenses-permits-ids/commercial/commercial-learners-permit-and-exams)
- SC: CLP validity and fee, ages, test lengths, languages (https://dmv.sc.gov/driver-services/commercial-licenses/testing)
- SD: CLP age, validity, fee, test lengths, languages, manual URL (https://sdtruckinfo.sd.gov/rules-regulations/motor-carrier-handbook/chapter-8/commercial-driver-license-tests/)
- TN: CLP validity and fee, test lengths, languages, manual URL (https://www.tn.gov/safety/driver-services/commercial-driver-license.html)
- TX: CLP min age, fees, test lengths (https://www.dps.texas.gov/section/driver-license/faq/commercial-driver-license-cdl-frequently-asked-question)
- UT: CLP validity (page says 180 days - confirm whether that is CLP or test-pass validity), CLP min age (https://dld.utah.gov/cdl-written-test)
- VA: CLP validity, ages, fees, test lengths, manual URL (try https://www.dmv.virginia.gov/licenses-ids/cdl/manual) (https://dmv.virginia.gov/licenses-ids/cdl/permit)
- VT: CLP age, fee, test lengths, languages, manual URL (https://dmv.vermont.gov/licenses/types-of-licenses-ids/commercial-drivers-license-cdl/commercial-drivers-learner-permit)
- WA: CLP validity, ages, fees, languages, manual URL (https://dol.wa.gov/node/159)
- WI: CLP fee, ages (https://wisconsindot.gov/Pages/dmv/com-drv-vehs/rqts-for-cdl/cdl-requirements.aspx)
- WV: CLP fee, test lengths, languages (https://dmv.wv.gov/node/538)
- WY: CLP fee, test lengths, languages; manual link is a 2015 edition (check for a newer one) (https://www.dot.state.wy.us/home/driver_license_records/commercial-license/commercial-learners-permit.html)
