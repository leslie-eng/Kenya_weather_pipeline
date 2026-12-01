# Kenya City Weather Pipeline

Build log and design notes. This file holds the questions for each step of the build. Answer each one in your own words when you reach the step it belongs to; two or three sentences is enough. If you cannot answer yet, write what you tried and what is unclear.

Task numbers (0.1, 1.2 ...) and requirement IDs (E1, T6 ...) refer to the plan "Kenya City Weather Pipeline: requirements and build plan".

Sections to write yourself at the end: what the pipeline does, how to run it, and credits (requirement O9).

---

## Layer 0: skeleton

**Q0.1 (config)** Where do the town list, API URLs, start date, delay days and retry settings live, and why not inside the functions that use them?

Answer:

**Q0.2 (secrets, L5)** Why must `.env` be listed in `.gitignore` before your first commit, and what does that protect?

Answer:

**Q0.3 (layout, O7)** In your own words, which file calls which, starting from `pipeline.py`, and what does each file own?

Answer:

---

## Layer 1: extract

**Q1.1 (E2)** If Kisumu times out, what happens to Mombasa, Nakuru and Eldoret in your design, and why? What does `get_json` do instead of ending the program, so that its caller decides?

Answer:

**Q1.2 (E1, E7)** Which errors can `requests` raise, and is there one parent class that covers them? Which failures do you retry and which not? Why is retrying an HTTP 400 pointless?

Answer:

**Q1.3 (E1)** Why wait longer each time (1 s, 2 s, 4 s) instead of retrying at once or at a fixed gap?

Answer:

**Q1.4 (E7)** At 2 a.m., what do you want the log to tell you about a failed call?

Answer:

**Q1.5 (E3)** Why filter geocoding with `countryCode=KE`? What does your code do when a search returns no match? (The docs do not say what comes back.)

Answer:

**Q1.6 (E3)** Decision: geocode on every run, or only when `dim_city` lacks the town? What does each choice cost you?

Answer:

**Q1.7 (E4, I2)** Which values in the weather request come from the geocoder, which from the watermark and which from config? Why can they not be typed in as constants?

Answer:

**Q1.8 (E4)** Why does the window end at today minus 5 days? What do the docs say about the delay, and what do they not say?

Answer:

**Q1.9 (E3, O4)** Which part of your main flow loops over towns, and which part runs once per run?

Answer:

---

## Layer 2: transform

**Q2.1 (T1)** Warm-up 2: in words, what steps turn the API's lists into one dictionary per town per day, for any number of days and variables? What do your steps assume about the lists, and how will you check that before trusting it?

Answer:

**Q2.2 (T1)** What silently breaks if the API adds a variable or changes the order of its lists, and what structure labels each value?

Answer:

**Q2.3 (T1, T2)** `zip_longest`: for equal-length lists, how does it differ from `zip`? Is unequal length the real risk here, or nulls inside the lists?

Answer:

**Q2.4 (T2)** What does `float("nan") < 50` return? What would that do to a validation rule, and why is `None` safer?

Answer:

**Q2.5 (T5)** Why is the season stored in `dim_date` instead of being worked out again in every query?

Answer:

**Q2.6 (T6a)** Decision: which fields are required? What if only wind is missing?

Answer:

**Q2.7 (T6e)** Decision: reject both duplicate rows, or keep the first and reject the rest? Which is easier to defend when you reconcile counts?

Answer:

**Q2.8 (T4)** Decision: round the inputs before deriving `temp_avg`, or round the result? Can the two give different answers? Try one example.

Answer:

**Q2.9 (T6)** Why do bad rows go to `rejected_records` with a reason instead of raising an exception?

Answer:

**Q2.10 (T7)** Why must every extracted record end as exactly one outcome, loaded or rejected?

Answer:

---

## Layer 3: load

**Q3.1 (L1)** For every column in the six tables, which type did you choose and why? A table of column, type and a one-line reason works.

Answer:

**Q3.2 (L1, L3)** Why does the fact table need a composite primary key? What breaks with `city_id` alone?

Answer:

**Q3.3 (L2)** Why must `dim_city` and `dim_date` load before `fact_daily_weather`? What does the database do if you reverse the order?

Answer:

**Q3.4 (L3)** What does an UPSERT do that a plain insert does not, and why does that make a rerun safe?

Answer:

**Q3.5 (L4)** Why one transaction for all the tables? What state is the database left in if the fact insert fails halfway without it?

Answer:

**Q3.6 (L5, L6)** How do you know no password is in your code, your logs or Git, and what did you check? Why close the connection on every outcome?

Answer:

---

## Layer 4: incremental loading and operations

**Q4.1 (I2)** How do the watermark and the 5-day delay decide exactly which dates to request?

Answer:

**Q4.2 (I5)** Warm-up 1: on 2026-11-25, Mombasa's watermark is 2026-11-20 and you delete its last 7 days of fact rows. (a) What do you set the watermark back to? (b) What window does the next run request? (c) How many Mombasa rows does it report as loaded? Show your counting.

Answer:

**Q4.3 (I1)** Decision: does the watermark hold the last day requested or the last day successfully loaded? What happens when the last day of the window was rejected?

Answer:

**Q4.4 (I4)** Section 4.3 of the brief puts the watermark update in the load transaction; section 4.4 says it moves only after the commit. How can both be true in your design?

Answer:

**Q4.5 (I3)** Why does a second run on the same day load 0 rows, and what in your design guarantees nothing is duplicated?

Answer:

**Q4.6 (O3)** If the load rolled back, where is the run-log row written so that it survives?

Answer:

**Q4.7 (O1)** When extracted does not equal loaded plus rejected, what could have caused it and where do you look first?

Answer:

**Q4.8 (I2)** Decision: whose "today" defines today minus 5 when the scheduler's machine is not in Kenya's timezone?

Answer:

**Q4.9 (O4, O6)** When cron or Task Scheduler starts the script, which folder is it in? What does opening the log in write mode do to yesterday's log? Which of your paths would break?

Answer:

---

## Layer 5: business SQL and README

**Q5.1 (O8)** For each business question, which tables do you join and what do you group by?

Answer:

**Q5.2 (O8)** Do the answers look plausible? How did you check at least one against the raw data?

Answer:

**Q5.3 (acceptance)** Which of the nine acceptance checks did you watch pass, and which needed a fix first?

Answer:

---

## Explain it back (answer without looking at your earlier answers, then compare)

**Q6.1** Why must the weather data be reshaped from columns into rows before loading?

Answer:

**Q6.2** Why does the fact table need a composite primary key?

Answer:

**Q6.3** How do the watermark and the 5-day delay decide exactly which dates to request?

Answer:

**Q6.4** Why do the dimensions load before the fact table, all in one transaction?

Answer:

---

## Stretch goals (optional)

**QS.1 (S4)** Why does reloading the last 3 days on every run stay safe because of the UPSERT?

Answer: