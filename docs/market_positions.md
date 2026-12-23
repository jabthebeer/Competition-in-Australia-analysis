# Market positions: who each framework mark acts through

*6 to 12 November 2026 (DECISIONS E-122, E-123, E-137). Moved here from [`industry_lens.md`](industry_lens.md) on 23 December 2026, when the Industry lens was rebuilt without the three columns (E-803). Code: `alicia/src/alicia/register/competition.py`. Tests: `alicia/tests/test_lens.py`.*

Legislative levers influencing competition shows, for each law, the market position it acts through: entrants, existing competitors, or monopolies and oligopolies.

## Every law is marked against the productivity framework

The marks come from the ALICIA productivity impact framework (v1.0, [`productivity_framework.md`](productivity_framework.md)): eight drivers, each marked from −2 (major harm) to +2 (major gain) with a reason, against the same market without the law.

- **Register items** carry their existing framework assessments.
- **Requirements** were marked against the framework on 7 November 2026, all 159 of them (`assessment` on each file):
  - Where the register already assesses the same law, the requirement uses its marks and evidence, so the two agree. This applies to payroll tax and Australia Post's reserved letter service; the security licence takes the occupational licensing setting's labour mark.
  - The rest follow the marking guide. Examples:
    - a licence or registration needed before trading: entry and exit −1;
    - a licence that narrows who may do the work: labour and skills −1;
    - ongoing paperwork, inspections and fees: regulatory burden −1;
    - portable long service leave: labour and skills +1 (entitlements move with the worker) against regulatory burden −1;
    - trading-hours and licence conditions on liquor: competition −1;
    - working with children checks that are not valid across states: market integration −1.
  - Four small obligations have **no material effect** (the framework's mark 0): business name registration, keeping employee records, Single Touch Payroll and the spam consent rules. Their summary says why.
  - All requirement marks are drafts at low confidence (reasoning and desk research), unless they come from a register assessment with higher confidence.

## Placing marks in the three columns

Each mark goes in the column of the market players it acts through. Legislative levers influencing competition tags each item with the position it most affects (11 November 2026, E-137):

| Column | Question | Drivers placed there |
|---|---|---|
| Entrants | Does it change how easily new businesses can start up, or enter from other states and countries? | Entry, exit and scale-up; Trade and market integration |
| Existing competitors | Does it change existing businesses' costs, or their ability and incentive to compete, invest and grow? | Competitive pressure; Regulatory burden; Labour mobility and skills; Capital deepening; Innovation; Price and tax signals |
| Monopolies and oligopolies | Does it shelter monopolies and oligopolies from rivals, or expose them to more competition? | Competitive pressure; and entry marks of ±2 |

Each cell also says what its effect means in plain words, for example "Harder to start up or enter" or "Shelters monopolies and oligopolies from rivals". The sign is the effect on productivity and competition, not on the firms: sheltering the largest players is negative.

**Most affects** (Legislative levers influencing competition): the position whose marks weigh most, that is, with the largest sum of absolute marks placed there. A tie names each. Because the regulatory burden, labour, capital, innovation and price marks all go to existing competitors, that position is the one most often named; the tag tells most about entry barriers and the shelter of the largest players.

Three refinements:

- **Bans, caps and exclusive rights.** An entry-exit mark of −2 or +2 is a ban, cap or exclusive right on entry, or its removal (the framework's marking guide). It shelters or exposes the incumbents, so it also lands with monopolies and oligopolies. An example is Australia Post's reserved letter service.
- **A mark can name its column** (`positions` on the mark) where the usual place would mislead:
  - the entry-exit marks about growing past a payroll or GST threshold go to existing competitors (14 register marks and the requirements that mirror them);
  - a cost only the largest firms bear, such as the $100 million modern slavery threshold, goes to monopolies and oligopolies.
- **A cell adds up its marks.** It is positive or negative by the total, and mixed when marks of both signs meet. It is shown darker when any mark is ±2, and lists each mark with its driver and reason. The overall framework mark (the sum of all marks), its band and the main driver are shown with the law.

The columns describe market positions, not firm sizes: "monopolies and oligopolies" means market power, and "existing competitors" means the firms already in the market, among which fixed costs weigh most on the smaller ones. Public data cannot show which firms in a class hold it (class-level concentration is not published; firm-level data such as BLADE are restricted).

## Limits

- **Marks are drafts.** Every one was drafted by AI-assisted desk research. A person has not checked them.
- **The framework weighs productivity and competition only.** It does not count a law's benefits to safety, consumers or the environment. A negative mark says a law adds cost or shelters incumbents, not that it should go.
- **Placing marks is mechanical.** The table of drivers and positions is a convention. A mark that acts through more than one group needs its own `positions`.
- **Requirement marks are rough.** Most requirements carry one or two −1 marks. Differences in how hard a licence is to get, or how large the burden is, are not captured.
