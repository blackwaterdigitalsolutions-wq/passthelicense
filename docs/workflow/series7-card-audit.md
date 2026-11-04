# Existing Series 7 card tag audit (#632)

Status note (2026-11-03): this is the 2026-11-01 audit snapshot. The
SEC deck has since grown to 481 rows, 348 S7-tagged; coverage batches
#646-#650 are closed.

Checked against the 2025 FINRA Series 7 outline on 2026-11-01:
https://www.finra.org/sites/default/files/2025-10/Series_7_Content_Outline.pdf

All 250 preexisting S7 tags are listed below. This reviews function placement,
not definitions or their unchanged rule citations; content authors still verify
those sources before counting reuse toward coverage. The other 208 shared
cards have no S7 tag and need independent relevance checks in coverage batches.

46 tag-only corrections use scripts/retag_cards.py. IDs, definitions, aliases,
related terms, sources and all S6/SIE tags are unchanged in identical mirrors.
F2 covers retirement accounts, distributions and rollovers (2.1), while F3
covers investment taxation and product information. F3 covers transfers (3.4);
F4 covers complaint handling (4.3) and margin calculations (4.4).

| ID | Term | Before | After | Outline placement |
| --- | --- | --- | --- | --- |
| FC-SEC-001 | Correspondence | F1 | F1 | 1.1 communications |
| FC-SEC-002 | Retail communication | F1 | F1 | 1.1 communications |
| FC-SEC-003 | Institutional communication | F1 | F1 | 1.1 communications |
| FC-SEC-004 | Retail investor | F1 | F1 | 1.1 communications |
| FC-SEC-005 | Institutional investor | F1 | F1 | 1.1 communications |
| FC-SEC-006 | Principal approval | F1 | F1 | 1.1 communications |
| FC-SEC-007 | Fair and balanced standard | F1 | F1 | 1.1 communications |
| FC-SEC-008 | Testimonial | F1 | F1 | 1.1 communications |
| FC-SEC-009 | Investment comparison | F1 | F1 | 1.1 communications |
| FC-SEC-010 | Public appearance | F1 | F1 | 1.1 communications |
| FC-SEC-011 | Variable product identification | F1 | F1 | 1.1 communications |
| FC-SEC-012 | Variable product liquidity disclosure | F1 | F1 | 1.1 communications |
| FC-SEC-013 | Claims-paying ability | F1 | F1 | 1.1 communications |
| FC-SEC-014 | Variable life hypothetical illustration | F1 | F1 | 1.1 communications |
| FC-SEC-015 | Ranking entity | F1 | F1 | 1.1 communications |
| FC-SEC-016 | Fund ranking | F1 | F1 | 1.1 communications |
| FC-SEC-017 | Ranking category | F1 | F1 | 1.1 communications |
| FC-SEC-018 | Total-return ranking | F1 | F1 | 1.1 communications |
| FC-SEC-019 | Yield ranking | F1 | F1 | 1.1 communications |
| FC-SEC-020 | Bond mutual fund volatility rating | F1 | F1 | 1.1 communications |
| FC-SEC-021 | Rule 482 advertisement | F1 | F1 | 1.1 communications |
| FC-SEC-022 | Performance legend | F1 | F1 | 1.1 communications |
| FC-SEC-023 | Average annual total return | F1 | F1 | 1.1 communications |
| FC-SEC-024 | SEC standardized yield | F1 | F1 | 1.1 communications |
| FC-SEC-025 | Fund fee disclosure | F1 | F1 | 1.1 communications |
| FC-SEC-026 | Generic investment company advertising | F1 | F1 | 1.1 communications |
| FC-SEC-027 | Tombstone advertisement | F1 | F1 | 1.1 communications |
| FC-SEC-028 | Pre-effective offering notice | F1 | F1 | 1.1 communications |
| FC-SEC-029 | Misleading sales literature | F1 | F1 | 1.1 communications |
| FC-SEC-030 | Material omission | F1 | F1 | 1.1 communications |
| FC-SEC-031 | Past performance | F1 | F1 | 1.1 communications |
| FC-SEC-032 | Summary prospectus | F1 | F1 | 1.1 communications |
| FC-SEC-033 | Statutory prospectus | F1 | F1 | 1.1 communications |
| FC-SEC-034 | Incorporation by reference | F1 | F1 | 1.1 communications |
| FC-SEC-035 | General solicitation | F1 | F1 | 1.2 offerings |
| FC-SEC-036 | Rule 506(b) offering | F1 | F1 | 1.2 offerings |
| FC-SEC-037 | Rule 506(c) offering | F1 | F1 | 1.2 offerings |
| FC-SEC-038 | Accredited investor | F1 | F1 | 1.2 offerings |
| FC-SEC-039 | Accredited investor net-worth test | F1 | F1 | 1.2 offerings |
| FC-SEC-040 | Accredited investor professional credential | F1 | F1 | 1.2 offerings |
| FC-SEC-041 | Bank-site securities disclosure | F1 | F1 | 1.2 offerings |
| FC-SEC-042 | Networking arrangement | F1 | F1 | 1.2 offerings |
| FC-SEC-043 | Bank brokerage separation | F1 | F1 | 1.2 offerings |
| FC-SEC-044 | Taping firm | F1 | F1 | 1.2 offerings |
| FC-SEC-045 | Disciplined firm | F1 | F1 | 1.2 offerings |
| FC-SEC-046 | Municipal securities advertisement | F1 | F1 | 1.1 communications |
| FC-SEC-047 | Municipal form letter | F1 | F1 | 1.1 communications |
| FC-SEC-048 | 529 plan advertising disclosure | F1 | F1 | 1.1 communications |
| FC-SEC-049 | Form D | F1 | F1 | 1.2 offerings |
| FC-SEC-050 | Rule 147 intrastate offering | F1 | F1 | 1.2 offerings |
| FC-SEC-051 | Cash account | F2 | F2 | 2.1 account types |
| FC-SEC-052 | Margin account | F2 | F2 | 2.1 account types |
| FC-SEC-053 | Individual account | F2 | F2 | 2.1 account types |
| FC-SEC-054 | Joint account | F2 | F2 | 2.1 account types |
| FC-SEC-055 | Joint tenants with right of survivorship | F2 | F2 | 2.1 account types |
| FC-SEC-056 | Tenants in common | F2 | F2 | 2.1 account types |
| FC-SEC-057 | Transfer on death registration | F2 | F2 | 2.1 account types |
| FC-SEC-058 | Trust account | F2 | F2 | 2.1 account types |
| FC-SEC-059 | Trustee | F2 | F2 | 2.1 account types |
| FC-SEC-060 | Revocable trust | F2 | F2 | 2.1 account types |
| FC-SEC-061 | Irrevocable trust | F2 | F2 | 2.1 account types |
| FC-SEC-062 | UTMA/UGMA account | F2 | F2 | 2.1 account types |
| FC-SEC-063 | Custodianship termination | F2 | F2 | 2.1 account types |
| FC-SEC-064 | Custodian | F2 | F2 | 2.1 account types |
| FC-SEC-065 | Irrevocable gift | F2 | F2 | 2.1 account types |
| FC-SEC-066 | Know your customer | F2 | F2 | 2.2 customer documentation |
| FC-SEC-067 | Essential customer facts | F2 | F2 | 2.2 customer documentation |
| FC-SEC-068 | Customer account record | F2 | F2 | 2.2 customer documentation |
| FC-SEC-069 | Authorized account person | F2 | F2 | 2.2 customer documentation |
| FC-SEC-070 | Discretionary account | F2 | F2 | 2.2 customer documentation |
| FC-SEC-071 | Time and price discretion | F2 | F2 | 2.2 customer documentation |
| FC-SEC-072 | Power of attorney | F2 | F2 | 2.2 customer documentation |
| FC-SEC-073 | Time horizon | F2 | F2 | 2.3 customer profile |
| FC-SEC-074 | Risk tolerance | F2 | F2 | 2.3 customer profile |
| FC-SEC-075 | Liquidity needs | F2 | F2 | 2.3 customer profile |
| FC-SEC-076 | Investment objective | F2 | F2 | 2.3 customer profile |
| FC-SEC-077 | Financial situation | F2 | F2 | 2.3 customer profile |
| FC-SEC-078 | Investment experience | F2 | F2 | 2.3 customer profile |
| FC-SEC-079 | Trusted contact person | F2 | F2 | 2.3 customer profile |
| FC-SEC-080 | Specified adult | F2 | F3 | 3.3 financial exploitation |
| FC-SEC-081 | Financial exploitation | F2 | F3 | 3.3 financial exploitation |
| FC-SEC-082 | Temporary protective hold | F2 | F3 | 3.3 financial exploitation |
| FC-SEC-083 | Anti-money laundering program | F2 | F2 | 2.2 customer documentation |
| FC-SEC-084 | AML compliance officer | F2 | F2 | 2.2 customer documentation |
| FC-SEC-085 | Independent AML testing | F2 | F2 | 2.2 customer documentation |
| FC-SEC-086 | Ongoing customer due diligence | F2 | F2 | 2.2 customer documentation |
| FC-SEC-087 | Customer risk profile | F2 | F2 | 2.2 customer documentation |
| FC-SEC-088 | Suspicious activity monitoring | F2 | F2 | 2.2 customer documentation |
| FC-SEC-089 | Customer identification program | F2 | F2 | 2.2 customer documentation |
| FC-SEC-090 | Customer identifying information | F2 | F2 | 2.2 customer documentation |
| FC-SEC-091 | Documentary identity verification | F2 | F2 | 2.2 customer documentation |
| FC-SEC-092 | Non-documentary identity verification | F2 | F2 | 2.2 customer documentation |
| FC-SEC-093 | Suspicious activity report | F2 | F2 | 2.2 customer documentation |
| FC-SEC-094 | SAR confidentiality | F2 | F2 | 2.2 customer documentation |
| FC-SEC-095 | Initial privacy notice | F2 | F2 | 2.2 customer documentation |
| FC-SEC-096 | Nonpublic personal information | F2 | F2 | 2.2 customer documentation |
| FC-SEC-097 | Customer relationship | F2 | F2 | 2.2 customer documentation |
| FC-SEC-098 | Privacy opt-out notice | F2 | F2 | 2.2 customer documentation |
| FC-SEC-099 | Account designation change | F2 | F2 | 2.2 customer documentation |
| FC-SEC-100 | Negotiable instrument authorization | F2 | F2 | 2.2 customer documentation |
| FC-SEC-101 | Mutual fund | F3 | F3 | 3.2 investment products |
| FC-SEC-102 | Authorized participant | F3 | F3 | 3.2 investment products |
| FC-SEC-103 | Closed-end fund | F3 | F3 | 3.2 investment products |
| FC-SEC-104 | Exchange-traded fund | F3 | F3 | 3.2 investment products |
| FC-SEC-105 | Unit investment trust | F3 | F3 | 3.2 investment products |
| FC-SEC-106 | Net asset value | F3 | F3 | 3.2 investment products |
| FC-SEC-107 | Public offering price | F3 | F3 | 3.2 investment products |
| FC-SEC-108 | Premium to NAV | F3 | F3 | 3.2 investment products |
| FC-SEC-109 | Discount to NAV | F3 | F3 | 3.2 investment products |
| FC-SEC-110 | Forward pricing | F3 | F3 | 3.2 investment products |
| FC-SEC-111 | Fund share class | F3 | F3 | 3.2 investment products |
| FC-SEC-112 | Class A shares | F3 | F3 | 3.2 investment products |
| FC-SEC-113 | Class B shares | F3 | F3 | 3.2 investment products |
| FC-SEC-114 | Class C shares | F3 | F3 | 3.2 investment products |
| FC-SEC-115 | Front-end sales load | F3 | F3 | 3.2 investment products |
| FC-SEC-116 | Deferred sales load | F3 | F3 | 3.2 investment products |
| FC-SEC-117 | Level load | F3 | F3 | 3.2 investment products |
| FC-SEC-118 | 12b-1 fee | F3 | F3 | 3.2 investment products |
| FC-SEC-119 | Expense ratio | F3 | F3 | 3.2 investment products |
| FC-SEC-120 | Management fee | F3 | F3 | 3.2 investment products |
| FC-SEC-121 | Sales charge breakpoint | F3 | F3 | 3.2 investment products |
| FC-SEC-122 | Rights of accumulation | F3 | F3 | 3.2 investment products |
| FC-SEC-123 | Letter of intent | F3 | F3 | 3.2 investment products |
| FC-SEC-124 | Family aggregation | F3 | F3 | 3.2 investment products |
| FC-SEC-125 | Breakpoint sale | F3 | F3 | 3.2 investment products |
| FC-SEC-126 | Fund portfolio | F3 | F3 | 3.2 investment products |
| FC-SEC-127 | Index fund | F3 | F3 | 3.2 investment products |
| FC-SEC-128 | Actively managed fund | F3 | F3 | 3.2 investment products |
| FC-SEC-129 | Money market fund | F3 | F3 | 3.2 investment products |
| FC-SEC-130 | Bond fund | F3 | F3 | 3.2 investment products |
| FC-SEC-131 | Stock fund | F3 | F3 | 3.2 investment products |
| FC-SEC-132 | Target-date fund | F3 | F3 | 3.2 investment products |
| FC-SEC-133 | Variable annuity | F3 | F3 | 3.2 investment products |
| FC-SEC-134 | Fixed annuity | F3 | F3 | 3.2 investment products |
| FC-SEC-135 | Immediate annuity | F3 | F3 | 3.2 investment products |
| FC-SEC-136 | Deferred annuity | F3 | F3 | 3.2 investment products |
| FC-SEC-137 | Accumulation phase | F3 | F3 | 3.2 investment products |
| FC-SEC-138 | Annuitization | F3 | F3 | 3.2 investment products |
| FC-SEC-139 | Separate account | F3 | F3 | 3.2 investment products |
| FC-SEC-140 | Subaccount | F3 | F3 | 3.2 investment products |
| FC-SEC-141 | Mortality and expense risk charge | F3 | F3 | 3.2 investment products |
| FC-SEC-142 | Surrender charge | F3 | F3 | 3.2 investment products |
| FC-SEC-143 | Variable life insurance | F3 | F3 | 3.2 investment products |
| FC-SEC-144 | Variable policy lapse | F3 | F3 | 3.2 investment products |
| FC-SEC-145 | 529 plan | F3 | F3 | 3.2 investment products |
| FC-SEC-146 | Education savings plan | F3 | F3 | 3.2 investment products |
| FC-SEC-147 | Prepaid tuition plan | F3 | F3 | 3.2 investment products |
| FC-SEC-148 | ABLE account | F3 | F3 | 3.2 investment products |
| FC-SEC-149 | Section 1035 exchange | F3 | F3 | 3.2 investment products |
| FC-SEC-150 | Annuity tax deferral | F3 | F3 | 3.2 investment products |
| FC-SEC-151 | Regulation Best Interest | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-152 | Disclosure obligation | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-153 | Care obligation | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-154 | Conflict of interest obligation | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-155 | Compliance obligation | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-156 | Retail customer | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-157 | Conflict of interest | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-158 | Suitability | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-159 | Reasonable-basis suitability | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-160 | Customer-specific suitability | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-161 | Quantitative suitability | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-162 | Asset allocation | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-163 | Diversification | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-164 | Rebalancing | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-165 | Dollar-cost averaging | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-166 | Cost basis | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-167 | Capital gain | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-168 | Capital loss | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-169 | Short-term capital gain | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-170 | Long-term capital gain | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-171 | Wash sale | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-172 | Dividend reinvestment | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-173 | Capital gain distribution | F3 | F3 | 3.1-3.3 recommendations and tax |
| FC-SEC-174 | Traditional IRA | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-175 | Roth IRA | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-176 | SEP IRA | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-177 | SIMPLE IRA plan | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-178 | 401(k) plan | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-179 | 403(b) plan | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-180 | Defined contribution plan | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-181 | Defined benefit plan | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-182 | Vesting | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-183 | Employer matching contribution | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-184 | Elective deferral | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-185 | Rollover | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-186 | Direct rollover | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-187 | 60-day rollover | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-188 | Trustee-to-trustee transfer | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-189 | IRA one-rollover-per-year rule | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-190 | Required minimum distribution | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-191 | Roth conversion | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-192 | Qualified Roth IRA distribution | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-193 | Early distribution additional tax | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-194 | Retirement account beneficiary | F3 | F2 | 2.1 retirement accounts and distributions |
| FC-SEC-195 | Form CRS | F3 | F3 | 3.3 disclosures |
| FC-SEC-196 | Automated Customer Account Transfer Service | F3 | F3 | 3.4 account records and transfers |
| FC-SEC-197 | Nontransferable asset | F3 | F3 | 3.4 account records and transfers |
| FC-SEC-198 | Written customer complaint | F3 | F4 | 4.3 complaints and dispute resolution |
| FC-SEC-199 | Complaint record retention | F3 | F4 | 4.3 complaints and dispute resolution |
| FC-SEC-200 | Customer account statement | F3 | F3 | 3.4 account records and transfers |
| FC-SEC-201 | Trade date | F4 | F4 | 4.2 settlement |
| FC-SEC-202 | Settlement date | F4 | F4 | 4.2 settlement |
| FC-SEC-203 | T+1 settlement | F4 | F4 | 4.2 settlement |
| FC-SEC-204 | Settlement funding | F4 | F4 | 4.2 settlement |
| FC-SEC-205 | Redemption request | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-206 | Redemption payment deadline | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-207 | Late trading | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-208 | Deferred-load redemption order | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-209 | Exchange privilege | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-210 | Redemption fee | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-211 | Exchange fee | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-212 | Purchase fee | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-213 | Account fee | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-214 | Net redemption proceeds | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-215 | Fractional share | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-216 | No-load fund | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-217 | Trade confirmation | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-218 | Agency transaction | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-219 | Principal transaction | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-220 | Commission | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-221 | Markup | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-222 | Markdown | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-223 | Execution-time disclosure | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-224 | Order memorandum | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-225 | Order receipt time | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-226 | Order entry time | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-227 | Cancelled order record | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-228 | Best execution | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-229 | Interpositioning | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-230 | Market order | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-231 | Limit order | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-232 | Stop order | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-233 | Stop-limit order | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-234 | Day order | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-235 | Good-til-canceled order | F4 | F4 | 4.1-4.2 orders and execution |
| FC-SEC-236 | Transfer instruction form | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-237 | Carrying member | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-238 | Receiving member | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-239 | Account transfer freeze | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-240 | Transfer exception | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-241 | Residual credit position | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-242 | Municipal fund security | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-243 | 529 transaction confirmation | F4 | F3 | 3.4 account records and transfers |
| FC-SEC-244 | Arbitration | F4 | F4 | 4.3 complaints and dispute resolution |
| FC-SEC-245 | Mediation | F4 | F4 | 4.3 complaints and dispute resolution |
| FC-SEC-246 | Arbitration award | F4 | F4 | 4.3 complaints and dispute resolution |
| FC-SEC-247 | Predispute arbitration agreement | F4 | F4 | 4.3 complaints and dispute resolution |
| FC-SEC-248 | Selling dividends | F4 | F3 | 3.2-3.3 product features, costs and sales practices |
| FC-SEC-249 | Fund order withholding | F4 | F4 | 4.1-4.2 transaction processing |
| FC-SEC-250 | Customer complaint reporting | F4 | F4 | 4.3 complaints and dispute resolution |
