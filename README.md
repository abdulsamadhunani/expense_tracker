# expense_tracker
Track your expenses easily on your control without the fear of data stealing
"""Personal Expense Tracker - pure Python, ZERO imports.

Storage format (expenses.txt), one expense per line:
    id|date|amount|category|description
The '|' character is not allowed inside text fields.
"""

DATA_FILE = "expenses.txt"
SEP = "|"
DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


# ---------- Date helpers (no datetime module) ----------

def is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def is_valid_date(text):
    """True if text is a real calendar date in YYYY-MM-DD."""
    parts = text.split("-")
    if len(parts) != 3 or len(parts[0]) != 4 or len(parts[1]) != 2 or len(parts[2]) != 2:
        return False
    if not all(p.isdigit() for p in parts):
        return False
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    if year < 1900 or year > 2100 or month < 1 or month > 12:
        return False
    limit = DAYS_IN_MONTH[month - 1]
    if month == 2 and is_leap(year):
        limit = 29
    return 1 <= day <= limit


def is_valid_month(text):
    parts = text.split("-")
    if len(parts) != 2 or len(parts[0]) != 4 or len(parts[1]) != 2:
        return False
    if not (parts[0].isdigit() and parts[1].isdigit()):
        return False
    return 1900 <= int(parts[0]) <= 2100 and 1 <= int(parts[1]) <= 12


# ---------- File handling ----------

def parse_line(line):
    """Turn one file line into a record dict, or None if malformed."""
    parts = line.rstrip("\n").split(SEP)
    if len(parts) != 5:
        return None
    id_text, when, amount_text, category, description = parts
    if not id_text.isdigit() or not is_valid_date(when):
        return None
    try:
        amount = float(amount_text)
    except ValueError:
        return None
    if not (0 < amount <= 1_000_000_000):
        return None
    if category.strip() == "" or description.strip() == "":
        return None
    return {"id": int(id_text), "date": when, "amount": amount,
            "category": category, "description": description}


def load_expenses(path=DATA_FILE):
    """Missing file -> empty list. Bad lines are skipped and reported, never crash."""
    expenses, skipped = [], 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip() == "":
                    continue
                record = parse_line(line)
                if record is None:
                    skipped += 1
                else:
                    expenses.append(record)
    except FileNotFoundError:
        return []
    except OSError as err:
        print(f"Warning: could not read {path}: {err}")
        return []
    if skipped:
        print(f"Warning: skipped {skipped} unreadable line(s) in {path}.")
    return expenses


def save_expenses(expenses, path=DATA_FILE):
    try:
        with open(path, "w", encoding="utf-8") as f:
            for e in expenses:
                f.write(SEP.join([str(e["id"]), e["date"], f"{e['amount']:.2f}",
                                  e["category"], e["description"]]) + "\n")
        return True
    except OSError as err:
        print(f"Error: could not save data: {err}")
        return False


# ---------- Input validation ----------

def read_amount(prompt, allow_blank=False):
    while True:
        raw = input(prompt).strip()
        if raw == "" and allow_blank:
            return None
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            print("  Invalid: enter a number like 450 or 450.50.")
            continue
        # This form is False for NaN, inf, zero, negatives and absurd values.
        if not (0 < value <= 1_000_000_000):
            print("  Invalid: amount must be greater than 0 and realistic.")
            continue
        return round(value, 2)


def read_text(prompt, allow_blank=False, max_len=60):
    while True:
        raw = input(prompt).strip()
        if raw == "" and allow_blank:
            return None
        if raw == "":
            print("  Invalid: this cannot be empty.")
        elif len(raw) > max_len:
            print(f"  Invalid: max {max_len} characters.")
        elif SEP in raw:
            print(f"  Invalid: the '{SEP}' character is not allowed.")
        else:
            return raw


def read_date(prompt, allow_blank=False):
    while True:
        raw = input(prompt).strip()
        if raw == "" and allow_blank:
            return None
        if is_valid_date(raw):
            return raw
        print("  Invalid: use a real date as YYYY-MM-DD, e.g. 2026-12-18.")


def read_month(prompt):
    while True:
        raw = input(prompt).strip()
        if is_valid_month(raw):
            return raw
        print("  Invalid: use YYYY-MM, e.g. 2026-12.")


def read_int(prompt):
    raw = input(prompt).strip()
    if raw.isdigit():
        return int(raw)
    print("  Invalid: enter a whole number.")
    return None


# ---------- Core logic ----------

def next_id(expenses):
    highest = 0
    for e in expenses:
        if e["id"] > highest:
            highest = e["id"]
    return highest + 1


def find_by_id(expenses, expense_id):
    for e in expenses:
        if e["id"] == expense_id:
            return e
    return None


def total_spending(expenses):
    total = 0.0
    for e in expenses:
        total += e["amount"]
    return round(total, 2)


def spending_by_category(expenses):
    totals = {}
    for e in expenses:
        key = e["category"].lower()
        totals[key] = round(totals.get(key, 0) + e["amount"], 2)
    return totals


def extremes(expenses):
    if not expenses:
        return None, None
    highest = lowest = expenses[0]
    for e in expenses:
        if e["amount"] > highest["amount"]:
            highest = e
        if e["amount"] < lowest["amount"]:
            lowest = e
    return highest, lowest


def search(expenses, keyword):
    k = keyword.lower()
    return [e for e in expenses
            if k in e["description"].lower() or k in e["category"].lower()]


def filter_by_prefix(expenses, prefix):
    return [e for e in expenses if e["date"].startswith(prefix)]


def sort_expenses(rows):
    """Manual insertion sort by (date, id); no sorted()/key tricks needed to prove the logic."""
    result = list(rows)
    for i in range(1, len(result)):
        current = result[i]
        j = i - 1
        while j >= 0 and (result[j]["date"], result[j]["id"]) > (current["date"], current["id"]):
            result[j + 1] = result[j]
            j -= 1
        result[j + 1] = current
    return result


# ---------- Display ----------

def print_table(rows):
    if not rows:
        print("  (no expenses)")
        return
    print(f"  {'ID':<4} {'Date':<11} {'Amount':>11}  {'Category':<14} Description")
    print("  " + "-" * 62)
    for e in sort_expenses(rows):
        print(f"  {e['id']:<4} {e['date']:<11} {e['amount']:>11,.2f}  "
              f"{e['category']:<14} {e['description']}")


def print_category_totals(rows):
    totals = spending_by_category(rows)
    grand = total_spending(rows)
    for cat, amt in sorted(totals.items(), key=lambda kv: kv[1], reverse=True):
        print(f"  {cat:<14} {amt:>11,.2f}  ({amt / grand * 100:.1f}%)")


def print_summary(rows, label):
    print(f"\n--- Summary: {label} ---")
    if not rows:
        print("  No expenses in this period.")
        return
    print(f"  Count: {len(rows)}    Total: {total_spending(rows):,.2f}")
    print_category_totals(rows)
    hi, lo = extremes(rows)
    print(f"  Highest: {hi['amount']:,.2f} ({hi['description']})")
    print(f"  Lowest:  {lo['amount']:,.2f} ({lo['description']})")


# ---------- Menu actions ----------

def add_expense(expenses):
    amount = read_amount("Amount: ")
    category = read_text("Category (e.g. food, transport): ", max_len=20)
    description = read_text("Description: ")
    when = read_date("Date YYYY-MM-DD: ")
    expenses.append({"id": next_id(expenses), "date": when, "amount": amount,
                     "category": category.lower(), "description": description})
    if save_expenses(expenses):
        print("Expense added.")


def show_all(expenses):
    print_table(expenses)


def show_total(expenses):
    print(f"Total spending: {total_spending(expenses):,.2f}")


def show_categories(expenses):
    if not expenses:
        print("  (no expenses)")
        return
    print_category_totals(expenses)


def show_extremes(expenses):
    hi, lo = extremes(expenses)
    if hi is None:
        print("  (no expenses)")
        return
    print("Highest:")
    print_table([hi])
    print("Lowest:")
    print_table([lo])


def search_expenses(expenses):
    print_table(search(expenses, read_text("Search keyword: ")))


def delete_expense(expenses):
    expense_id = read_int("ID to delete: ")
    if expense_id is None:
        return
    target = find_by_id(expenses, expense_id)
    if target is None:
        print("  No expense with that ID.")
        return
    print_table([target])
    if input("Delete this? (y/n): ").strip().lower() == "y":
        expenses.remove(target)
        if save_expenses(expenses):
            print("Deleted.")
    else:
        print("Cancelled.")


def update_expense(expenses):
    expense_id = read_int("ID to update: ")
    if expense_id is None:
        return
    target = find_by_id(expenses, expense_id)
    if target is None:
        print("  No expense with that ID.")
        return
    print_table([target])
    print("Leave a field blank to keep its current value.")
    amount = read_amount("New amount: ", allow_blank=True)
    category = read_text("New category: ", allow_blank=True, max_len=20)
    description = read_text("New description: ", allow_blank=True)
    when = read_date("New date YYYY-MM-DD: ", allow_blank=True)
    if amount is not None:
        target["amount"] = amount
    if category is not None:
        target["category"] = category.lower()
    if description is not None:
        target["description"] = description
    if when is not None:
        target["date"] = when
    if save_expenses(expenses):
        print("Updated.")


def daily_summary(expenses):
    day = read_date("Date YYYY-MM-DD: ")
    print_summary(filter_by_prefix(expenses, day), day)


def monthly_summary(expenses):
    month = read_month("Month YYYY-MM: ")
    print_summary(filter_by_prefix(expenses, month), month)


MENU = [
    ("Add expense", add_expense),
    ("Show all expenses", show_all),
    ("Total spending", show_total),
    ("Spending by category", show_categories),
    ("Highest / lowest expense", show_extremes),
    ("Search expenses", search_expenses),
    ("Update expense", update_expense),
    ("Delete expense", delete_expense),
    ("Daily summary", daily_summary),
    ("Monthly summary", monthly_summary),
]


def main():
    expenses = load_expenses()
    while True:
        print("\n=== Expense Tracker ===")
        for i, (label, _) in enumerate(MENU, start=1):
            print(f"{i:>2}. {label}")
        print(" 0. Exit")
        try:
            choice = input("Choose: ").strip()
            if choice == "0":
                print("Goodbye.")
                break
            if choice.isdigit() and 1 <= int(choice) <= len(MENU):
                MENU[int(choice) - 1][1](expenses)
            else:
                print("  Invalid choice.")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting. Data is already saved.")
            break
        except Exception as err:
            print(f"Unexpected error: {err}")


if __name__ == "__main__":
    main()
