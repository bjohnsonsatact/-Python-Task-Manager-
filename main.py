# Task Manager: users log in and manage their own tasks, saved to a JSON file.

import json
import os
import hashlib
from datetime import datetime

# Keep the data file next to main.py so it is found from any folder (fix for PR-005)
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "task_data.json")

# Load saved data, or start empty if there's no file or it's broken
def load_data():
    if not os.path.exists(DATA_FILE):
        return {"users": {}, "tasks": {}}
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("data file is not a JSON object")
    except (json.JSONDecodeError, ValueError):
        # Keep the damaged file instead of overwriting it (fix for PR-003)
        os.replace(DATA_FILE, DATA_FILE + ".bak")
        print("Data file is corrupted. A backup was saved as task_data.json.bak. Starting fresh.")
        return {"users": {}, "tasks": {}}
    # Add any missing sections so the app does not crash (fix for PR-004)
    data.setdefault("users", {})
    data.setdefault("tasks", {})
    return data

# Write all data back to the file
def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# Store passwords as hashes, never as plain text
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ---------- Accounts ----------

# Make a new user with an empty task list
def create_account(data):
    username = input("Username: ").strip()
    if not username or username in data["users"]:
        print("Username is empty or already taken.")
        return None
    password = input("Password: ").strip()
    if len(password) < 4:
        print("Password must be at least 4 characters.")
        return None
    data["users"][username] = hash_password(password)
    data["tasks"][username] = []
    save_data(data)
    print("Account created.")
    return username

# Hash the typed password and compare it to the saved one
def login(data):
    username = input("Username: ").strip()
    password = input("Password: ").strip()
    if data["users"].get(username) != hash_password(password):
        print("Wrong username or password.")
        return None
    print("Welcome back,", username)
    return username

# ---------- Helpers ----------

# Print tasks: [X] = done, [ ] = not done
def show_tasks(tasks):
    if not tasks:
        print("No tasks found.")
        return
    for t in tasks:
        status = "[X]" if t["done"] else "[ ]"
        print(f"{status} {t['id']}. {t['title']} | Due: {t['due']} | Priority: {t['priority']}")
        if t["description"]:
            print("      " + t["description"])

# Get a priority; default to medium if invalid
def ask_priority():
    p = input("Priority (low/medium/high): ").strip().lower()
    if p not in ("low", "medium", "high"):
        print("Invalid priority, setting to medium.")
        p = "medium"
    return p

# Keep asking until the date is valid or blank
def ask_date():
    while True:
        d = input("Due date (MM/DD/YYYY, blank for none): ").strip()
        if d == "":
            return "none"
        try:
            datetime.strptime(d, "%m/%d/%Y")
            return d
        except ValueError:
            print("Invalid date format.")

# Find a task by the ID the user types
def find_task(tasks):
    try:
        task_id = int(input("Task ID: "))
    except ValueError:
        print("Invalid ID.")
        return None
    for t in tasks:
        if t["id"] == task_id:
            return t
    print("Task not found.")
    return None

# ---------- Task actions ----------

# Add a task; new ID = highest ID + 1
def add_task(tasks):
    title = input("Title: ").strip()
    if not title:
        print("Title can't be empty.")
        return
    new_id = max([t["id"] for t in tasks], default=0) + 1
    tasks.append({
        "id": new_id,
        "title": title,
        "description": input("Description: ").strip(),
        "due": ask_date(),
        "priority": ask_priority(),
        "done": False,
    })
    print("Task added.")

# Edit a task; pressing Enter keeps the old value
def edit_task(tasks):
    show_tasks(tasks)
    t = find_task(tasks)
    if not t:
        return
    print("Press Enter to keep the current value.")

    title = input(f"Title ({t['title']}): ").strip()
    if title:
        t["title"] = title

    desc = input(f"Description ({t['description']}): ").strip()
    if desc:
        t["description"] = desc

    due = input(f"Due date ({t['due']}): ").strip()
    if due:
        try:
            datetime.strptime(due, "%m/%d/%Y")
            t["due"] = due
        except ValueError:
            print("Invalid date, keeping the old one.")

    priority = input(f"Priority ({t['priority']}): ").strip().lower()
    if priority in ("low", "medium", "high"):
        t["priority"] = priority

    print("Task updated.")

# Delete a task after a y/n confirm
def delete_task(tasks):
    show_tasks(tasks)
    t = find_task(tasks)
    if t and input(f"Delete '{t['title']}'? (y/n): ").strip().lower() == "y":
        tasks.remove(t)
        print("Task deleted.")

# Mark a task done (shows only unfinished ones)
def complete_task(tasks):
    show_tasks([t for t in tasks if not t["done"]])
    t = find_task(tasks)
    if t:
        t["done"] = True
        print("Marked complete.")

# Search titles and descriptions (not case sensitive)
def search_tasks(tasks):
    word = input("Search for: ").strip().lower()
    results = [t for t in tasks if word in t["title"].lower() or word in t["description"].lower()]
    show_tasks(results)

# Show only tasks matching a priority or done/not done
def filter_tasks(tasks):
    choice = input("Filter by (1) priority or (2) status: ").strip()
    if choice == "1":
        p = ask_priority()
        show_tasks([t for t in tasks if t["priority"] == p])
    elif choice == "2":
        want_done = input("Show (1) incomplete or (2) complete: ").strip() == "2"
        show_tasks([t for t in tasks if t["done"] == want_done])
    else:
        print("Invalid choice.")

# ---------- Menus ----------

# Menu after login; each number runs a function from the dictionary
def task_menu(data, username):
    tasks = data["tasks"][username]  # only this user's tasks
    actions = {
        "1": show_tasks,
        "2": add_task,
        "3": edit_task,
        "4": delete_task,
        "5": complete_task,
        "6": search_tasks,
        "7": filter_tasks,
    }
    while True:
        print(f"\n--- {username}'s Tasks ---")
        print("1. View tasks\n2. Add task\n3. Edit task\n4. Delete task")
        print("5. Mark complete\n6. Search\n7. Filter\n8. Logout")
        choice = input("Choice: ").strip()

        if choice == "8":
            print("Logged out.")
            break
        elif choice in actions:
            actions[choice](tasks)
            save_data(data)  # save after every action
        else:
            print("Invalid option.")

# Start screen: login, create account, or exit
def main():
    data = load_data()
    while True:
        print("\n=== TASK MANAGER ===")
        print("1. Login\n2. Create account\n3. Exit")
        choice = input("Choice: ").strip()

        if choice == "1":
            user = login(data)
        elif choice == "2":
            user = create_account(data)
        elif choice == "3":
            print("Goodbye!")
            break
        else:
            print("Invalid option.")
            continue

        if user:  # only open the task menu if login/signup worked
            task_menu(data, user)

if __name__ == "__main__":
    main()