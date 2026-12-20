# Fee data audit (issue #1754)

Made by `scripts/fee_audit.py` from the site data; do not edit by hand. A cell counts only when the data has a
dollar amount (for education, a stated requirement) with an official https source. "no field" means the data
for that exam has no place for this line yet; "missing" means the field exists but this state has no sourced value.

## Coverage by exam (number of states with a sourced value)

| Exam | States | Exam fee | License fee | Fingerprints | Pre-license education | All four |
|---|---|---|---|---|---|---|
| Life and health insurance | 51 | 47 | 13 | 5 | 34 | 2 |
| Property and casualty insurance | 51 | 47 | 14 | 7 | 35 | 3 |
| Real estate salesperson | 51 | 48 | no field | no field | no field | 0 |
| Pharmacy technician (state registration) | 51 | no field | 27 | no field | no field | 0 |
| Mortgage loan originator (state license) | 51 | no field | no field | no field | 51 | 0 |
| CDL learner permit | 51 | no field | 13 | no field | no field | 0 |
| Driver permit | 51 | no field | no field | no field | no field | 0 |

## Exams with one national fee

| Exam | National exam fee sourced |
|---|---|
| Series 6 | Y |
| SIE | Y |
| Series 7 | missing |
| Series 63 | Y |
| Series 65 | Y |
| Series 66 | Y |
| Series 24 | Y |
| Series 57 | Y |
| Series 9 | Y |
| Series 10 | Y |
| NCLEX-RN and NCLEX-PN | Y |
| PTCB PTCE (national exam fee) | no field |
| NMLS SAFE MLO test (national test fee) | no field |

National exams still have state costs (state registration or board licensing fees, fingerprints); those are not
in the data yet.

## How to read the counts

- Insurance facts are checked one by one: each counted fact has its own https source URL.
- For the other per-state files, a state counts when its value is present and the state record cites at least one
  https source. That is an approximation: the cited page is not checked line by line against the fee.
- Pre-license education counts any sourced statement, including "Not required" (about 15 insurance states say so).
  For mortgage loan originators it is the required hours, not a course price.
- Pharmacy technician fees include capped amounts and several-part fees (for example registration plus background
  check), so a "Y" there does not always mean one simple number.

## By state

### Life and health insurance

| State | Exam fee | License fee | Fingerprints | Pre-license education |
|---|---|---|---|---|
| AK | Y | missing | missing | missing |
| AL | Y | missing | missing | Y |
| AR | Y | Y | missing | Y |
| AZ | Y | Y | missing | missing |
| CA | Y | Y | missing | Y |
| CO | Y | missing | missing | Y |
| CT | Y | missing | missing | Y |
| DC | Y | missing | missing | missing |
| DE | Y | missing | missing | Y |
| FL | Y | Y | Y | Y |
| GA | Y | Y | missing | Y |
| HI | Y | missing | missing | Y |
| IA | Y | missing | missing | missing |
| ID | Y | missing | missing | Y |
| IL | Y | missing | missing | Y |
| IN | Y | missing | missing | Y |
| KS | missing | missing | missing | Y |
| KY | Y | missing | missing | Y |
| LA | Y | missing | missing | Y |
| MA | Y | missing | missing | missing |
| MD | Y | Y | missing | missing |
| ME | missing | missing | missing | missing |
| MI | Y | Y | missing | Y |
| MN | Y | missing | Y | Y |
| MO | missing | missing | missing | Y |
| MS | Y | missing | missing | Y |
| MT | Y | missing | missing | missing |
| NC | Y | Y | missing | Y |
| ND | Y | missing | missing | missing |
| NE | Y | missing | missing | missing |
| NH | Y | missing | missing | Y |
| NJ | Y | Y | missing | Y |
| NM | Y | missing | missing | Y |
| NV | Y | missing | missing | Y |
| NY | Y | Y | missing | Y |
| OH | Y | Y | Y | Y |
| OK | Y | missing | missing | Y |
| OR | Y | missing | Y | Y |
| PA | Y | Y | missing | missing |
| RI | Y | missing | missing | Y |
| SC | Y | missing | missing | missing |
| SD | Y | missing | missing | missing |
| TN | Y | missing | missing | missing |
| TX | Y | Y | missing | Y |
| UT | Y | missing | Y | Y |
| VA | Y | missing | missing | missing |
| VT | missing | missing | missing | missing |
| WA | Y | missing | missing | Y |
| WI | Y | missing | missing | Y |
| WV | Y | missing | missing | Y |
| WY | Y | missing | missing | missing |

### Property and casualty insurance

| State | Exam fee | License fee | Fingerprints | Pre-license education |
|---|---|---|---|---|
| AK | Y | missing | missing | missing |
| AL | Y | missing | missing | Y |
| AR | Y | Y | missing | Y |
| AZ | Y | Y | missing | missing |
| CA | Y | Y | missing | Y |
| CO | Y | missing | missing | Y |
| CT | Y | missing | missing | Y |
| DC | Y | missing | missing | missing |
| DE | Y | missing | missing | Y |
| FL | Y | Y | Y | Y |
| GA | Y | Y | missing | Y |
| HI | Y | missing | missing | Y |
| IA | Y | missing | missing | missing |
| ID | Y | missing | missing | Y |
| IL | Y | missing | missing | Y |
| IN | Y | missing | missing | Y |
| KS | missing | missing | missing | Y |
| KY | missing | missing | missing | Y |
| LA | Y | missing | missing | Y |
| MA | Y | missing | missing | Y |
| MD | Y | Y | missing | missing |
| ME | missing | missing | missing | missing |
| MI | Y | Y | missing | Y |
| MN | Y | missing | Y | Y |
| MO | Y | Y | missing | Y |
| MS | Y | missing | missing | Y |
| MT | Y | missing | missing | missing |
| NC | Y | Y | Y | Y |
| ND | Y | missing | missing | missing |
| NE | Y | missing | missing | missing |
| NH | Y | missing | missing | Y |
| NJ | Y | Y | missing | Y |
| NM | Y | missing | missing | Y |
| NV | Y | missing | missing | missing |
| NY | Y | Y | missing | Y |
| OH | Y | Y | Y | Y |
| OK | Y | missing | missing | missing |
| OR | Y | missing | Y | Y |
| PA | Y | Y | missing | missing |
| RI | Y | missing | missing | Y |
| SC | Y | missing | missing | Y |
| SD | Y | missing | missing | missing |
| TN | Y | missing | missing | missing |
| TX | Y | Y | missing | Y |
| UT | Y | missing | Y | Y |
| VA | Y | missing | missing | Y |
| VT | missing | missing | missing | missing |
| WA | Y | missing | missing | Y |
| WI | Y | missing | Y | Y |
| WV | Y | missing | missing | Y |
| WY | Y | missing | missing | missing |

### Real estate salesperson

| State | Exam fee | License fee | Fingerprints | Pre-license education |
|---|---|---|---|---|
| AK | Y | no field | no field | no field |
| AL | Y | no field | no field | no field |
| AR | Y | no field | no field | no field |
| AZ | Y | no field | no field | no field |
| CA | missing | no field | no field | no field |
| CO | Y | no field | no field | no field |
| CT | Y | no field | no field | no field |
| DC | Y | no field | no field | no field |
| DE | Y | no field | no field | no field |
| FL | missing | no field | no field | no field |
| GA | Y | no field | no field | no field |
| HI | Y | no field | no field | no field |
| IA | Y | no field | no field | no field |
| ID | Y | no field | no field | no field |
| IL | Y | no field | no field | no field |
| IN | Y | no field | no field | no field |
| KS | Y | no field | no field | no field |
| KY | Y | no field | no field | no field |
| LA | Y | no field | no field | no field |
| MA | Y | no field | no field | no field |
| MD | Y | no field | no field | no field |
| ME | Y | no field | no field | no field |
| MI | Y | no field | no field | no field |
| MN | Y | no field | no field | no field |
| MO | Y | no field | no field | no field |
| MS | Y | no field | no field | no field |
| MT | Y | no field | no field | no field |
| NC | Y | no field | no field | no field |
| ND | Y | no field | no field | no field |
| NE | missing | no field | no field | no field |
| NH | Y | no field | no field | no field |
| NJ | Y | no field | no field | no field |
| NM | Y | no field | no field | no field |
| NV | Y | no field | no field | no field |
| NY | Y | no field | no field | no field |
| OH | Y | no field | no field | no field |
| OK | Y | no field | no field | no field |
| OR | Y | no field | no field | no field |
| PA | Y | no field | no field | no field |
| RI | Y | no field | no field | no field |
| SC | Y | no field | no field | no field |
| SD | Y | no field | no field | no field |
| TN | Y | no field | no field | no field |
| TX | Y | no field | no field | no field |
| UT | Y | no field | no field | no field |
| VA | Y | no field | no field | no field |
| VT | Y | no field | no field | no field |
| WA | Y | no field | no field | no field |
| WI | Y | no field | no field | no field |
| WV | Y | no field | no field | no field |
| WY | Y | no field | no field | no field |

### Pharmacy technician (state registration)

| State | Exam fee | License fee | Fingerprints | Pre-license education |
|---|---|---|---|---|
| AK | no field | missing | no field | no field |
| AL | no field | Y | no field | no field |
| AR | no field | Y | no field | no field |
| AZ | no field | Y | no field | no field |
| CA | no field | missing | no field | no field |
| CO | no field | missing | no field | no field |
| CT | no field | Y | no field | no field |
| DC | no field | missing | no field | no field |
| DE | no field | missing | no field | no field |
| FL | no field | Y | no field | no field |
| GA | no field | missing | no field | no field |
| HI | no field | Y | no field | no field |
| IA | no field | Y | no field | no field |
| ID | no field | missing | no field | no field |
| IL | no field | missing | no field | no field |
| IN | no field | Y | no field | no field |
| KS | no field | Y | no field | no field |
| KY | no field | Y | no field | no field |
| LA | no field | Y | no field | no field |
| MA | no field | missing | no field | no field |
| MD | no field | Y | no field | no field |
| ME | no field | Y | no field | no field |
| MI | no field | missing | no field | no field |
| MN | no field | missing | no field | no field |
| MO | no field | Y | no field | no field |
| MS | no field | missing | no field | no field |
| MT | no field | missing | no field | no field |
| NC | no field | missing | no field | no field |
| ND | no field | Y | no field | no field |
| NE | no field | missing | no field | no field |
| NH | no field | missing | no field | no field |
| NJ | no field | Y | no field | no field |
| NM | no field | Y | no field | no field |
| NV | no field | Y | no field | no field |
| NY | no field | missing | no field | no field |
| OH | no field | Y | no field | no field |
| OK | no field | missing | no field | no field |
| OR | no field | missing | no field | no field |
| PA | no field | Y | no field | no field |
| RI | no field | Y | no field | no field |
| SC | no field | missing | no field | no field |
| SD | no field | Y | no field | no field |
| TN | no field | Y | no field | no field |
| TX | no field | missing | no field | no field |
| UT | no field | missing | no field | no field |
| VA | no field | missing | no field | no field |
| VT | no field | Y | no field | no field |
| WA | no field | Y | no field | no field |
| WI | no field | Y | no field | no field |
| WV | no field | Y | no field | no field |
| WY | no field | missing | no field | no field |

### Mortgage loan originator (state license)

| State | Exam fee | License fee | Fingerprints | Pre-license education |
|---|---|---|---|---|
| AK | no field | no field | no field | Y |
| AL | no field | no field | no field | Y |
| AR | no field | no field | no field | Y |
| AZ | no field | no field | no field | Y |
| CA | no field | no field | no field | Y |
| CO | no field | no field | no field | Y |
| CT | no field | no field | no field | Y |
| DC | no field | no field | no field | Y |
| DE | no field | no field | no field | Y |
| FL | no field | no field | no field | Y |
| GA | no field | no field | no field | Y |
| HI | no field | no field | no field | Y |
| IA | no field | no field | no field | Y |
| ID | no field | no field | no field | Y |
| IL | no field | no field | no field | Y |
| IN | no field | no field | no field | Y |
| KS | no field | no field | no field | Y |
| KY | no field | no field | no field | Y |
| LA | no field | no field | no field | Y |
| MA | no field | no field | no field | Y |
| MD | no field | no field | no field | Y |
| ME | no field | no field | no field | Y |
| MI | no field | no field | no field | Y |
| MN | no field | no field | no field | Y |
| MO | no field | no field | no field | Y |
| MS | no field | no field | no field | Y |
| MT | no field | no field | no field | Y |
| NC | no field | no field | no field | Y |
| ND | no field | no field | no field | Y |
| NE | no field | no field | no field | Y |
| NH | no field | no field | no field | Y |
| NJ | no field | no field | no field | Y |
| NM | no field | no field | no field | Y |
| NV | no field | no field | no field | Y |
| NY | no field | no field | no field | Y |
| OH | no field | no field | no field | Y |
| OK | no field | no field | no field | Y |
| OR | no field | no field | no field | Y |
| PA | no field | no field | no field | Y |
| RI | no field | no field | no field | Y |
| SC | no field | no field | no field | Y |
| SD | no field | no field | no field | Y |
| TN | no field | no field | no field | Y |
| TX | no field | no field | no field | Y |
| UT | no field | no field | no field | Y |
| VA | no field | no field | no field | Y |
| VT | no field | no field | no field | Y |
| WA | no field | no field | no field | Y |
| WI | no field | no field | no field | Y |
| WV | no field | no field | no field | Y |
| WY | no field | no field | no field | Y |

### CDL learner permit

| State | Exam fee | License fee | Fingerprints | Pre-license education |
|---|---|---|---|---|
| AK | no field | missing | no field | no field |
| AL | no field | missing | no field | no field |
| AR | no field | missing | no field | no field |
| AZ | no field | Y | no field | no field |
| CA | no field | missing | no field | no field |
| CO | no field | missing | no field | no field |
| CT | no field | Y | no field | no field |
| DC | no field | missing | no field | no field |
| DE | no field | Y | no field | no field |
| FL | no field | missing | no field | no field |
| GA | no field | Y | no field | no field |
| HI | no field | Y | no field | no field |
| IA | no field | Y | no field | no field |
| ID | no field | Y | no field | no field |
| IL | no field | missing | no field | no field |
| IN | no field | missing | no field | no field |
| KS | no field | missing | no field | no field |
| KY | no field | Y | no field | no field |
| LA | no field | missing | no field | no field |
| MA | no field | Y | no field | no field |
| MD | no field | missing | no field | no field |
| ME | no field | missing | no field | no field |
| MI | no field | missing | no field | no field |
| MN | no field | missing | no field | no field |
| MO | no field | missing | no field | no field |
| MS | no field | missing | no field | no field |
| MT | no field | missing | no field | no field |
| NC | no field | missing | no field | no field |
| ND | no field | Y | no field | no field |
| NE | no field | missing | no field | no field |
| NH | no field | missing | no field | no field |
| NJ | no field | Y | no field | no field |
| NM | no field | missing | no field | no field |
| NV | no field | Y | no field | no field |
| NY | no field | Y | no field | no field |
| OH | no field | missing | no field | no field |
| OK | no field | missing | no field | no field |
| OR | no field | missing | no field | no field |
| PA | no field | missing | no field | no field |
| RI | no field | missing | no field | no field |
| SC | no field | missing | no field | no field |
| SD | no field | missing | no field | no field |
| TN | no field | missing | no field | no field |
| TX | no field | missing | no field | no field |
| UT | no field | missing | no field | no field |
| VA | no field | missing | no field | no field |
| VT | no field | missing | no field | no field |
| WA | no field | missing | no field | no field |
| WI | no field | missing | no field | no field |
| WV | no field | missing | no field | no field |
| WY | no field | missing | no field | no field |

### Driver permit

| State | Exam fee | License fee | Fingerprints | Pre-license education |
|---|---|---|---|---|
| AK | no field | no field | no field | no field |
| AL | no field | no field | no field | no field |
| AR | no field | no field | no field | no field |
| AZ | no field | no field | no field | no field |
| CA | no field | no field | no field | no field |
| CO | no field | no field | no field | no field |
| CT | no field | no field | no field | no field |
| DC | no field | no field | no field | no field |
| DE | no field | no field | no field | no field |
| FL | no field | no field | no field | no field |
| GA | no field | no field | no field | no field |
| HI | no field | no field | no field | no field |
| IA | no field | no field | no field | no field |
| ID | no field | no field | no field | no field |
| IL | no field | no field | no field | no field |
| IN | no field | no field | no field | no field |
| KS | no field | no field | no field | no field |
| KY | no field | no field | no field | no field |
| LA | no field | no field | no field | no field |
| MA | no field | no field | no field | no field |
| MD | no field | no field | no field | no field |
| ME | no field | no field | no field | no field |
| MI | no field | no field | no field | no field |
| MN | no field | no field | no field | no field |
| MO | no field | no field | no field | no field |
| MS | no field | no field | no field | no field |
| MT | no field | no field | no field | no field |
| NC | no field | no field | no field | no field |
| ND | no field | no field | no field | no field |
| NE | no field | no field | no field | no field |
| NH | no field | no field | no field | no field |
| NJ | no field | no field | no field | no field |
| NM | no field | no field | no field | no field |
| NV | no field | no field | no field | no field |
| NY | no field | no field | no field | no field |
| OH | no field | no field | no field | no field |
| OK | no field | no field | no field | no field |
| OR | no field | no field | no field | no field |
| PA | no field | no field | no field | no field |
| RI | no field | no field | no field | no field |
| SC | no field | no field | no field | no field |
| SD | no field | no field | no field | no field |
| TN | no field | no field | no field | no field |
| TX | no field | no field | no field | no field |
| UT | no field | no field | no field | no field |
| VA | no field | no field | no field | no field |
| VT | no field | no field | no field | no field |
| WA | no field | no field | no field | no field |
| WI | no field | no field | no field | no field |
| WV | no field | no field | no field | no field |
| WY | no field | no field | no field | no field |
