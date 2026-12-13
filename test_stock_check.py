# test_stock_check.py
# In this file, I am testing my new stock check on its own, without the model.
# Stock (units_on_hand) is a snapshot at the end of each month, so adding it up or
# averaging it across months doesn't show how much stock there is. In every test run
# before this check, the model answered "Which product is running lowest on stock?"
# this way, with 4,138 units of Laundry Detergent. The real stock at the end of
# December 2025 is 60.
# Each case below is a real or realistic query, with whether it should be flagged.
# The first three are queries the model actually wrote in my test runs.

from tools import adds_stock_across_months, run_query, LATEST_MONTH

CASES = [
    ("Live test: stock added up across all months", True,
     "SELECT product_name, SUM(units_on_hand) as total_stock FROM monthly_inventory "
     "JOIN products ON monthly_inventory.product_id = products.product_id "
     "GROUP BY product_name ORDER BY total_stock ASC"),
    ("Live test: the same, inside a subquery with LIMIT 1", True,
     "SELECT product_name, total_stock FROM (SELECT product_name, SUM(units_on_hand) as "
     "total_stock FROM monthly_inventory JOIN products ON monthly_inventory.product_id = "
     "products.product_id GROUP BY product_name) ORDER BY total_stock ASC LIMIT 1"),
    ("Live test: December only (correct)", False,
     "SELECT p.product_name, SUM(mi.units_on_hand) AS total_stock FROM products p "
     "JOIN monthly_inventory mi ON p.product_id = mi.product_id WHERE mi.month = '2025-12' "
     "GROUP BY p.product_name ORDER BY total_stock ASC"),
    ("Written: stock averaged across months", True,
     "SELECT p.product_name, AVG(m.units_on_hand) FROM monthly_inventory m "
     "JOIN products p ON m.product_id = p.product_id GROUP BY p.product_name"),
    ("Written: latest month picked with MAX(month) (correct)", False,
     "SELECT p.product_name, SUM(m.units_on_hand) FROM monthly_inventory m "
     "JOIN products p ON m.product_id = p.product_id "
     "WHERE m.month = (SELECT MAX(month) FROM monthly_inventory) GROUP BY p.product_name"),
    ("Written: stock kept separate for each month (correct)", False,
     "SELECT month, SUM(units_on_hand) FROM monthly_inventory GROUP BY month"),
    ("Written: units sold added up, not stock (correct)", False,
     "SELECT p.product_name, SUM(m.units_sold) FROM monthly_inventory m "
     "JOIN products p ON m.product_id = p.product_id GROUP BY p.product_name"),
]


if __name__ == "__main__":
    right = 0
    for name, should_flag, sql in CASES:
        flagged = adds_stock_across_months(sql)
        result = "correct" if flagged == should_flag else "WRONG"
        right += flagged == should_flag
        print(f"{name}\n  should be flagged: {should_flag}, flagged: {flagged} ({result})")

    print(f"\nSUMMARY: {right}/{len(CASES)} queries handled correctly")

    # I am showing what the model sees: the wrong figure and the right one, side by side
    wrong = run_query(CASES[0][2])["rows"][0]
    correct = run_query(CASES[2][2])["rows"][0]
    print(f"Stock added up across months: {wrong[0]}, {wrong[1]} units (wrong)")
    print(f"Stock at the end of {LATEST_MONTH}: {correct[0]}, {correct[1]} units (correct)")
