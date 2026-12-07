import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

# ============================================================
# SMART LIBRARY SYSTEM
# User Interface + Producer/Admin Interface
# GUI + B-Tree Search + SQLite Database + Recommendations
# ============================================================

# ---------------- DATABASE ----------------
conn = sqlite3.connect("smart_library.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS books (
    book_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    category TEXT NOT NULL,
    available INTEGER NOT NULL
)
""")

from book_data import BOOKS

cursor.executemany("""
INSERT OR IGNORE INTO books
(book_id, title, author, category, available)
VALUES (?, ?, ?, ?, ?)
""", BOOKS)
conn.commit()



# ---------------- ADVANCED DATA STRUCTURE: LINKED LIST ----------------
# A singly linked list is used to maintain a dynamic in-memory
# collection of library activity records.

class ActivityNode:
    def __init__(self, book_id, action):
        self.book_id = book_id
        self.action = action
        self.next = None


class ActivityLinkedList:
    def __init__(self):
        self.head = None

    def add(self, book_id, action):
        new_node = ActivityNode(book_id, action)

        if self.head is None:
            self.head = new_node
            return

        current = self.head
        while current.next:
            current = current.next

        current.next = new_node

    def get_all(self):
        records = []
        current = self.head

        while current:
            records.append((current.book_id, current.action))
            current = current.next

        return records


activity_list = ActivityLinkedList()

# ---------------- SIMPLE B-TREE PROTOTYPE ----------------
class BTreeNode:
    def __init__(self, leaf=True):
        self.leaf = leaf
        self.keys = []
        self.children = []


class BTree:
    def __init__(self, minimum_degree=2):
        self.t = minimum_degree
        self.root = BTreeNode()

    def search(self, node, key):
        i = 0

        while i < len(node.keys) and key > node.keys[i]:
            i += 1

        if i < len(node.keys) and key == node.keys[i]:
            return True

        if node.leaf:
            return False

        return self.search(node.children[i], key)

    def split_child(self, parent, index):
        t = self.t
        full = parent.children[index]
        new = BTreeNode(full.leaf)

        middle = full.keys[t - 1]
        new.keys = full.keys[t:]
        full.keys = full.keys[:t - 1]

        if not full.leaf:
            new.children = full.children[t:]
            full.children = full.children[:t]

        parent.children.insert(index + 1, new)
        parent.keys.insert(index, middle)

    def insert_non_full(self, node, key):
        i = len(node.keys) - 1

        if node.leaf:
            node.keys.append(0)

            while i >= 0 and key < node.keys[i]:
                node.keys[i + 1] = node.keys[i]
                i -= 1

            node.keys[i + 1] = key

        else:
            while i >= 0 and key < node.keys[i]:
                i -= 1

            i += 1

            if len(node.children[i].keys) == 2 * self.t - 1:
                self.split_child(node, i)

                if key > node.keys[i]:
                    i += 1

            self.insert_non_full(node.children[i], key)

    def insert(self, key):
        root = self.root

        if len(root.keys) == 2 * self.t - 1:
            new_root = BTreeNode(False)
            new_root.children.append(root)
            self.root = new_root

            self.split_child(new_root, 0)
            self.insert_non_full(new_root, key)

        else:
            self.insert_non_full(root, key)


# Build B-Tree index from current database
btree = BTree()

cursor.execute("SELECT book_id FROM books ORDER BY book_id")
for (book_id,) in cursor.fetchall():
    btree.insert(book_id)


# ---------------- COMMON FUNCTIONS ----------------
def get_status(value):
    return "Available" if value == 1 else "Issued"


def fetch_all_books():
    cursor.execute("""
        SELECT book_id, title, author, category, available
        FROM books
        ORDER BY book_id
    """)
    return cursor.fetchall()


def search_database(title="", author="", category="All",
                    availability="All"):
    query = """
        SELECT book_id, title, author, category, available
        FROM books
        WHERE 1=1
    """
    params = []

    if title:
        query += " AND title LIKE ?"
        params.append("%" + title + "%")

    if author:
        query += " AND author LIKE ?"
        params.append("%" + author + "%")

    if category != "All":
        query += " AND category = ?"
        params.append(category)

    if availability == "Available":
        query += " AND available = 1"
    elif availability == "Issued":
        query += " AND available = 0"

    query += " ORDER BY book_id"

    cursor.execute(query, params)
    return cursor.fetchall()


def close_database():
    try:
        conn.commit()
        conn.close()
    except sqlite3.Error:
        pass


# ============================================================
# USER INTERFACE
# ============================================================
class UserInterface:
    def __init__(self, parent, back_command):
        self.parent = parent
        self.back_command = back_command

        self.window = tk.Toplevel(parent)
        self.window.title("Smart Library System - User")
        self.window.geometry("1000x700")
        self.window.resizable(False, False)

        self.window.protocol("WM_DELETE_WINDOW", self.close_window)

        self.build_interface()
        self.search_books()

    def build_interface(self):
        title = tk.Label(
            self.window,
            text="SMART LIBRARY SYSTEM",
            font=("Arial", 22, "bold")
        )
        title.pack(pady=12)

        subtitle = tk.Label(
            self.window,
            text="USER INTERFACE  |  Search + B-Tree Search + Recommendations + Linked List",
            font=("Arial", 10)
        )
        subtitle.pack()

        algorithm_label = tk.Label(
            self.window,
            text="Algorithms: B-Tree Search + Linked List + Advanced Search",
            font=("Arial", 9, "bold")
        )
        algorithm_label.pack(pady=3)

        # Search frame
        search_frame = ttk.LabelFrame(
            self.window,
            text="Advanced Search"
        )
        search_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(search_frame, text="Title").grid(
            row=0, column=0, padx=5, pady=8
        )

        self.title_entry = ttk.Entry(search_frame, width=20)
        self.title_entry.grid(row=0, column=1, padx=5)

        ttk.Label(search_frame, text="Author").grid(
            row=0, column=2, padx=5
        )

        self.author_entry = ttk.Entry(search_frame, width=20)
        self.author_entry.grid(row=0, column=3, padx=5)

        ttk.Label(search_frame, text="Category").grid(
            row=0, column=4, padx=5
        )

        self.category_var = tk.StringVar(value="All")

        self.category_box = ttk.Combobox(
            search_frame,
            textvariable=self.category_var,
            values=[
                "All",
                "AI",
                "Programming",
                "Database",
                "Networking",
                "Operating Systems",
                "Computer Architecture",
                "Data Science",
                "Cloud Computing",
                "Distributed Systems",
                "Cyber Security",
                "Web Development",
                "Software Engineering",
                "Mathematics"
            ],
            state="readonly",
            width=17
        )
        self.category_box.grid(row=0, column=5, padx=5)

        ttk.Label(search_frame, text="Availability").grid(
            row=1, column=0, padx=5, pady=8
        )

        self.availability_var = tk.StringVar(value="All")

        self.availability_box = ttk.Combobox(
            search_frame,
            textvariable=self.availability_var,
            values=["All", "Available", "Issued"],
            state="readonly",
            width=17
        )
        self.availability_box.grid(row=1, column=1, padx=5)

        ttk.Button(
            search_frame,
            text="SEARCH",
            command=self.search_books
        ).grid(row=1, column=2, padx=5)

        ttk.Button(
            search_frame,
            text="RESET",
            command=self.reset_search
        ).grid(row=1, column=3, padx=5)

        ttk.Button(
            search_frame,
            text="RECOMMEND",
            command=self.recommend_books
        ).grid(row=1, column=4, padx=5)

        # B-Tree search
        id_frame = ttk.LabelFrame(
            self.window,
            text="Fast Book ID Search (B-Tree Prototype)"
        )
        id_frame.pack(fill="x", padx=20, pady=5)

        ttk.Label(
            id_frame,
            text="Book ID"
        ).pack(side="left", padx=10, pady=8)

        self.id_entry = ttk.Entry(id_frame, width=15)
        self.id_entry.pack(side="left")

        ttk.Button(
            id_frame,
            text="B-TREE SEARCH",
            command=self.search_by_id
        ).pack(side="left", padx=10)

        # Results
        self.result_label = ttk.Label(
            self.window,
            text="All books"
        )
        self.result_label.pack(pady=5)

        columns = ("ID", "Title", "Author", "Category", "Status")

        self.tree = ttk.Treeview(
            self.window,
            columns=columns,
            show="headings",
            height=15
        )

        for col in columns:
            self.tree.heading(col, text=col)

        self.tree.column("ID", width=70)
        self.tree.column("Title", width=240)
        self.tree.column("Author", width=200)
        self.tree.column("Category", width=160)
        self.tree.column("Status", width=120)

        self.tree.pack(padx=20, pady=5)

        # User actions
        action_frame = ttk.LabelFrame(
            self.window,
            text="User Actions"
        )
        action_frame.pack(fill="x", padx=20, pady=8)

        ttk.Button(
            action_frame,
            text="VIEW ALL BOOKS",
            command=self.show_all_books
        ).pack(side="left", padx=10, pady=8)

        ttk.Button(
            action_frame,
            text="RECOMMEND BOOKS",
            command=self.recommend_books
        ).pack(side="left", padx=10, pady=8)

        ttk.Button(
            action_frame,
            text="BACK TO MAIN MENU",
            command=self.close_window
        ).pack(side="right", padx=10, pady=8)

    def clear_results(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def display_books(self, rows):
        self.clear_results()

        for row in rows:
            book_id, title, author, category, available = row

            self.tree.insert(
                "",
                tk.END,
                values=(
                    book_id,
                    title,
                    author,
                    category,
                    get_status(available)
                )
            )

    def search_books(self):
        title = self.title_entry.get().strip()
        author = self.author_entry.get().strip()
        category = self.category_var.get()
        availability = self.availability_var.get()

        rows = search_database(
            title,
            author,
            category,
            availability
        )

        self.display_books(rows)
        self.result_label.config(
            text=f"{len(rows)} result(s) found"
        )

    def search_by_id(self):
        try:
            book_id = int(self.id_entry.get())
        except ValueError:
            messagebox.showerror(
                "Invalid ID",
                "Enter a valid numeric Book ID.",
                parent=self.window
            )
            return

        if not btree.search(btree.root, book_id):
            self.display_books([])
            self.result_label.config(
                text="Book ID not found in B-Tree index"
            )
            return

        cursor.execute("""
            SELECT book_id, title, author, category, available
            FROM books
            WHERE book_id = ?
        """, (book_id,))

        row = cursor.fetchone()

        if row:
            self.display_books([row])
            self.result_label.config(
                text="Found using B-Tree index + database"
            )
        else:
            self.display_books([])
            self.result_label.config(text="Book not found")

    def recommend_books(self):
        cursor.execute("""
            SELECT book_id, title, author, category, available
            FROM books
            WHERE available = 1
            ORDER BY
                CASE WHEN category = 'AI' THEN 0 ELSE 1 END,
                book_id
            LIMIT 5
        """)

        rows = cursor.fetchall()
        self.display_books(rows)
        self.result_label.config(text="Recommended books")

    def show_all_books(self):
        rows = fetch_all_books()
        self.display_books(rows)
        self.result_label.config(
            text=f"{len(rows)} book(s) in library"
        )

    def reset_search(self):
        self.title_entry.delete(0, tk.END)
        self.author_entry.delete(0, tk.END)
        self.category_var.set("All")
        self.availability_var.set("All")
        self.id_entry.delete(0, tk.END)

        self.search_books()

    def show_activity_log(self):
        records = activity_list.get_all()

        log_window = tk.Toplevel(self.window)
        log_window.title("Library Activity Log - Linked List")
        log_window.geometry("550x400")
        log_window.resizable(False, False)

        ttk.Label(
            log_window,
            text="LIBRARY ACTIVITY LOG",
            font=("Arial", 16, "bold")
        ).pack(pady=15)

        ttk.Label(
            log_window,
            text="Maintained using a Singly Linked List",
            font=("Arial", 9, "bold")
        ).pack(pady=3)

        columns = ("Book ID", "Action")
        log_tree = ttk.Treeview(
            log_window,
            columns=columns,
            show="headings",
            height=13
        )

        for col in columns:
            log_tree.heading(col, text=col)

        log_tree.column("Book ID", width=120)
        log_tree.column("Action", width=300)

        log_tree.pack(padx=20, pady=15)

        for book_id, action in records:
            log_tree.insert(
                "",
                tk.END,
                values=(book_id, action)
            )

        if not records:
            log_tree.insert(
                "",
                tk.END,
                values=("---", "No activity recorded yet")
            )

        ttk.Button(
            log_window,
            text="CLOSE",
            command=log_window.destroy
        ).pack(pady=10)

    def close_window(self):
        self.window.destroy()
        self.back_command()


# ============================================================
# ADMIN INTERFACE
# ============================================================
class AdminInterface:
    def __init__(self, parent, back_command):
        self.parent = parent
        self.back_command = back_command

        self.window = tk.Toplevel(parent)
        self.window.title("Smart Library System - Admin")
        self.window.geometry("1000x720")
        self.window.resizable(False, False)

        self.window.protocol("WM_DELETE_WINDOW", self.close_window)

        self.build_interface()
        self.search_books()

    def build_interface(self):
        title = tk.Label(
            self.window,
            text="SMART LIBRARY SYSTEM",
            font=("Arial", 22, "bold")
        )
        title.pack(pady=12)

        subtitle = tk.Label(
            self.window,
            text="ADMIN INTERFACE  |  Library Management + Advanced Data Structures",
            font=("Arial", 10)
        )
        subtitle.pack()

        algorithm_label = tk.Label(
            self.window,
            text="Algorithms: B-Tree Search + Linked List + Advanced Search",
            font=("Arial", 9, "bold")
        )
        algorithm_label.pack(pady=3)

        # Search frame
        search_frame = ttk.LabelFrame(
            self.window,
            text="Advanced Search"
        )
        search_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(search_frame, text="Title").grid(
            row=0, column=0, padx=5, pady=8
        )

        self.title_entry = ttk.Entry(search_frame, width=20)
        self.title_entry.grid(row=0, column=1, padx=5)

        ttk.Label(search_frame, text="Author").grid(
            row=0, column=2, padx=5
        )

        self.author_entry = ttk.Entry(search_frame, width=20)
        self.author_entry.grid(row=0, column=3, padx=5)

        ttk.Label(search_frame, text="Category").grid(
            row=0, column=4, padx=5
        )

        self.category_var = tk.StringVar(value="All")

        self.category_box = ttk.Combobox(
            search_frame,
            textvariable=self.category_var,
            values=[
                "All",
                "AI",
                "Programming",
                "Database",
                "Networking",
                "Operating Systems",
                "Computer Architecture",
                "Data Science",
                "Cloud Computing",
                "Distributed Systems",
                "Cyber Security",
                "Web Development",
                "Software Engineering",
                "Mathematics"
            ],
            state="readonly",
            width=17
        )
        self.category_box.grid(row=0, column=5, padx=5)

        ttk.Label(search_frame, text="Availability").grid(
            row=1, column=0, padx=5, pady=8
        )

        self.availability_var = tk.StringVar(value="All")

        self.availability_box = ttk.Combobox(
            search_frame,
            textvariable=self.availability_var,
            values=["All", "Available", "Issued"],
            state="readonly",
            width=17
        )
        self.availability_box.grid(row=1, column=1, padx=5)

        ttk.Button(
            search_frame,
            text="SEARCH",
            command=self.search_books
        ).grid(row=1, column=2, padx=5)

        ttk.Button(
            search_frame,
            text="RESET",
            command=self.reset_search
        ).grid(row=1, column=3, padx=5)

        # B-Tree ID search
        id_frame = ttk.LabelFrame(
            self.window,
            text="Fast Book ID Search (B-Tree Prototype)"
        )
        id_frame.pack(fill="x", padx=20, pady=5)

        ttk.Label(
            id_frame,
            text="Book ID"
        ).pack(side="left", padx=10, pady=8)

        self.id_entry = ttk.Entry(id_frame, width=15)
        self.id_entry.pack(side="left")

        ttk.Button(
            id_frame,
            text="B-TREE SEARCH",
            command=self.search_by_id
        ).pack(side="left", padx=10)

        # Results
        self.result_label = ttk.Label(
            self.window,
            text="All books"
        )
        self.result_label.pack(pady=5)

        columns = ("ID", "Title", "Author", "Category", "Status")

        self.tree = ttk.Treeview(
            self.window,
            columns=columns,
            show="headings",
            height=11
        )

        for col in columns:
            self.tree.heading(col, text=col)

        self.tree.column("ID", width=70)
        self.tree.column("Title", width=240)
        self.tree.column("Author", width=200)
        self.tree.column("Category", width=160)
        self.tree.column("Status", width=120)

        self.tree.pack(padx=20, pady=5)

        # Book management
        manage_frame = ttk.LabelFrame(
            self.window,
            text="Book Management"
        )
        manage_frame.pack(fill="x", padx=20, pady=8)

        ttk.Label(
            manage_frame,
            text="ID"
        ).grid(row=0, column=0, padx=4, pady=8)

        self.add_id_entry = ttk.Entry(
            manage_frame,
            width=10
        )
        self.add_id_entry.grid(row=0, column=1)

        ttk.Label(
            manage_frame,
            text="Title"
        ).grid(row=0, column=2, padx=4)

        self.add_title_entry = ttk.Entry(
            manage_frame,
            width=18
        )
        self.add_title_entry.grid(row=0, column=3)

        ttk.Label(
            manage_frame,
            text="Author"
        ).grid(row=0, column=4, padx=4)

        self.add_author_entry = ttk.Entry(
            manage_frame,
            width=18
        )
        self.add_author_entry.grid(row=0, column=5)

        ttk.Label(
            manage_frame,
            text="Category"
        ).grid(row=0, column=6, padx=4)

        self.add_category_entry = ttk.Entry(
            manage_frame,
            width=15
        )
        self.add_category_entry.grid(row=0, column=7)

        ttk.Button(
            manage_frame,
            text="ADD BOOK",
            command=self.add_book
        ).grid(row=0, column=8, padx=8)

        ttk.Label(
            manage_frame,
            text="Delete ID"
        ).grid(row=1, column=0, padx=4, pady=8)

        self.delete_id_entry = ttk.Entry(
            manage_frame,
            width=10
        )
        self.delete_id_entry.grid(row=1, column=1)

        ttk.Button(
            manage_frame,
            text="DELETE BOOK",
            command=self.delete_book
        ).grid(row=1, column=2, padx=8)

        ttk.Button(
            manage_frame,
            text="ISSUE SELECTED",
            command=self.issue_selected
        ).grid(row=1, column=4, padx=8)

        ttk.Button(
            manage_frame,
            text="RETURN SELECTED",
            command=self.return_selected
        ).grid(row=1, column=5, padx=8)

        ttk.Button(
            manage_frame,
            text="VIEW ALL",
            command=self.show_all_books
        ).grid(row=1, column=6, padx=8)

        ttk.Button(
            manage_frame,
            text="ACTIVITY LOG",
            command=self.show_activity_log
        ).grid(row=1, column=7, padx=8)

        ttk.Button(
            manage_frame,
            text="BACK TO MAIN MENU",
            command=self.close_window
        ).grid(row=1, column=8, padx=8)

    def clear_results(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def display_books(self, rows):
        self.clear_results()

        for row in rows:
            book_id, title, author, category, available = row

            self.tree.insert(
                "",
                tk.END,
                values=(
                    book_id,
                    title,
                    author,
                    category,
                    get_status(available)
                )
            )

    def search_books(self):
        title = self.title_entry.get().strip()
        author = self.author_entry.get().strip()
        category = self.category_var.get()
        availability = self.availability_var.get()

        rows = search_database(
            title,
            author,
            category,
            availability
        )

        self.display_books(rows)

        self.result_label.config(
            text=f"{len(rows)} result(s) found"
        )

    def search_by_id(self):
        try:
            book_id = int(self.id_entry.get())
        except ValueError:
            messagebox.showerror(
                "Invalid ID",
                "Enter a valid numeric Book ID.",
                parent=self.window
            )
            return

        if not btree.search(btree.root, book_id):
            self.display_books([])
            self.result_label.config(
                text="Book ID not found in B-Tree index"
            )
            return

        cursor.execute("""
            SELECT book_id, title, author, category, available
            FROM books
            WHERE book_id = ?
        """, (book_id,))

        row = cursor.fetchone()

        if row:
            self.display_books([row])
            self.result_label.config(
                text="Found using B-Tree index + database"
            )
        else:
            self.display_books([])
            self.result_label.config(text="Book not found")

    def add_book(self):
        try:
            book_id = int(self.add_id_entry.get())
        except ValueError:
            messagebox.showerror(
                "Error",
                "Book ID must be a number.",
                parent=self.window
            )
            return

        title = self.add_title_entry.get().strip()
        author = self.add_author_entry.get().strip()
        category = self.add_category_entry.get().strip()

        if not title or not author or not category:
            messagebox.showwarning(
                "Missing Data",
                "Fill all book details.",
                parent=self.window
            )
            return

        try:
            cursor.execute("""
                INSERT INTO books
                (book_id, title, author, category, available)
                VALUES (?, ?, ?, ?, 1)
            """, (book_id, title, author, category))

            conn.commit()

            btree.insert(book_id)
            activity_list.add(book_id, "BOOK ADDED")

            messagebox.showinfo(
                "Success",
                "Book added successfully.",
                parent=self.window
            )

            self.add_id_entry.delete(0, tk.END)
            self.add_title_entry.delete(0, tk.END)
            self.add_author_entry.delete(0, tk.END)
            self.add_category_entry.delete(0, tk.END)

            self.search_books()

        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Error",
                "Book ID already exists.",
                parent=self.window
            )

    def delete_book(self):
        try:
            book_id = int(self.delete_id_entry.get())
        except ValueError:
            messagebox.showerror(
                "Error",
                "Enter a valid Book ID.",
                parent=self.window
            )
            return

        cursor.execute(
            "SELECT title FROM books WHERE book_id = ?",
            (book_id,)
        )
        existing = cursor.fetchone()

        if not existing:
            messagebox.showwarning(
                "Not Found",
                "Book ID does not exist.",
                parent=self.window
            )
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Delete book '{existing[0]}'?",
            parent=self.window
        )

        if not confirm:
            return

        cursor.execute(
            "DELETE FROM books WHERE book_id = ?",
            (book_id,)
        )
        conn.commit()

        self.delete_id_entry.delete(0, tk.END)
        activity_list.add(book_id, "BOOK DELETED")

        messagebox.showinfo(
            "Deleted",
            "Book deleted successfully.",
            parent=self.window
        )

        self.search_books()

    def get_selected_book_id(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "No Selection",
                "Select a book from the table first.",
                parent=self.window
            )
            return None

        values = self.tree.item(selected[0], "values")

        if not values:
            return None

        return int(values[0])

    def issue_selected(self):
        book_id = self.get_selected_book_id()

        if book_id is None:
            return

        cursor.execute(
            "SELECT available FROM books WHERE book_id = ?",
            (book_id,)
        )
        row = cursor.fetchone()

        if row is None:
            return

        if row[0] == 0:
            messagebox.showwarning(
                "Already Issued",
                "This book is already issued.",
                parent=self.window
            )
            return

        cursor.execute(
            "UPDATE books SET available = 0 WHERE book_id = ?",
            (book_id,)
        )
        conn.commit()
        activity_list.add(book_id, "BOOK ISSUED")

        messagebox.showinfo(
            "Book Issued",
            "Book status changed to Issued.",
            parent=self.window
        )

        self.search_books()

    def return_selected(self):
        book_id = self.get_selected_book_id()

        if book_id is None:
            return

        cursor.execute(
            "SELECT available FROM books WHERE book_id = ?",
            (book_id,)
        )
        row = cursor.fetchone()

        if row is None:
            return

        if row[0] == 1:
            messagebox.showwarning(
                "Already Available",
                "This book is already available.",
                parent=self.window
            )
            return

        cursor.execute(
            "UPDATE books SET available = 1 WHERE book_id = ?",
            (book_id,)
        )
        conn.commit()
        activity_list.add(book_id, "BOOK RETURNED")

        messagebox.showinfo(
            "Book Returned",
            "Book status changed to Available.",
            parent=self.window
        )

        self.search_books()

    def show_all_books(self):
        rows = fetch_all_books()
        self.display_books(rows)
        self.result_label.config(
            text=f"{len(rows)} book(s) in library"
        )

    def reset_search(self):
        self.title_entry.delete(0, tk.END)
        self.author_entry.delete(0, tk.END)
        self.category_var.set("All")
        self.availability_var.set("All")
        self.id_entry.delete(0, tk.END)

        self.search_books()

    def close_window(self):
        self.window.destroy()
        self.back_command()


# ============================================================
# LOGIN SYSTEM
# ============================================================
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

USER_USERNAME = "user"
USER_PASSWORD = "user123"


class LoginWindow:
    def __init__(self, parent, role, success_command, back_command):
        self.parent = parent
        self.role = role
        self.success_command = success_command
        self.back_command = back_command

        self.window = tk.Toplevel(parent)
        self.window.title(f"Smart Library System - {role} Login")
        self.window.geometry("500x430")
        self.window.resizable(False, False)

        self.window.protocol("WM_DELETE_WINDOW", self.close_window)

        self.build_interface()

    def build_interface(self):
        title = tk.Label(
            self.window,
            text="SMART LIBRARY SYSTEM",
            font=("Arial", 22, "bold")
        )
        title.pack(pady=30)

        role_label = tk.Label(
            self.window,
            text=f"{self.role.upper()} LOGIN",
            font=("Arial", 16, "bold")
        )
        role_label.pack(pady=5)

        login_frame = ttk.LabelFrame(
            self.window,
            text="Enter Login Details"
        )
        login_frame.pack(
            padx=70,
            pady=25,
            fill="x"
        )

        ttk.Label(
            login_frame,
            text="Username"
        ).grid(row=0, column=0, padx=10, pady=15)

        self.username_entry = ttk.Entry(
            login_frame,
            width=25
        )
        self.username_entry.grid(row=0, column=1, padx=10, pady=15)

        ttk.Label(
            login_frame,
            text="Password"
        ).grid(row=1, column=0, padx=10, pady=15)

        self.password_entry = ttk.Entry(
            login_frame,
            width=25,
            show="*"
        )
        self.password_entry.grid(row=1, column=1, padx=10, pady=15)

        ttk.Button(
            login_frame,
            text="LOGIN",
            command=self.login
        ).grid(
            row=2,
            column=0,
            columnspan=2,
            pady=15,
            ipadx=40
        )

        ttk.Button(
            self.window,
            text="BACK",
            command=self.close_window
        ).pack(pady=10)

        self.username_entry.focus_set()

        self.password_entry.bind(
            "<Return>",
            lambda event: self.login()
        )

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if self.role == "Admin":
            valid_username = ADMIN_USERNAME
            valid_password = ADMIN_PASSWORD
        else:
            valid_username = USER_USERNAME
            valid_password = USER_PASSWORD

        if username == valid_username and password == valid_password:
            messagebox.showinfo(
                "Login Successful",
                f"Welcome, {self.role}!",
                parent=self.window
            )

            self.window.destroy()
            self.success_command()

        else:
            messagebox.showerror(
                "Login Failed",
                "Invalid username or password.",
                parent=self.window
            )

            self.password_entry.delete(0, tk.END)
            self.password_entry.focus_set()

    def close_window(self):
        self.window.destroy()
        self.back_command()


# ============================================================
# MAIN MENU
# ============================================================
class SmartLibrarySystem:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Smart Library System")
        self.root.geometry("700x560")
        self.root.resizable(False, False)

        self.user_window = None
        self.admin_window = None

        self.build_main_menu()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application
        )

    def build_main_menu(self):
        title = tk.Label(
            self.root,
            text="SMART LIBRARY SYSTEM",
            font=("Arial", 26, "bold")
        )
        title.pack(pady=35)

        subtitle = tk.Label(
            self.root,
            text="Advanced Data Structures + SQLite Database",
            font=("Arial", 11)
        )
        subtitle.pack(pady=5)

        algorithm_label = tk.Label(
            self.root,
            text="B-Tree Search  |  Linked List  |  Advanced Search",
            font=("Arial", 10, "bold")
        )
        algorithm_label.pack(pady=5)

        menu_frame = ttk.LabelFrame(
            self.root,
            text="Select Login"
        )
        menu_frame.pack(
            padx=120,
            pady=25,
            fill="x"
        )

        ttk.Button(
            menu_frame,
            text="USER LOGIN",
            command=self.open_user_login
        ).pack(
            fill="x",
            padx=50,
            pady=12,
            ipady=8
        )

        ttk.Button(
            menu_frame,
            text="ADMIN LOGIN",
            command=self.open_admin_login
        ).pack(
            fill="x",
            padx=50,
            pady=12,
            ipady=8
        )

        ttk.Button(
            menu_frame,
            text="EXIT",
            command=self.close_application
        ).pack(
            fill="x",
            padx=50,
            pady=12,
            ipady=8
        )

        footer = tk.Label(
            self.root,
            text="Smart Library Management System",
            font=("Arial", 9)
        )
        footer.pack(pady=20)

    def hide_main_menu(self):
        self.root.withdraw()

    def show_main_menu(self):
        self.root.deiconify()

    def open_user_login(self):
        self.hide_main_menu()

        LoginWindow(
            self.root,
            "User",
            self.open_user_interface,
            self.show_main_menu
        )

    def open_admin_login(self):
        self.hide_main_menu()

        LoginWindow(
            self.root,
            "Admin",
            self.open_admin_interface,
            self.show_main_menu
        )

    def open_user_interface(self):
        self.user_window = UserInterface(
            self.root,
            self.show_main_menu
        )

    def open_admin_interface(self):
        self.admin_window = AdminInterface(
            self.root,
            self.show_main_menu
        )

    def close_application(self):
        close_database()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


# ---------------- START APPLICATION ----------------
if __name__ == "__main__":
    app = SmartLibrarySystem()
    app.run()
