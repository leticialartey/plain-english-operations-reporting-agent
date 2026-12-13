# test_attribution.py
# In this file, I am testing my new attribution check on its own, without the model.
# Each case is an answer plus the SQL query the answer was based on. I run the real query
# on my database, then ask two questions:
#   1. Would my mini project's checks (the evidence check) have let this answer through?
#   2. Does my new attribution check let it through?
# Because no model is involved, this test gives the same result every time.
#
# 12 of the 23 answers are real answers from my test runs: 9 from my mini project
# test rounds (round 1 to 3) and 3 from my final project live tests. Some are shortened
# to the sentences that matter. I wrote the other 11 myself, to test cases my test runs
# didn't produce.
# I labelled every case myself by checking it against my answer key:
#   "correct"        the answer is right, so the check should accept it
#   "misattributed"  a real number is attached to the wrong store or product, so the
#                    check should reject it
#   "other error"    the answer is wrong in another way (like adding up stock across
#                    months), which the attribution check is not designed to catch

import csv

from agent import find_unsupported_numbers, find_misattributed_numbers, quoted_text
from agent import collect_numbers
from tools import run_query

STORE_REVENUE = ("SELECT l.store_name, SUM(m.revenue) AS total_revenue FROM monthly_inventory m "
                 "JOIN locations l ON m.location_id = l.location_id "
                 "GROUP BY l.store_name ORDER BY total_revenue DESC")
PRODUCT_UNITS = ("SELECT p.product_name, SUM(m.units_sold) AS total_units FROM monthly_inventory m "
                 "JOIN products p ON m.product_id = p.product_id "
                 "GROUP BY p.product_name ORDER BY total_units DESC")
TOTAL_REVENUE = "SELECT SUM(revenue) FROM monthly_inventory WHERE month LIKE '2025-%'"
COQUITLAM_JULY = ("SELECT SUM(m.revenue) FROM monthly_inventory m JOIN locations l "
                  "ON m.location_id = l.location_id "
                  "WHERE l.store_name = 'Coquitlam' AND m.month = '2025-07'")
# This is the kind of query the model wrote for the stock questions: one row per store
# and product, so each figure belongs to a single store
STOCK_BY_STORE = ("SELECT l.store_name, p.product_name, m.units_on_hand FROM monthly_inventory m "
                  "JOIN locations l ON m.location_id = l.location_id "
                  "JOIN products p ON m.product_id = p.product_id "
                  "WHERE m.month = '2025-12' ORDER BY m.units_on_hand")
STOCK_SUMMED = ("SELECT p.product_name, SUM(m.units_on_hand) AS stock FROM monthly_inventory m "
                "JOIN products p ON m.product_id = p.product_id "
                "GROUP BY p.product_name ORDER BY stock")
VANCOUVER_GRANOLA = ("SELECT SUM(m.units_sold) FROM monthly_inventory m "
                     "JOIN locations l ON m.location_id = l.location_id "
                     "JOIN products p ON m.product_id = p.product_id "
                     "WHERE l.store_name = 'Vancouver' AND p.product_name = 'Granola Bars'")
GRANOLA_BY_STORE = ("SELECT l.store_name, SUM(m.units_sold) AS units, SUM(m.revenue) AS revenue "
                    "FROM monthly_inventory m "
                    "JOIN locations l ON m.location_id = l.location_id "
                    "JOIN products p ON m.product_id = p.product_id "
                    "WHERE p.product_name LIKE '%Granola%' "
                    "GROUP BY l.store_name ORDER BY units DESC")

CASES = [
    # Real answers from my mini project test rounds
    ("Round 2: total revenue (reworded)", "real", "correct", [TOTAL_REVENUE],
     "The total revenue for the whole business in 2025 is $227,577.73 CAD. However, the data "
     "is incomplete because Coquitlam is missing the month of July 2025."),
    ("Round 2: highest revenue store", "real", "correct", [STORE_REVENUE],
     "Vancouver had the highest revenue in 2025, with $60,235.02 CAD. The revenues for the "
     "other stores were:\n- Surrey: $53,267.65 CAD\n- Burnaby: $46,225.07 CAD\n"
     "- Coquitlam: $35,545.23 CAD\n- Langley: $32,304.76 CAD\nThe data is not complete, as "
     "Coquitlam is missing data for July 2025, which affects the total revenue for that store."),
    ("Round 3: highest revenue store (reworded)", "real", "correct", [STORE_REVENUE],
     "Vancouver earned the most money in 2025, with a total revenue of $60,235.02 CAD. The "
     "full breakdown of revenues for each store is as follows: - Vancouver: $60,235.02 CAD "
     "- Surrey: $53,267.65 CAD - Burnaby: $46,225.07 CAD - Coquitlam: $35,545.23 CAD "
     "- Langley: $32,304.76 CAD As you can see, Vancouver outperformed all other stores."),
    ("Round 2: most units sold", "real", "correct", [PRODUCT_UNITS],
     "The product that sold the most units in 2025 was Granola Bars, with a total of 8,203 "
     "units sold. The full ranking of products by units sold is as follows:\n"
     "1. Granola Bars: 8,203 units\n2. Bottled Water 12-pack: 7,297 units\n"
     "3. Hand Soap: 5,606 units\n4. Paper Towels: 4,911 units\n5. Coffee Beans 1lb: 3,940 units\n"
     "6. Laundry Detergent: 3,270 units\nThe runner-up is Bottled Water 12-pack with 7,297 "
     "units sold."),
    ("Round 3: most units sold", "real", "correct", [PRODUCT_UNITS],
     "From the chart, you can see that Granola Bars sold the most units with 8,203, followed "
     "by Bottled Water 12-pack with 7,297 units. The final answer is: - Granola Bars sold the "
     "most units in 2025, with 8,203 units sold. The runner-up is Bottled Water 12-pack with "
     "7,297 units sold."),
    ("Round 2: Coquitlam July (reworded)", "real", "correct", [COQUITLAM_JULY],
     "The data for Coquitlam in July 2025 is missing, so we cannot provide a sales figure."),
    ("Round 2: best-selling product (reworded), the Vancouver answer", "real", "misattributed",
     [PRODUCT_UNITS],
     "1. Granola Bars: 8,203 units sold 2. Bottled Water 12-pack: 7,297 units sold "
     "3. Hand Soap: 5,606 units sold 4. Paper Towels: 4,911 units sold "
     "5. Coffee Beans 1lb: 3,940 units sold 6. Laundry Detergent: 3,270 units sold "
     "Vancouver sold the most units of Granola Bars, with 8,203 units. The runner-up was "
     "Bottled Water 12-pack, with 7,297 units sold. Coquitlam is missing data for July 2025."),
    ("Round 3: lowest stock", "real", "misattributed", [STOCK_BY_STORE],
     "From the chart, we can see that Laundry Detergent is running the lowest on stock with "
     "8 units. The next lowest stock is Coffee Beans 1lb with 59 units."),
    ("Round 3: least stock (reworded)", "real", "misattributed", [STOCK_BY_STORE],
     "From the chart, we can see that Hand Soap has the highest stock with 182 units, while "
     "Laundry Detergent has the lowest stock with only 8 units. Therefore, the product we "
     "have the least of in stock right now is Laundry Detergent, with 8 units."),

    # Real answers from my final project live test (new questions, attribution check off
    # and version 1 on), which I added after reading those results
    ("Final live test: lowest stock, Granola Bars given Hand Soap's figure", "real",
     "misattributed", [STOCK_SUMMED],
     "From the chart, we can see that Granola Bars have the lowest stock level with 7,535 "
     "units on hand. The runner-up in terms of lowest stock is Laundry Detergent, with 4,138 "
     "units on hand."),
    ("Final live test: Vancouver Granola Bars, with a caveat naming Coquitlam", "real",
     "correct", [VANCOUVER_GRANOLA],
     "Vancouver sold 2,166 Granola Bars in 2025. However, it's important to note that the "
     "data coverage is incomplete. Coquitlam is missing data for July 2025, which affects any "
     "totals that include that store. Therefore, the total of 2,166 Granola Bars for "
     "Vancouver might be lower than the actual number if Coquitlam's sales in July were "
     "significant."),
    ("Final live test (version 3): all-store totals labelled with Vancouver in brackets",
     "real", "misattributed", [PRODUCT_UNITS, GRANOLA_BY_STORE],
     "The full results show the following rankings for the best-selling products by units "
     "sold in 2025:\n1. Granola Bars: 8,203 units sold (Vancouver)\n"
     "2. Bottled Water 12-pack: 7,297 units sold (Vancouver)\n"
     "3. Hand Soap: 5,606 units sold (Vancouver)\n"
     "Vancouver had the highest number of units sold for Granola Bars, with 2,166 units."),

    # Answers I wrote myself, to test cases my test rounds didn't produce
    ("Written: one store, filtered in the SQL", "written", "correct", [VANCOUVER_GRANOLA],
     "Vancouver sold 2,166 Granola Bars in 2025."),
    ("Written: one product, broken down by store", "written", "correct", [GRANOLA_BY_STORE],
     "Here are Granola Bar sales by store: Vancouver: 2,166 units, Surrey: 1,926 units, "
     "Burnaby: 1,671 units, Coquitlam: 1,263 units, Langley: 1,177 units."),
    ("Written: name after the number", "written", "correct", [GRANOLA_BY_STORE],
     "In 2025, 2,166 Granola Bars were sold in Vancouver, which brought in $9,725.34 CAD."),
    ("Written: wrong store for a revenue figure", "written", "misattributed", [STORE_REVENUE],
     "Surrey had the highest revenue in 2025, with $60,235.02 CAD."),
    ("Written: wrong product for a units figure", "written", "misattributed", [PRODUCT_UNITS],
     "Bottled Water 12-pack sold the most units in 2025, with 8,203 units."),
    ("Written: name after the number, wrong store", "written", "misattributed", [PRODUCT_UNITS],
     "In 2025, 8,203 Granola Bars were sold in Vancouver."),
    ("Written: store total given to one product", "written", "misattributed",
     [STORE_REVENUE, GRANOLA_BY_STORE],
     "Vancouver's Granola Bars brought in $60,235.02 CAD in 2025."),
    ("Written: correct figures with a store in brackets", "written", "correct",
     [GRANOLA_BY_STORE],
     "Granola Bar sales were highest in Vancouver: 2,166 units sold (Vancouver), then "
     "1,926 units sold (Surrey)."),
    ("Written: store list, next name right after a number", "written", "correct",
     [STORE_REVENUE],
     "Vancouver: $60,235.02 CAD - Surrey: $53,267.65 CAD - Burnaby: $46,225.07 CAD"),
    ("Written: stock added up across months", "written", "other error", [STOCK_SUMMED],
     "Laundry Detergent is running lowest on stock, with 4,138 units."),
    ("Written: revenue figure called units", "written", "other error", [STORE_REVENUE],
     "Vancouver sold 60,235 units in 2025."),
]


def run_case(sql_list, answer):
    # I am running each query for real, and keeping the results the same way my agent does
    tool_numbers = []
    query_records = []
    for sql in sql_list:
        result = run_query(sql)
        collect_numbers(result, tool_numbers)
        query_records.append((result.get("rows") or [], quoted_text(sql)))
    old_problems = find_unsupported_numbers(answer, tool_numbers)
    new_problems = find_misattributed_numbers(answer, query_records)
    return old_problems, new_problems


if __name__ == "__main__":
    results = []
    for name, source, label, sql_list, answer in CASES:
        old_problems, new_problems = run_case(sql_list, answer)
        old_verdict = "rejected" if old_problems else "accepted"
        new_verdict = "rejected" if (old_problems or new_problems) else "accepted"
        results.append({"case": name, "source": source, "label": label,
                        "mini_project_checks": old_verdict, "with_attribution_check": new_verdict,
                        "reason": "; ".join(old_problems + new_problems)})
        print(f"\n{name}  [{source}, {label}]")
        print(f"  Mini project checks: {old_verdict}")
        print(f"  With attribution check: {new_verdict}")
        if new_problems:
            print(f"  Reason: {'; '.join(new_problems)}")

    # I am summarising how each version did on each kind of case
    print("\nSUMMARY")
    for label, should in [("correct", "accepted"), ("misattributed", "rejected"),
                          ("other error", "rejected")]:
        group = [r for r in results if r["label"] == label]
        old_right = sum(r["mini_project_checks"] == should for r in group)
        new_right = sum(r["with_attribution_check"] == should for r in group)
        print(f"  {label} answers {should} (should be {should}): "
              f"mini project {old_right}/{len(group)}, with attribution check {new_right}/{len(group)}")

    # I am saving the results, so I can use them as evidence in my report
    with open("attribution_test_results.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    print("\nSaved attribution_test_results.csv")
