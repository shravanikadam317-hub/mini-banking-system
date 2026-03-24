import sqlite3
import hashlib
import datetime
from getpass import getpass

# ---------------- DATABASE SETUP ---------------- #
conn = sqlite3.connect("ultimate_bank.db")
cursor = conn.cursor()

# USERS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT,
    attempts INTEGER DEFAULT 0,
    locked INTEGER DEFAULT 0
)
""")

# ACCOUNTS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS accounts (
    acc_no TEXT PRIMARY KEY,
    username TEXT,
    name TEXT,
    balance REAL,
    FOREIGN KEY(username) REFERENCES users(username)
)
""")

# TRANSACTIONS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    acc_no TEXT,
    detail TEXT
)
""")
conn.commit()

# ---------------- HELPERS ---------------- #
def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()

def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def line():
    print("="*60)

# ---------------- BANKING SYSTEM ---------------- #
class UltimateBank:

    # ---------- USER REGISTRATION ---------- #
    def register(self):
        line()
        print("USER REGISTRATION")
        line()
        username = input("Enter Username: ")
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        if cursor.fetchone():
            print("Username already exists!")
            return
        password = hash_password(getpass("Create Password: "))
        cursor.execute("INSERT INTO users(username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        print("Registration Successful!")

    # ---------- USER LOGIN ---------- #
    def login(self):
        line()
        print("USER LOGIN")
        line()
        username = input("Username: ")
        password = hash_password(getpass("Password: "))
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cursor.fetchone()
        if not user:
            print("User not found!")
            return None
        if user[3] == 1:
            print("Account locked due to multiple failed attempts!")
            return None
        if password == user[1]:
            cursor.execute("UPDATE users SET attempts=0 WHERE username=?", (username,))
            conn.commit()
            print(f"Welcome {username}!")
            return username
        else:
            attempts = user[2] + 1
            if attempts >= 3:
                cursor.execute("UPDATE users SET locked=1 WHERE username=?", (username,))
                print("Account locked after 3 failed attempts!")
            else:
                cursor.execute("UPDATE users SET attempts=? WHERE username=?", (attempts, username))
                print(f"Wrong password! Attempts left: {3 - attempts}")
            conn.commit()
            return None

    # ---------- CREATE BANK ACCOUNT ---------- #
    def create_account(self, username):
        acc_no = input("Enter New Account Number: ")
        cursor.execute("SELECT * FROM accounts WHERE acc_no=?", (acc_no,))
        if cursor.fetchone():
            print("Account already exists!")
            return
        name = input("Account Holder Name: ")
        try:
            balance = float(input("Initial Deposit: "))
        except:
            print("Invalid amount!")
            return
        cursor.execute("INSERT INTO accounts(acc_no, username, name, balance) VALUES (?, ?, ?, ?)",
                       (acc_no, username, name, balance))
        cursor.execute("INSERT INTO transactions(acc_no, detail) VALUES (?, ?)",
                       (acc_no, f"{now()} - Account created with ₹{balance}"))
        conn.commit()
        print("Bank account created successfully!")

    # ---------- DEPOSIT ---------- #
    def deposit(self, username):
        acc_no = input("Account No: ")
        cursor.execute("SELECT balance FROM accounts WHERE acc_no=? AND username=?", (acc_no, username))
        row = cursor.fetchone()
        if not row:
            print("Account not found!")
            return
        try:
            amt = float(input("Deposit Amount: ₹"))
        except:
            print("Invalid amount!")
            return
        new_bal = row[0] + amt
        cursor.execute("UPDATE accounts SET balance=? WHERE acc_no=?", (new_bal, acc_no))
        cursor.execute("INSERT INTO transactions(acc_no, detail) VALUES (?, ?)",
                       (acc_no, f"{now()} - Deposited ₹{amt}"))
        conn.commit()
        print("Deposit successful!")

    # ---------- WITHDRAW ---------- #
    def withdraw(self, username):
        acc_no = input("Account No: ")
        cursor.execute("SELECT balance FROM accounts WHERE acc_no=? AND username=?", (acc_no, username))
        row = cursor.fetchone()
        if not row:
            print("Account not found!")
            return
        try:
            amt = float(input("Withdraw Amount: ₹"))
        except:
            print("Invalid amount!")
            return
        if amt > row[0]:
            print("Insufficient balance!")
            return
        if row[0] - amt < 500:
            print("Minimum balance of ₹500 required!")
            return
        new_bal = row[0] - amt
        cursor.execute("UPDATE accounts SET balance=? WHERE acc_no=?", (new_bal, acc_no))
        cursor.execute("INSERT INTO transactions(acc_no, detail) VALUES (?, ?)",
                       (acc_no, f"{now()} - Withdrawn ₹{amt}"))
        conn.commit()
        print("Withdrawal successful!")

    # ---------- TRANSFER ---------- #
    def transfer(self, username):
        from_acc = input("Your Account No: ")
        to_acc = input("Recipient Account No: ")
        try:
            amt = float(input("Amount: ₹"))
        except:
            print("Invalid amount!")
            return
        cursor.execute("SELECT balance FROM accounts WHERE acc_no=? AND username=?", (from_acc, username))
        from_row = cursor.fetchone()
        cursor.execute("SELECT balance FROM accounts WHERE acc_no=?", (to_acc,))
        to_row = cursor.fetchone()
        if not from_row:
            print("Your account not found!")
            return
        if not to_row:
            print("Recipient account not found!")
            return
        if amt > from_row[0]:
            print("Insufficient balance!")
            return
        cursor.execute("UPDATE accounts SET balance=? WHERE acc_no=?", (from_row[0]-amt, from_acc))
        cursor.execute("UPDATE accounts SET balance=? WHERE acc_no=?", (to_row[0]+amt, to_acc))
        cursor.execute("INSERT INTO transactions(acc_no, detail) VALUES (?, ?)",
                       (from_acc, f"{now()} - Transferred ₹{amt} to {to_acc}"))
        cursor.execute("INSERT INTO transactions(acc_no, detail) VALUES (?, ?)",
                       (to_acc, f"{now()} - Received ₹{amt} from {from_acc}"))
        conn.commit()
        print("Transfer successful!")

    # ---------- BALANCE ---------- #
    def balance(self, username):
        acc_no = input("Account No: ")
        cursor.execute("SELECT balance FROM accounts WHERE acc_no=? AND username=?", (acc_no, username))
        row = cursor.fetchone()
        if row:
            print(f"Balance: ₹{row[0]}")
        else:
            print("Account not found!")

    # ---------- TRANSACTION HISTORY ---------- #
    def history(self, username):
        acc_no = input("Account No: ")
        cursor.execute("SELECT * FROM accounts WHERE acc_no=? AND username=?", (acc_no, username))
        if not cursor.fetchone():
            print("Account not found!")
            return
        cursor.execute("SELECT detail FROM transactions WHERE acc_no=?", (acc_no,))
        line()
        print("TRANSACTION HISTORY")
        line()
        for row in cursor.fetchall():
            print("-", row[0])

    # ---------- INTEREST ---------- #
    def add_interest(self, username):
        acc_no = input("Account No: ")
        cursor.execute("SELECT balance FROM accounts WHERE acc_no=? AND username=?", (acc_no, username))
        row = cursor.fetchone()
        if not row:
            print("Account not found!")
            return
        interest = row[0] * 0.05
        new_bal = row[0] + interest
        cursor.execute("UPDATE accounts SET balance=? WHERE acc_no=?", (new_bal, acc_no))
        cursor.execute("INSERT INTO transactions(acc_no, detail) VALUES (?, ?)",
                       (acc_no, f"{now()} - Interest added ₹{interest}"))
        conn.commit()
        print(f"Interest ₹{interest} added! New Balance: ₹{new_bal}")

    # ---------- ADMIN PANEL ---------- #
    def admin_panel(self):
        print("ADMIN LOGIN")
        admin_pwd = getpass("Enter Admin Password: ")
        if admin_pwd != "admin123":
            print("Wrong password!")
            return
        while True:
            line()
            print("1.View Users  2.View Accounts  3.View Transactions  4.Exit")
            choice = input("Choice: ")
            if choice == "1":
                cursor.execute("SELECT username, locked FROM users")
                for u in cursor.fetchall():
                    print(u)
            elif choice == "2":
                cursor.execute("SELECT * FROM accounts")
                for a in cursor.fetchall():
                    print(a)
            elif choice == "3":
                cursor.execute("SELECT * FROM transactions")
                for t in cursor.fetchall():
                    print(t)
            elif choice == "4":
                break
            else:
                print("Invalid choice!")

    # ---------- MAIN MENU ---------- #
    def main_menu(self):
        while True:
            line()
            print("NEXT LEVEL ADVANCED MINI BANKING SYSTEM")
            line()
            print("1.Register  2.Login  3.Admin Panel  4.Exit")
            choice = input("Choice: ")
            if choice == "1":
                self.register()
            elif choice == "2":
                username = self.login()
                if username:
                    self.user_menu(username)
            elif choice == "3":
                self.admin_panel()
            elif choice == "4":
                print("Thank you for using the system!")
                break
            else:
                print("Invalid choice!")

# ---------------- RUN ---------------- #
if __name__ == "__main__":
    bank = UltimateBank()
    bank.main_menu()