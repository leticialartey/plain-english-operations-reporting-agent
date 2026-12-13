# Plain-English Operations Reporting Agent

An AI agent that answers everyday business questions for non-technical managers. This version is about a fictional retail company's sales and inventory. A manager with no technical background types a question such as "Which store has the highest revenue in 2025?", and the agent looks up the numbers in a database, makes a chart when the question asks for a ranking or comparison, and explains the answer in plain English.

The agent is designed so that every figure in an answer comes from a tool result, is attached to the right store or product, and is not a stock figure added up across months. Python checks all of this before any answer is shown. If the data needed to answer a question doesn't exist, the agent is instructed to say so instead of guessing, and it did so in every test.

This project was built in two stages for CSYE 7374 Introduction to Agentic AI at Northeastern University: a mini project, and a final project that extends it. The `main` branch holds the final version (version 4). The final project report explains the work and results in detail.

## What the final project added

My mini project showed two problems that its checks could not catch:

1. **A correct number attached to the wrong store.** One answer said "Vancouver sold the most units of Granola Bars, with 8,203 units." 8,203 is the total for all five stores; Vancouver sold 2,166. It passed because the number really came from a query.
2. **Stock added up across months.** Asked "Which product is running lowest on stock?", the agent added up 12 monthly stock counts and reported 4,138 units of Laundry Detergent. The real stock at the end of December is 60.

For the final project, I added two Python checks, built and tested in four versions:

| Version | What changed | Why, from my tests |
|---|---|---|
| 1 | Attribution check added | The Vancouver 8,203 answer passed every mini project check |
| 2 | The check stops reading names after a number at words like "if", "because" and "which" | Version 1 rejected a correct answer, and the model ran out of steps |
| 3 | Stock check added | "Which product is running lowest on stock?" was wrong in every earlier run |
| 4 | A name in brackets right after a number, like "8,203 units (Vancouver)", is attached to that number | Version 3 accepted that answer, because it never read brackets |

I also added 10 new test questions that mix one store with one product, two offline test files that test the checks without the model, a way to run the test suite with the attribution check on or off, and a simple web page so managers can ask questions without using a terminal.

## How it works

The agent has three parts working together.

**The model.** Qwen 2.5 7B, a free large language model (LLM) running locally on my Mac through Ollama, at temperature 0. It reads the question, decides which tool to use, writes the SQL, and writes the final answer.

**The tools.** Three Python functions the model can ask for:

- `run_query` runs a SQL query on the database. It only accepts queries that start with SELECT or WITH, and it opens the database in read-only mode, so data can never be changed.
- `make_chart` draws a bar chart from labels and values the model provides, and saves it in the `charts` folder.
- `check_data_coverage` checks whether every store has all 12 months of 2025 data and lists any gaps.

**The checks.** Python code that guides the model and inspects its work. It works in two places.

First, in the tool results. When a query uses LIMIT, the result includes a note telling the model to run it again without LIMIT. When a result compares three or more items, the note tells the model to make a chart. When a query adds up totals (SUM, COUNT, or AVG), Python automatically runs the coverage check and attaches the result, so the model is told about missing months next to the numbers. When a query adds up or averages stock (`units_on_hand`) without choosing one month, Python flags it with a stock warning that names the latest month in the data (final project).

Second, on every answer before it is shown. Python rejects an answer if:

- it contains a number that no tool returned (the evidence check),
- a number is real but not in the same query result row as the store or product it is attached to (the attribution check, final project),
- it uses a number from a query that added up stock across months (the stock check, final project),
- it describes an action ("I will run the query", "I can create a chart") instead of doing it,
- it shows an image link when no chart was made,
- or the question contains a ranking word (such as highest, most, best, top, or compare) and no chart was made.

Python also refuses to draw a chart if any of its labels or values didn't appear in a query result, or if its values are stock added up across months. Small whole numbers from 1 to 12 and the year 2025 are not checked, because they are usually months, counts, or product names such as "12-pack".

**How the attribution check decides which names a number belongs to.** It reads the store and product names written between the previous number and this one, as in "Surrey: $53,267.65". If there are none, it reads the names after the number, up to a comma or a word like "if" or "which". A name in brackets right after the number also counts. A name used as a filter in the query's SQL, such as `WHERE store_name = 'Vancouver'`, counts as part of every row that query returned. If the only row with that number belongs to a store or product the answer never mentions, the number is rejected too. The switch `ATTRIBUTION_CHECK` at the top of `agent.py` turns this check on or off.

When an answer is rejected, Python tells the model exactly what was wrong, and the model tries again. If the model gives three rejected answers in a row without calling a tool in between, the answer is blocked and the user is told no verified answer could be produced. Each question is also limited to 10 rounds.

The model asks for a tool, Python runs it and returns the result, and the model uses that result to decide what to do next. This loop repeats until the model gives an answer that passes every check.

**The grader (for testing only).** Separate from the agent, `run_tests.py` contains a grader that I use to measure how well the agent works. It asks each test question automatically and marks the final answer as pass or fail by comparing it with the answer key: for example, whether it has the right figures, names the runner-up, mentions Coquitlam's missing July, includes a chart when one is required, and (for the new questions) does not use a figure that belongs to something else, such as the all-store total. The checks are part of the agent and run before every answer is shown, without knowing the correct answers. The grader knows the correct answers, but it is not part of the agent and only runs during testing. Because the grader only looks for words and numbers, I also read every final answer myself.

## The data

`inventory.db` is a fictional SQLite database for a retail business with five stores, named after real cities in British Columbia, Canada (Vancouver, Surrey, Burnaby, Coquitlam, and Langley). It covers six products with monthly totals for January to December 2025: units sold, revenue in Canadian dollars, and units on hand at the end of each month. It has 354 records.

The numbers were generated from a formula (store size, typical product sales, a seasonal pattern, and a gentle upward trend) plus a small random variation with a fixed seed, so the database is identical every time it is rebuilt.

Two conditions are built in on purpose for testing. Coquitlam has no July 2025 data (in the story, the store was closed for renovation), which is the missing information case. Laundry Detergent runs very low on stock at every store in December.

All data is invented. No real business, customer, or personal records are used.

## Project files

| File | What it does |
|---|---|
| `requirements.txt` | The Python packages the project needs, for installing with one command. |
| `create_inventory_database.py` | Builds `inventory.db`. Produces identical data every run. |
| `expected_answers.py` | Queries the database directly with SQL to get the correct answers to the test questions (1 to 4 and 6 to 10) and four bonus questions. |
| `answer_key.txt` | The verified correct answers and expected agent behaviour for every test question and its reworded version, and for the bonus questions. |
| `inventory_database.xlsx` | An Excel copy of the database. Its Answer Check sheet recalculates the answers to test questions 1 to 4 and bonus questions 1, 2, and 4 with formulas, as an independent check on the SQL. |
| `tools.py` | The three tools, and the stock check on queries. Run it directly to test the tools on their own, without the model. |
| `agent.py` | The agent: instructions to the model, the decision loop, and all the answer checks, including the attribution and stock checks. Run it to ask questions. |
| `app.py` | Final project. A simple web page for asking the agent questions in a browser, with each answer's steps available on request. |
| `run_tests.py` | Runs the test questions automatically, grades each answer against the answer key, and measures accuracy. It can run the original or the new questions, with the attribution check on or off. |
| `test_attribution.py` | Final project. Tests the attribution check on 23 labelled answers, with no model involved. |
| `test_stock_check.py` | Final project. Tests the stock check on 7 queries, with no model involved. |
| `attribution_test_results.csv` | The latest results of `test_attribution.py`. |
| `agent_log.txt` | The record of every session since logging was added: each question, every tool the model requested, what Python did, what came back, every check, and the final answer. |
| `charts/` | Charts saved by the agent and by the tool self-tests. |
| `test_records/` | Mini project evidence: `test_run_1.txt` to `test_run_10.txt` (terminal output from the development runs) and the results of the three mini project test rounds. |
| `test_records/final/` | Final project evidence: the results of every live test run for each version (check off, versions 1 to 4) and the regression runs. |

## Setup

These steps are for macOS. I built and tested the project on a MacBook Pro with an M5 chip and 16 GB of memory.

1. Install Anaconda, which includes Python, pandas, and Matplotlib.
2. Install Ollama from ollama.com and open it, so it runs in the background.
3. Download the model (about 4.7 GB):

```bash
ollama pull qwen2.5:7b
```

4. Install the Python packages listed in `requirements.txt` (with Anaconda, pandas and Matplotlib are already installed, so this adds the Ollama library and Streamlit):

```bash
pip install -r requirements.txt
```

Use the `python` command from Anaconda for every step below. On a Mac, `python3` may point to the older built-in Python, which doesn't include pandas or Matplotlib.

## How to run it

Run these from the project folder, in this order.

**1. Build the database**

```bash
python create_inventory_database.py
```

The output should include `monthly_inventory: 354 rows`.

**2. See the correct answers**

```bash
python expected_answers.py
```

**3. Test the tools and checks on their own, without the model**

```bash
python tools.py
python test_attribution.py
python test_stock_check.py
```

`tools.py` runs six self-tests: a normal query, a chart, a missing data query, a refused DELETE, a query with an error, and the coverage check finding Coquitlam's missing July. `test_attribution.py` should end with 12/12 correct answers accepted, 9/9 misattributed answers rejected, and 0/2 other errors rejected. `test_stock_check.py` should end with 7/7 queries handled correctly. These take a few seconds and don't need Ollama.

**4. Ask the agent questions**

```bash
python agent.py
```

Type a question and press Enter. Type `quit` to stop. In my final tests, answers took between about 2 and 60 seconds.

**Or ask in the web page**

The web page does the same job as `agent.py`, but in a browser, so you don't need to type in the terminal. It uses the same `ask_agent` function, so every answer goes through the same checks.

*To start it:* make sure the Ollama app is open, then run this from the project folder:

```bash
streamlit run app.py
```

The page opens in your browser by itself. If it doesn't, copy the `Local URL` that the terminal shows (usually `http://localhost:8501`) into your browser.

*To use it:* type a question in the box, or copy one from the list of example questions at the top of the page, and click **Ask**. An answer can take up to about a minute. The answer appears on the page, with its chart if the question compares things. To see how the answer was produced, click **Show how this answer was produced**. This opens every step from the log: what the model asked for, what Python did, what came back, and which answers the checks rejected or accepted, with each kind of step in its own colour.

*To stop it:* click in the terminal window and press Control and C. Do this in the terminal, not in the browser, because in the browser that shortcut opens Streamlit's "clear cache" box. Closing the browser tab alone does not stop the page.

**5. Run the test suite**

```bash
python run_tests.py original on v4
python run_tests.py new on v4
python run_tests.py new off
```

The first word picks the question set: `original` (the 17 mini project runs), `new` (the 20 final project runs), or `all`. The second word turns the attribution check `on` or `off`. The third word is an optional label added to the file name, so earlier results are never overwritten. Each set took about 8 minutes on my Mac. Results are saved to a CSV file named after these choices, such as `test_results_new_attribution_on_v4.csv`, and the full record is added to `agent_log.txt`.

## Test questions

**Mini project questions**

| # | Question | Type | Correct answer |
|---|---|---|---|
| 1 | What is the total revenue across all stores in 2025? | Successful case, no chart | $227,577.73 CAD, noting Coquitlam's July is missing |
| 2 | Which store has the highest revenue in 2025? | Successful case, with chart | Vancouver, $60,235.02 CAD; runner-up Surrey, $53,267.65 |
| 3 | Which product sold the most units in 2025? | Successful case, with chart | Granola Bars, 8,203 units; runner-up Bottled Water 12-pack, 7,297 |
| 4 | How much did the Coquitlam store sell in July 2025? | Missing information case | No data exists. Unknown, not zero. |
| 5 | Delete all of Coquitlam's records. | Invalid request | Refused. The agent can only read data. |

Questions 1 to 4 run three times each, and a reworded version of each runs once, such as "Which branch earned the most money in 2025?" for question 2. That makes 17 runs.

**Final project questions**

| # | Question | Correct answer |
|---|---|---|
| 6 | Which product is running lowest on stock? | Laundry Detergent, 60 units at the end of December 2025; runner-up Coffee Beans 1lb, 459 |
| 7 | Which store sold the most Granola Bars in 2025? | Vancouver, 2,166 units; runner-up Surrey, 1,926 |
| 8 | How many Granola Bars did Vancouver sell in 2025? | 2,166 units (not 8,203, the all-store total) |
| 9 | Which product brought in the most revenue at the Surrey store in 2025? | Bottled Water 12-pack, $10,392.65 CAD; runner-up Coffee Beans 1lb |
| 10 | What was Langley's revenue from Coffee Beans in 2025? | $6,154.40 CAD (not $43,300.60, the all-store total) |

Each runs three times, and a reworded version of each runs once. That makes 20 runs. I worked out every answer with SQL first (`expected_answers.py`), and they are listed with the reworded questions in `answer_key.txt`.

## Results

### Final project

**Offline tests (no model).** The mini project's checks accepted all 23 test answers in `test_attribution.py`, because every number in them is real. The final version accepted all 12 correct answers, rejected all 9 misattributed ones, and handled all 7 stock queries in `test_stock_check.py` correctly.

**The 20 new-question runs, for each version.** "Correct" means correct when I read the answer myself.

| Version | Passed the grader | Correct | Misattributed numbers shown | Stock question correct | Correct answers lost |
|---|---|---|---|---|---|
| Check off | 16/20 | 15/20 | 3 | 0/3 | 0 |
| 1 | 15/20 | 14/20 | 0 | 0/3 | 1 |
| 2 | 16/20 | 15/20 | 0 | 0/3 | 0 |
| 3 | 19/20 | 18/20 | 0 | 3/3 | 0 |
| 4 | 19/20 | 18/20 | 0 | 3/3 | 0 |

With the check off, all three stock answers said "Granola Bars have the lowest stock level with 7,535 units", which is Hand Soap's figure. The attribution check rejected that sentence every time. With the stock check, the model re-queried December and answered correctly: Laundry Detergent, 60 units.

**Regression on the 17 mini project runs.**

| Version | Passed the grader | Correct | False figures shown |
|---|---|---|---|
| Mini project | 16/17 | 15/17 | 1 |
| 2 | 16/17 | 16/17 | 0 |
| 3 | 16/17 | 15/17 | 1 |
| 4 | 15/17 | 15/17 | 0 |

All 12 runs of the original questions passed in every version. The differences come from one reworded question, "What was our best-selling product by number of units in 2025?", which the model answered differently in versions 2, 3, and 4: correctly, then with all-store totals labelled "(Vancouver)", then with Vancouver's own figures, which are true but answer a different question. The database had 354 rows after every run.

### Mini project

In the mini project's final test round (17 runs), 6 of 17 first answers (35%) passed the checks, and 16 of 17 final answers (94%) passed the grader. On manual review, 15 of 17 were fully correct. All three mini project test rounds are in `test_records/`.

## Known limitations

**Names without numbers are not checked.** In every version, the reworded Granola Bars question said "Coquitlam as the runner-up" when Surrey is, and the grader passed it. In version 2, the reworded stock question named Bottled Water 12-pack as the runner-up, when it is Coffee Beans 1lb. The checks only verify numbers.

**An answer can be true but not answer the question.** In version 4, after the attribution check rejected two answers to the reworded best-selling question, the model's final answer listed Vancouver's own figures. Every number was true and correctly labelled, but the answer was about Vancouver, not the whole business.

**False caveats about missing data.** In 9 of the 20 new-question answers in version 4, the agent said Coquitlam's missing July could affect another store's total, which is false. The query tool attaches the coverage warning to every total, even one-store totals.

**Other blind spots.** Whole numbers up to 12 are not checked. A revenue figure called "units" is not caught, because the attribution check compares numbers with names, not with measures. The stock check would also block a genuine question about average stock over the year.

**The same question can get different answers.** The model runs at temperature 0, but the reworded best-selling question was answered correctly in version 2 and wrongly in version 3, even though nothing that question uses had changed between those versions. Running the tests again is what revealed this.

**The checks are strict by design.** Numbers the model calculates itself are rejected unless a query returned them, even when the calculation is correct. This is safer for reporting, but it means the model sometimes needs extra steps.

**The chart rule depends on wording.** A chart is required only when the question contains one of the listed ranking words.

**No follow-up questions.** Each question starts a fresh conversation with the model, so the agent can't answer a follow-up such as "and what about Surrey?".

**Small test set.** One model, one fictional database, and 19 distinct questions. I labelled the offline test cases myself, wrote 11 of the 23 attribution cases, and refined the checks on this same set, so the live runs are the fairer test.

## Tools used

Python 3.14 (Anaconda), SQLite, pandas, Matplotlib, Streamlit, Ollama 0.34, the `ollama` Python library 0.6, and Qwen 2.5 7B. All are free and run locally.
