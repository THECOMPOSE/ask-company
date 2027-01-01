import argparse,getpass
from ixad import accounts
p=argparse.ArgumentParser(description="Manage ASK family accounts")
p.add_argument("action",choices=["create","reset","list","bot-token"])
p.add_argument("username",nargs="?")
p.add_argument("--owner",action="store_true",help="Create an owner account (CLI only)")
a=p.parse_args()
try:
    if a.action=="list":
        print("\n".join(accounts.list_users()))
    elif a.action=="bot-token":
        if not a.username:p.error("Username required")
        print(accounts.issue_bot_token(a.username))
    else:
        if not a.username:p.error("Username required")
        password=getpass.getpass("Password (12+ characters): ")
        if password!=getpass.getpass("Confirm: "):raise ValueError("Passwords do not match.")
        if a.action=="create":accounts.create(a.username,password,"owner" if a.owner else "member")
        else:accounts.reset_password(a.username,password)
        print("Account saved.")
except ValueError as e:raise SystemExit(str(e))
