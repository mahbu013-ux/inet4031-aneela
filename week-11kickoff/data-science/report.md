# Support staffing: how many agents, and when

**In one line:** staff **5 agents on weekdays 07:00 to 10:00**, 3 to 4 for the rest of
06:00 to 18:00, 1 overnight and 2 at the weekend peak. Plan to grow the morning peak to
**6 agents** if volume rises 20%.

## The question
Dana asked: *how many support agents do we need, in which hours, and for which kinds of
incident?*

## What we found
1. **Volume is rising steadily.** Full weeks went from 491 incidents (week ending
   2026-07-19) to 612 (week ending 2026-12-06). A straight-line fit gives **+4.55 incidents
   per week, each week** (95% CI +2.99 to +6.10, p = 1.6e-05), about 0.8% of a typical week.
   A rise this steady is very unlikely to be chance. It does not say why volume is rising
   or that it will keep rising. *Chart: `output/volume_trend.png`.*
2. **Demand comes in two weekday peaks.** In the last 4 full weeks, weekdays averaged
   **9.8 incidents an hour at 07:00 and 08:00**, 9.25 at 09:00, and a second bump of about
   8.4 an hour from 13:00 to 14:00. Overnight averages 1.2 an hour. Weekends peak at
   3.9 an hour (08:00). *Source: `output/staffing.csv`.*
3. **Scanners are the busiest category, but network incidents stay open longest.**
   Scanners/handhelds account for 30.4% of incidents (3,481), then dispatch app 21.6% and
   printers/labels 20.1%. *Chart: `output/busiest_categories.png`.* Network incidents are
   only 12.1% of volume, but their median time open is 17.8 h and their 90th percentile is
   77 h, compared with 3.9 h and 13.6 h for printers/labels (Mann-Whitney p = 2.6e-260).
   *Chart: `output/resolution_distribution.png`.*

| Category | Incidents | Median open (h) | 90th pct open (h) |
| --- | ---: | ---: | ---: |
| Scanners / handhelds | 3,481 | 5.9 | 21.4 |
| Dispatch app | 2,473 | 10.5 | 44.7 |
| Printers / labels | 2,299 | 3.9 | 13.6 |
| Logins / access | 1,806 | 1.5 | 4.3 |
| Network | 1,390 | 17.8 | 77.0 |

## How we got the number
agents needed in an hour = (incidents arriving per hour × hours of agent work per incident)
÷ share of the hour an agent spends on incidents

| Input | Value | Where it comes from |
| --- | --- | --- |
| Arrivals per hour | measured per hour of day | Weekdays 2026-11-09 to 2026-12-06 (20 days). Recent weeks only, because volume is growing |
| Handling time | 20 min = 0.333 h per incident | **Assumed.** The data has no agent work time |
| Utilisation | 0.75 | **Assumed.** Agents spend 45 minutes of each hour on incidents |

| Hour | Arrivals/h | × 0.333 h ÷ 0.75 | Agents (rounded up) |
| --- | ---: | ---: | ---: |
| Weekday peak (07:00) | 9.80 | 4.36 | **5** |
| Weekday average, 06:00 to 18:00 | 7.42 | 3.30 | **4** |
| Overnight average | 1.24 | 0.55 | **1** |
| Weekend peak (08:00) | 3.88 | 1.72 | **2** |

We round up because a fraction of an agent cannot answer a call. The per-hour headcount
(`output/staffing.csv`) is 5 for 07:00 to 09:59, 4 for 10:00 and 13:00 to 15:59, 3 for
11:00 to 12:59 and 16:00 to 17:59, and 2 at 06:00 and 18:00.

## Assumptions and limits
- **The data is synthetic.** I planted the categories, the two daily peaks, about 1%
  weekly growth and a different resolution time per category (see `DATA.md`). The analysis
  recovering them shows the pipeline works. It says nothing about a real operation.
- **Resolution time is not work time.** A network incident open for 18 h may need only
  30 minutes of an agent's work. That is why resolution time is not used as handling time.
- **Handling time drives the answer.** At 15 min the weekday peak needs 4 agents. At
  30 min it needs 7 (9.8 × 0.5 ÷ 0.75 = 6.5). Measuring real handling time for a couple of
  weeks is the single best way to improve this number.
- **The model ignores queueing.** Random arrivals bunch up, so at 75% utilisation some
  callers still wait. A queueing model such as Erlang C would add a margin at the peak.
  We did not build one.
- Holidays, outages, seasonal peaks, priorities and reopened tickets are not in the data.

## If volume grows 20%
Same arithmetic, arrivals × 1.2:

| Hour | Arrivals/h | × 0.333 h ÷ 0.75 | Agents |
| --- | ---: | ---: | ---: |
| Weekday peak (07:00) | 11.76 | 5.23 | **6** (+1) |
| Weekday average, 06:00 to 18:00 | 8.91 | 3.96 | **4** (same, but with no slack) |
| Overnight average | 1.49 | 0.66 | **1** |
| Weekend peak (08:00) | 4.65 | 2.07 | **3** (+1) |

At the measured trend (+4.55 a week on about 600), 20% more volume is roughly six months away.

## Recommendation
- **Weekdays 07:00 to 10:00: 5 agents.** This is the morning shift-start peak, when most
  scanner and handheld incidents arrive.
- **Weekdays 10:00 to 16:00: 4 agents**, dropping to 3 over 11:00 to 13:00 for breaks.
  **06:00 to 07:00 and 16:00 to 18:00: 2 to 3 agents.**
- **Overnight: 1 agent on call. Weekends: 2 agents from 07:00 to 16:00, 1 otherwise.**
- **Categories:** train the peak agents on scanners/handhelds and dispatch app, which
  together are 52% of volume. Fix network's 77-hour tail with an escalation path to the
  network team or vendor, not with extra front-line agents.
- **Plan for 5 to 6 agents at the weekday peak.** Add the sixth, and a third weekend
  agent, once weekly volume passes about 700 (today: 612). Revisit all of this once real handling
  times are measured.
