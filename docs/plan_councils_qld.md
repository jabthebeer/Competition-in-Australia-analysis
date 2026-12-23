# Every council in Queensland, and every council requirement

*Subplan of [`plan_councils.md`](plan_councils.md), 2 December 2026 (DECISIONS E-372). Draft: compiled by AI-assisted desk research; not yet checked.*

## What the owner asked

On 2 December 2026 the owner chose Queensland as the next state to cover in full (decision D5), and asked to widen the scope to "all council data". This plan reads that as follows:

- **Every council:** all 77 Queensland local governments. Weipa is an ABS area but a town authority, so it is left out.
- **Every requirement a local law places on a business.** Each approval, licence, registration or notice a business needs, and each duty that falls on a business as such. Until now only 8 families were searched for.

The WA pilot covered every council but only the 8 families. Step Q-6 widens WA to the same scope, from the Gazette text already cached.

## Why Queensland works

- **One model for many councils.** The state published model local laws in 2010, and many councils, Winton and Toowoomba among them, based their laws on these. How many did so is checked in Q-1. Local Law No. 1 (Administration) lists the "prescribed activities" that need the council's approval. A subordinate local law then sets out each activity in its own schedule, with its conditions and exemptions. Winton's Subordinate Local Law No. 1 (2024), for example, has schedules for 21 activities. They include commercial use of roads, advertising devices, caravan parks, camping grounds, public swimming pools, shared facility accommodation and temporary entertainment events. Each prescribed activity a council adopts is one requirement.
- **Consolidated versions.** A council may adopt a consolidated version of a local law, which is then taken to be the local law (Local Government Act 2009 (Qld) s 32). The state must keep a database of every council's local laws that the public can view (s 31). Where a council publishes a consolidated version, a requirement can quote the law as in force and have high confidence. WA requirements quote the law as made.

## What can be reached

Checked on 2 December 2026:

- **Council websites.** A script found the site of 61 of the 77 councils at the usual address, and 52 of them link to a local-laws page from the home page. 6 refuse automated requests: Cairns, Douglas, Lockyer Valley, North Burnett, Townsville and Whitsunday. The other 10 use another address, which a search will find.
- **The state's local laws database** (statedevelopment.qld.gov.au) is behind bot protection. Its documents are stored on a separate file host, and single documents found through a search can be read, as Toowoomba's were in E-6. The file host's full list is not used.
- **The Government Gazette** (publications.qld.gov.au). Its catalogue can be read, but its PDFs are behind bot protection. Gazette notices only name the laws made in any case, without their text.
- **The 2017 open dataset** of all Queensland local laws (data.qld.gov.au, CC BY 3.0) is behind the same protection.

We don't get around bot protection (data licensing approach, approved 2 December 2026). For the 6 blocked councils, the fallback is single documents found through a search, then ABLIS listings. Saving the files by hand is a last resort.

## Scope

**In:**
- every prescribed activity in each council's Local Law No. 1 and subordinate local laws;
- approvals in the other local laws, such as keeping animals for a business (kennels, catteries), and permits in the parking and roads local laws;
- duties on businesses as such, such as a shop's duty to manage its shopping trolleys.

**Out:**
- duties on residents (fencing, overgrown land and keeping pets);
- council meeting rules;
- cemetery rules, except approvals that businesses need (funeral directors);
- planning schemes, which stay as land-use data (E-3).

**Fees** are not set in Queensland local laws, but in each council's register of cost-recovery fees. They are left to a later step (decision Q3 below).

## Method

1. **Q-1. List the laws.** For each council, find the local-laws page and list every local law and subordinate local law in force, with its version date. The list goes in `data/processed/legislation/qld_local_laws.csv`, built by a new script `alicia/scripts/qld_local_laws.py`. The texts are cached in `data/raw/law_text/` and are not committed.
2. **Q-2. Find the requirements.** Read each Local Law No. 1 for the prescribed activities the council adopted, and each schedule for its exemptions and conditions. Read the other local laws for approvals and business duties, using the model wording ("must not ... without an approval", "the operator of ... must"). Every match is read and quoted by hand before it is filed.
3. **Q-3. File the requirements.** File one requirement for each council and activity, under the methods rules for councils, quoting the clause and the schedule. New families are named after the model law's activities, such as `council-shared-accommodation-approval` and `council-public-pool-approval`. A family that a state Act already covers is not filed per council (methods rule 7). Caravan parks are a council approval in Queensland, so they stay a council family.
4. **Q-4. Blocked councils.** For the 6 blocked councils, use documents found through a search, then ABLIS. Record what could not be read.
5. **Q-5. Check and report.** Check every quote against its source and a sample of 20 councils by hand. Write a variation table for all 77 councils by family, rebuild the generated files and run the 3 checks.
6. **Q-6. Widen WA.** Re-read the 334 WA laws in force for every business requirement, not only the 8 families, from the cached Gazette text.

Each step is committed and opened as a PR on its own.

## Size

This is a rough guide only, from the Winton and Toowoomba schedules. A council typically adopts 10 to 20 prescribed activities. With the other local laws, that gives about 800 to 1,500 Queensland requirements. Q-6 might add 300 to 600 in WA. The 18 sample councils and the WA pilot suggest about half of the activities apply to businesses.

## Limits

- **Councils' own copies.** Consolidated copies on council websites are the council's, not an official register's. Each requirement gives the version date the council shows.
- **Model wording.** Councils change the model laws. A pattern finds the model wording, so a council's own wording is found only when the clause is read.
- **Licences.** Queensland legislation is CC BY 4.0. Council websites set their own terms, so we keep short quotes and summaries only, in line with the data licensing approach.

## Decisions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | Is "all council data" every requirement a local law places on businesses, as above, rather than also planning schemes and rates? | Yes. Planning schemes stay as land-use data. Rates are a tax, and are out of scope for the register |
| Q2 | For the 6 councils whose sites refuse scripts, use searched documents and ABLIS first, and ask you to save files only if those fail? | Yes |
| Q3 | Add each approval's fee from the council's fee register, as a later step? | Yes, after Q-5. Fees change each year, so each would carry its date |
| Q4 | Widen WA to the same scope (Q-6)? | Yes. The text is already cached, so it is cheap |

## Progress

- **Q-1 done 2 Dec 2026 (E-374).** 1,241 local laws and subordinate local laws listed for 59 of the 77 councils, in `data/processed/legislation/qld_local_laws.csv`. 57 councils have a Local Law No. 1 (Administration) on the state model. 18 councils are left for Q-4: 6 sites refuse automated requests, 3 were not found and 9 link no local law the crawl could find.
- **Q-2 part 1 done 3 Dec 2026 (E-375).** 288 requirements filed in 38 councils from the prescribed activities in each Local Law No. 1, listed in `data/processed/legislation/qld_prescribed_activities.csv`. 10 activities in Banana and Noosa are held, as their offence clause could not be read. Moreton Bay's 2011 laws were repealed by its 2023 local laws, so it moves to part 2. Part 2 reads the other local laws for approvals and business duties (such as shopping trolleys and entertainment venues), and the councils that do not use the model laws.
- **Q-2 part 2 and Q-3 done 7 Dec 2026 (E-376).** 52 more requirements: Moreton Bay's 2023 laws, Gold Coast, Ipswich, Logan, Brisbane, Bundaberg, Somerset and Flinders, and the shopping-trolley duty in 6 councils. 340 Queensland council requirements in 46 councils. `data/processed/legislation/qld_council_coverage.csv` lists every council with what was read and filed: 13 councils have laws listed but no requirement found, mostly because their documents are scanned images, and 18 are not read (Q-4). Steps Q-2 and Q-3 were done together, so E-377 to E-379 stay with Q-4 to Q-6.
- **Q-4 done 7 Dec 2026 (E-377).** 142 requirements filed from ABLIS listings, at medium confidence, for 27 councils: the 18 whose laws were not read (6 sites refuse automated requests, 3 were not found and 9 link no local law) and 9 of the 13 whose laws were read but gave no requirement, mostly because they are scanned images. Each quotes the ABLIS description and names the local laws ABLIS lists; the law's text is not quoted. Queensland now has 495 council requirements in 73 of the 77 councils. Noosa, Torres Strait Island, Woorabinda and Yarrabah have none yet: their ABLIS pages were not found. The coverage list marks councils filed from ABLIS. Q-5 should quote the law itself where a readable copy is found (for example the state database copies of Sunshine Coast's Local Law No. 1 and Tablelands' Local Laws 6 and 8).
- **Q-5 done 14 Dec 2026 (E-378).** The law itself is now quoted for 11 requirements first filed from ABLIS: 5 in Sunshine Coast (from the consolidated Local Law No. 1 in the state's local laws database, at high confidence), 5 in Cassowary Coast (its own 2022 permit system, in which one "general activity" permit covers trading, footpath dining, busking, filming, markets and events) and Cairns' advertising devices (Local Law No. 4 from the state database; its offence clause, in Local Law No. 1, is still unread). 8 new requirements: 5 more in Cassowary Coast (busking, filming, markets, events and cane railways), accommodation parks in Redland and Rockhampton (the activity reader now knows this name), and a new family for Redland's approval to run a ferry, charter or hire service from a council boat ramp (Subordinate Local Law No. 1.17). Queensland now has 503 council requirements in 73 councils. A hand check of one requirement in each of 20 randomly chosen councils (`docs/review/qld_council_check.csv`) found all 20 right in substance; one cited the wrong subsection, which also affected 20 others in Cherbourg, Kowanyama and Napranum (s 5(1), not s 5(2)), now fixed. Every quote was matched against its source. `qld_local_laws.py coverage` also writes `data/processed/legislation/qld_council_variation.csv`: each council by family, showing whether the law or only an ABLIS listing is quoted. The QLD market gap is removed (Cassowary Coast has one), and 7 not-searched gaps are logged for the new ferry family in the other states. Tablelands' laws were not found in the state database, so its requirements stay on ABLIS.
- **Q-6 done 23 Dec 2026 (E-379).** WA widened: a new command `wa_local_laws.py wider` reads every principal local law not found repealed (1,418 titles, against 443 in the pilot's 8 families) for permit and licence clauses outside the pilot's families, and writes `data/processed/legislation/wa_business_clauses.csv` (220 clauses). 209 new WA requirements, each quoting the newest law that holds the clause, as made: approval to use a hoist or crane over a street (92 councils) and to teach, coach or train for profit on council property (93), both new families; lodging house registration under councils' health local laws (19, filed as shared accommodation); kennel licences (2); and approval for commercial vehicle wrecking (3, a new family). WA now has 656 council requirements in 118 councils. Every quote was matched against the Gazette text. 21 not-searched gaps are logged for the 3 new families, and the WA kennel and shared-accommodation gaps are removed. The other clauses found when every law is read are about residents or the public (liquor, fires, animals, camping, vehicles on reserves), not businesses. The test that a law is in force is the pilot's (no later repeal naming it was found), so some older health and dog laws may have been replaced; each requirement quotes the newest law holding the clause.

## Decision numbers

E-372 records D5 and this plan, and E-373 the Sydney fix. Steps Q-1 to Q-6 take E-374 to E-379.
