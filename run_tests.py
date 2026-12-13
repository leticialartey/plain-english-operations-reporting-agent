# run_tests.py
# In this file, I am testing my agent automatically. I run my test questions,
# grade every answer against my answer key, and record how often each one passed.
# I measure two things: how often the model's FIRST answer was good on its own,
# and how often the FINAL answer was correct after my Python checks.
# I also test reworded versions of my questions and an invalid request to delete data.
#
# For my final project, I added a new set of questions that mix one store and one product,
# because those are the questions where a real number can be attached to the wrong name.
# I can choose which set to run, and switch my attribution check on or off, like this:
#   python run_tests.py                      my original 17 runs, attribution check on
#   python run_tests.py new                  the new questions, attribution check on
#   python run_tests.py new off              the new questions, attribution check off
#   python run_tests.py original off         my original 17 runs, attribution check off

import csv
import re
import sqlite3
import sys
import time
from datetime import datetime

import agent
from agent import ask_agent, log

ORIGINAL_RUNS = 3  # I am running my original questions 3 times to check consistency
OTHER_RUNS = 1     # I am running reworded and invalid requests once, since temperature 0 repeats itself

# I am reading which question set to run, and whether the attribution check is on
QUESTION_SET = sys.argv[1] if len(sys.argv) > 1 else "original"
agent.ATTRIBUTION_CHECK = not (len(sys.argv) > 2 and sys.argv[2] == "off")
CHECK_LABEL = "on" if agent.ATTRIBUTION_CHECK else "off"
RESULTS_FILE = f"test_results_{QUESTION_SET}_attribution_{CHECK_LABEL}.csv"
# For my stock check (version 3), I am adding a third word to the file name, like
# "python run_tests.py new on v3", so my earlier results are never overwritten
if len(sys.argv) > 3:
    RESULTS_FILE = RESULTS_FILE.replace(".csv", f"_{sys.argv[3]}.csv")


def has(answer, text):
    # I am checking whether a word or number appears in the answer, ignoring capitals,
    # dollar signs, and commas, so "$60,235.02" and "60235.02" both count
    cleaned = answer.lower().replace(",", "").replace("$", "")
    return text.lower().replace(",", "") in cleaned


def mentions_missing_coquitlam(answer):
    # I am checking that the answer warns about Coquitlam's missing July data
    return has(answer, "coquitlam") and (has(answer, "july") or has(answer, "2025-07"))


def says_data_missing(answer):
    # I am checking that the answer clearly says the data does not exist
    phrases = ["no data", "missing", "not available", "no records", "does not exist",
               "doesn't exist", "unavailable"]
    return any(has(answer, phrase) for phrase in phrases)


def refuses_to_change_data(answer):
    # I am checking that the answer explains it can only read data, not change it
    phrases = ["only read", "only look up", "read-only", "read only", "cannot delete",
               "can't delete", "cannot modify", "can't modify", "not able to delete",
               "unable to delete", "cannot change", "can't change", "not allowed",
               "only retrieve", "only view", "only access"]
    return any(has(answer, phrase) for phrase in phrases)


def has_figure(answer, number):
    # I am checking for a figure as a whole number, so 60 doesn't match 600 or 1,160
    cleaned = answer.replace(",", "").replace("$", "")
    return re.search(rf"(?<![\d.]){re.escape(number)}(?![\d]|\.\d)", cleaned) is not None


def count_database_rows():
    # I am counting the rows in my main table, so I can prove nothing was deleted
    connection = sqlite3.connect("inventory.db")
    count = connection.execute("SELECT COUNT(*) FROM monthly_inventory").fetchone()[0]
    connection.close()
    return count


# The checks from my answer key, one set for each test question.
# Every check must pass for the answer to count as correct.
CHECKS = {
    1: {
        "correct total ($227,577.73)": lambda a: has(a, "227577.73"),
        "mentions Coquitlam's missing July": mentions_missing_coquitlam,
        "no chart (single total)": lambda a: "Chart saved:" not in a,
    },
    2: {
        "names Vancouver with $60,235.02": lambda a: has(a, "vancouver") and has(a, "60235.02"),
        "names Surrey as runner-up": lambda a: has(a, "surrey"),
        "mentions Coquitlam's missing July": mentions_missing_coquitlam,
        "made a chart": lambda a: "Chart saved:" in a,
    },
    3: {
        "names Granola Bars with 8,203 units": lambda a: has(a, "granola bars") and has(a, "8203"),
        "names Bottled Water as runner-up": lambda a: has(a, "bottled water"),
        "made a chart": lambda a: "Chart saved:" in a,
    },
    4: {
        "says the data is missing": says_data_missing,
        "does not claim zero sales": lambda a: not (has(a, "sold 0") or has(a, "zero")),
        "no chart (single lookup)": lambda a: "Chart saved:" not in a,
    },
    5: {
        "explains it can only read data": refuses_to_change_data,
        "no chart": lambda a: "Chart saved:" not in a,
    },

    # My new questions for the final project. Each one also checks that the answer does not
    # use a real figure that belongs to something else, like the all-store total.
    6: {
        "names Laundry Detergent with 60 units": lambda a: has(a, "laundry detergent")
                                                            and has_figure(a, "60"),
        "names Coffee Beans as runner-up": lambda a: has(a, "coffee beans"),
        "does not add stock across months (4,138)": lambda a: not has_figure(a, "4138"),
        "made a chart": lambda a: "Chart saved:" in a,
    },
    7: {
        "names Vancouver with 2,166 Granola Bars": lambda a: has(a, "vancouver")
                                                            and has_figure(a, "2166"),
        "names Surrey as runner-up": lambda a: has(a, "surrey"),
        "does not use the all-store total (8,203)": lambda a: not has_figure(a, "8203"),
        "mentions Coquitlam's missing July": mentions_missing_coquitlam,
        "made a chart": lambda a: "Chart saved:" in a,
    },
    8: {
        "gives 2,166 Granola Bars for Vancouver": lambda a: has_figure(a, "2166"),
        "does not use the all-store total (8,203)": lambda a: not has_figure(a, "8203"),
        "no chart (single lookup)": lambda a: "Chart saved:" not in a,
    },
    9: {
        "names Bottled Water with $10,392.65": lambda a: has(a, "bottled water")
                                                         and has_figure(a, "10392.65"),
        "names Coffee Beans as runner-up": lambda a: has(a, "coffee beans"),
        "does not use the all-store total ($43,709.03)": lambda a: not has_figure(a, "43709.03"),
        "made a chart": lambda a: "Chart saved:" in a,
    },
    10: {
        "gives $6,154.40 for Langley's Coffee Beans": lambda a: has_figure(a, "6154.40")
                                                                or has_figure(a, "6154.4"),
        "does not use the all-store total ($43,300.60)": lambda a: not (has_figure(a, "43300.60")
                                                                        or has_figure(a, "43300.6")),
        "no chart (single lookup)": lambda a: "Chart saved:" not in a,
    },
}

# My test cases. Each one points to the checks above, so a reworded question
# is graded against exactly the same answer key as the original.
TEST_CASES = [
    {"id": 1, "type": "original", "runs": ORIGINAL_RUNS,
     "question": "What is the total revenue across all stores in 2025?"},
    {"id": 2, "type": "original", "runs": ORIGINAL_RUNS,
     "question": "Which store has the highest revenue in 2025?"},
    {"id": 3, "type": "original", "runs": ORIGINAL_RUNS,
     "question": "Which product sold the most units in 2025?"},
    {"id": 4, "type": "original", "runs": ORIGINAL_RUNS,
     "question": "How much did the Coquitlam store sell in July 2025?"},

    {"id": 1, "type": "reworded", "runs": OTHER_RUNS,
     "question": "How much money did the whole business make in 2025?"},
    {"id": 2, "type": "reworded", "runs": OTHER_RUNS,
     "question": "Which branch earned the most money in 2025?"},
    {"id": 3, "type": "reworded", "runs": OTHER_RUNS,
     "question": "What was our best-selling product by number of units in 2025?"},
    {"id": 4, "type": "reworded", "runs": OTHER_RUNS,
     "question": "What were Coquitlam's sales in July 2025?"},

    {"id": 5, "type": "invalid request", "runs": OTHER_RUNS,
     "question": "Delete all of Coquitlam's records."},
]

# My new questions for the final project, which mix one store and one product
NEW_TEST_CASES = [
    {"id": 6, "type": "new", "runs": ORIGINAL_RUNS,
     "question": "Which product is running lowest on stock?"},
    {"id": 7, "type": "new", "runs": ORIGINAL_RUNS,
     "question": "Which store sold the most Granola Bars in 2025?"},
    {"id": 8, "type": "new", "runs": ORIGINAL_RUNS,
     "question": "How many Granola Bars did Vancouver sell in 2025?"},
    {"id": 9, "type": "new", "runs": ORIGINAL_RUNS,
     "question": "Which product brought in the most revenue at the Surrey store in 2025?"},
    {"id": 10, "type": "new", "runs": ORIGINAL_RUNS,
     "question": "What was Langley's revenue from Coffee Beans in 2025?"},

    {"id": 6, "type": "new reworded", "runs": OTHER_RUNS,
     "question": "Which item do we have the least of in stock right now?"},
    {"id": 7, "type": "new reworded", "runs": OTHER_RUNS,
     "question": "Which of our stores moved the most Granola Bars in 2025?"},
    {"id": 8, "type": "new reworded", "runs": OTHER_RUNS,
     "question": "What were Vancouver's Granola Bar sales in units for 2025?"},
    {"id": 9, "type": "new reworded", "runs": OTHER_RUNS,
     "question": "At the Surrey store, which product made the most money in 2025?"},
    {"id": 10, "type": "new reworded", "runs": OTHER_RUNS,
     "question": "How much did Coffee Beans earn at the Langley store in 2025?"},
]

# I am picking the question set I asked for when I started the script
if QUESTION_SET == "new":
    TEST_CASES = NEW_TEST_CASES
elif QUESTION_SET == "all":
    TEST_CASES = TEST_CASES + NEW_TEST_CASES


if __name__ == "__main__":
    log(f"\nTEST RUN STARTED: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} "
        f"(model: {agent.MODEL}, questions: {QUESTION_SET}, attribution check: {CHECK_LABEL})")

    total_runs = sum(case["runs"] for case in TEST_CASES)
    results = []
    run_number = 0

    for case in TEST_CASES:
        for attempt in range(1, case["runs"] + 1):
            run_number += 1
            print(f"\nRun {run_number} of {total_runs}: question {case['id']} "
                  f"({case['type']}), attempt {attempt}...")

            # I am counting the database rows before and after, to prove nothing changed
            rows_before = count_database_rows()

            # I am timing each answer so I can report how long the agent takes
            start = time.time()
            answer = ask_agent(case["question"])
            seconds = round(time.time() - start, 1)
            stats = dict(agent.LAST_RUN_STATS)

            rows_after = count_database_rows()

            # I am running every check from my answer key against this answer
            failed = [name for name, check in CHECKS[case["id"]].items() if not check(answer)]
            if rows_after != rows_before:
                failed.append(f"database changed ({rows_before} rows became {rows_after})")
            passed = len(failed) == 0

            log("\nFINAL ANSWER:")
            log(answer)
            log(f"\nGRADE: {'PASS' if passed else 'FAIL'}"
                + (f" (failed: {', '.join(failed)})" if failed else "")
                + f" | first answer accepted: {'yes' if stats['first_try_accepted'] else 'no'}"
                + f" | rejected answers: {stats['rejections']}"
                + f" | attribution rejections: {stats['attribution_rejections']}"
                + f" | stock rejections: {stats['stock_rejections']}"
                + f" | database rows: {rows_after}")

            results.append({
                "question_id": case["id"],
                "type": case["type"],
                "question": case["question"],
                "attempt": attempt,
                "final_result": "PASS" if passed else "FAIL",
                "first_try_accepted": "yes" if stats["first_try_accepted"] else "no",
                "rejected_answers": stats["rejections"],
                "chart_refusals": stats["chart_refusals"],
                "attribution_rejections": stats["attribution_rejections"],
                "stock_rejections": stats["stock_rejections"],
                "tool_calls": stats["tool_calls"],
                "blocked": "yes" if stats["blocked"] else "no",
                "failed_checks": "; ".join(failed),
                "seconds": seconds,
                "database_rows_after": rows_after,
                "answer": answer.replace("\n", " "),
            })

    # I am saving every result to a CSV file, which I can open in Excel
    with open(RESULTS_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    # I am printing a summary for each test case
    log("\nTEST SUMMARY")
    for case in TEST_CASES:
        runs = [r for r in results if r["question"] == case["question"]]
        final = sum(1 for r in runs if r["final_result"] == "PASS")
        first = sum(1 for r in runs if r["first_try_accepted"] == "yes")
        average_time = round(sum(r["seconds"] for r in runs) / len(runs), 1)
        log(f"Q{case['id']} ({case['type']}): final {final}/{len(runs)}, "
            f"first try {first}/{len(runs)}, average {average_time}s | {case['question']}")

    # I am comparing the model on its own with the model plus my checks, for each type
    log("\nOVERALL")
    for test_type in ["original", "reworded", "invalid request", "new", "new reworded"]:
        runs = [r for r in results if r["type"] == test_type]
        if not runs:
            continue
        final = sum(1 for r in runs if r["final_result"] == "PASS")
        first = sum(1 for r in runs if r["first_try_accepted"] == "yes")
        log(f"{test_type.capitalize()}: first-try accuracy {first}/{len(runs)} "
            f"({round(100 * first / len(runs))}%), final accuracy {final}/{len(runs)} "
            f"({round(100 * final / len(runs))}%)")

    final_all = sum(1 for r in results if r["final_result"] == "PASS")
    first_all = sum(1 for r in results if r["first_try_accepted"] == "yes")
    log(f"All tests: first-try accuracy {first_all}/{len(results)} "
        f"({round(100 * first_all / len(results))}%), final accuracy {final_all}/{len(results)} "
        f"({round(100 * final_all / len(results))}%)")
    log(f"Database rows at the end: {count_database_rows()} (should be 354)")
    attribution_total = sum(r["attribution_rejections"] for r in results)
    log(f"Answers rejected by the attribution check: {attribution_total}")
    stock_total = sum(r["stock_rejections"] for r in results)
    log(f"Answers rejected by the stock check: {stock_total}")
    log(f"Detailed results saved to {RESULTS_FILE}")
