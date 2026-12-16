# web prototype: puts a simple interface on top of users.py, matching.py,
# priority.py and wallet.py (through main.py)
# run with:  streamlit run app.py
#
# everyone who opens the same link shares the same students and the same wallet,
# because Python loads users.py and main.py once and every visitor uses that copy.
# data is kept in memory only, so it is lost when the app restarts.
import threading

import streamlit as st

import main
import matching
import users

COST = 10  # credits paid for each service in an exchange, same as wallet.reserve's default

CATEGORIES = ["python", "maths", "statistics", "excel", "cv review", "interview prep",
              "finance referral", "marketing", "design", "spanish", "french"]

DEMO_STUDENTS = [
    ("Ana", "ana@student.ie.edu", ["python"], ["cv review"]),
    ("Ben", "ben@student.ie.edu", ["cv review"], ["python"]),
    ("Carla", "carla@student.ie.edu", ["spanish"], ["python"]),
    ("Dan", "dan@student.ie.edu", ["cv review"], ["spanish"]),
]


# one shared record of proposed exchanges, kept for all visitors
# exchanges: exchange ID -> {"match": [student IDs], "transactions": [...], "confirmed": set()}
@st.cache_resource
def shared_state():
    return {"exchanges": {}, "lock": threading.Lock()}


state = shared_state()
exchanges = state["exchanges"]
lock = state["lock"]  # stops two visitors changing the data at the same moment


def name_of(student_id):
    return users.profiles[student_id]["name"]


# an exchange is finished when none of its transactions is still reserved
def status_of(exchange):
    statuses = [main.wallet.transactions[t]["status"] for t in exchange["transactions"]]
    if "reserved" in statuses:
        return "waiting for confirmation"
    if "refunded" in statuses:
        return "cancelled"
    return "completed"


# reserves the credits for every service in the match: each student pays the one who helps them
def propose(match):
    with lock:
        for exchange in exchanges.values():
            if exchange["match"] == match and status_of(exchange) == "waiting for confirmation":
                raise ValueError("This exchange has already been proposed.")
        # check every payer first, so a failed proposal never leaves credits half reserved
        for student_id in match:
            if main.wallet.balance(student_id) < COST:
                raise ValueError(f"{name_of(student_id)} does not have enough credits.")
        exchange_id = f"E{len(exchanges) + 1}"
        transactions = []
        for i in range(len(match)):
            giver = match[i]
            receiver = match[(i + 1) % len(match)]
            transaction_id = f"{exchange_id}-{i + 1}"
            main.wallet.reserve(transaction_id, receiver, giver)
            transactions.append(transaction_id)
        exchanges[exchange_id] = {"match": match, "transactions": transactions, "confirmed": set()}
    return exchange_id


# a student confirms every service they take part in, as payer or as provider
# the wallet transfers the credits once both sides of a service have confirmed
def confirm(exchange_id, student_id):
    with lock:
        exchange = exchanges[exchange_id]
        for transaction_id in exchange["transactions"]:
            t = main.wallet.transactions[transaction_id]
            if t["status"] == "reserved" and student_id in (t["payer"], t["provider"]):
                main.wallet.confirm(transaction_id, student_id)
        exchange["confirmed"].add(student_id)


# gives the reserved credits back to the payers
def cancel(exchange_id):
    with lock:
        for transaction_id in exchanges[exchange_id]["transactions"]:
            if main.wallet.transactions[transaction_id]["status"] == "reserved":
                main.wallet.refund(transaction_id)


def load_demo_students():
    with lock:
        for name, email, offers, needs in DEMO_STUDENTS:
            if email not in users.ids_by_email:
                main.sign_up(name, email, list(offers), list(needs))


# ---------- page: sign up or log in ----------
def welcome_page():
    st.title("swap.")
    st.write("Trade what you can offer for what you need. No money, only credits.")
    sign_up_tab, log_in_tab = st.tabs(["Sign up", "Log in"])

    with sign_up_tab:
        with st.form("sign_up"):
            name = st.text_input("Name")
            email = st.text_input("University email", placeholder="you@student.ie.edu")
            offers = st.multiselect("What can you offer?", CATEGORIES)
            needs = st.multiselect("What do you need?", CATEGORIES)
            if st.form_submit_button("Create my account"):
                try:
                    if not name.strip():
                        raise ValueError("Please enter your name.")
                    with lock:
                        student_id = main.sign_up(name.strip(), email.strip().lower(), offers, needs)
                    st.session_state["student_id"] = student_id
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

    with log_in_tab:
        with st.form("log_in"):
            email = st.text_input("University email", placeholder="you@student.ie.edu")
            if st.form_submit_button("Log in"):
                student_id = users.ids_by_email.get(email.strip().lower())
                if student_id is None:
                    st.error("No account with this email. Sign up first.")
                else:
                    st.session_state["student_id"] = student_id
                    st.rerun()

    st.divider()
    st.caption(f"{len(users.profiles)} students registered so far.")
    if st.button("Add 4 example students (Ana, Ben, Carla, Dan)"):
        load_demo_students()
        st.rerun()


# ---------- page: the app once logged in ----------
# refreshes every 5 seconds, so changes made by other students appear without reloading
@st.fragment(run_every=5)
def home_page(me):
    profile = users.profiles[me]
    st.title(f"Hi {profile['name']}")
    if "notice" in st.session_state:
        st.success(st.session_state.pop("notice"))
    balance_box, reserved_box, id_box = st.columns(3)
    balance_box.metric("Credits available", main.wallet.balance(me))
    reserved_box.metric("Credits reserved", main.wallet.reserved_balance(me))
    id_box.metric("Student ID", me)
    st.caption(f"You offer: {', '.join(profile['offers'])}  |  "
               f"You need: {', '.join(profile['needs']) or 'nothing yet'}")

    matches_tab, exchanges_tab, wallet_tab, community_tab = st.tabs(
        ["My matches", "My exchanges", "Wallet", "Community"])

    with matches_tab:
        ranked = main.matches_for(me)  # matching.py finds them, priority.py ranks them
        if not ranked:
            st.info("No matches yet. They appear here as soon as other students sign up "
                    "with something you need.")
        for number, match in enumerate(ranked, start=1):
            kind = "Direct swap" if len(match) == 2 else f"{len(match)}-way exchange"
            with st.container(border=True):
                st.subheader(f"Option {number}: {kind}")
                for line in matching.describe_match(users.profiles, match):
                    st.write("- " + line)
                st.caption(f"Each student pays {COST} credits for the help they receive "
                           f"and earns {COST} for the help they give.")
                if st.button("Propose this exchange", key="propose-" + "-".join(match)):
                    try:
                        exchange_id = propose(match)
                        # saved so the message is still shown after the page refreshes
                        st.session_state["notice"] = (f"Exchange {exchange_id} proposed. Credits are "
                                                      "reserved until everyone confirms. "
                                                      "See My exchanges.")
                        st.rerun()
                    except ValueError as error:
                        st.error(str(error))

    with exchanges_tab:
        mine = {eid: e for eid, e in exchanges.items() if me in e["match"]}
        if not mine:
            st.info("You have no exchanges yet. Propose one from My matches.")
        for exchange_id, exchange in reversed(list(mine.items())):
            status = status_of(exchange)
            with st.container(border=True):
                st.subheader(f"{exchange_id}: {status}")
                for line in matching.describe_match(users.profiles, exchange["match"]):
                    st.write("- " + line)
                confirmed = [name_of(s) for s in exchange["match"] if s in exchange["confirmed"]]
                st.caption("Confirmed by: " + (", ".join(confirmed) or "nobody yet"))
                if status == "waiting for confirmation":
                    confirm_box, cancel_box = st.columns(2)
                    if me not in exchange["confirmed"]:
                        if confirm_box.button("Confirm the help happened", key="confirm-" + exchange_id):
                            try:
                                confirm(exchange_id, me)
                                st.rerun()
                            except ValueError as error:
                                st.error(str(error))
                    if cancel_box.button("Cancel and refund", key="cancel-" + exchange_id):
                        cancel(exchange_id)
                        st.rerun()

    with wallet_tab:
        st.write("Every change to your credits, oldest first.")
        st.dataframe(
            [{"What happened": entry["description"], "Change": entry["amount"],
              "Balance after": entry["balance"]} for entry in main.wallet.get_history(me)],
            hide_index=True, width="stretch")

    with community_tab:
        st.write(f"{len(users.profiles)} students are registered.")
        st.dataframe(
            [{"Student": p["name"], "Offers": ", ".join(p["offers"]),
              "Needs": ", ".join(p["needs"])} for p in users.profiles.values()],
            hide_index=True, width="stretch")


# ---------- start ----------
st.set_page_config(page_title="swap.", page_icon="🔁")
me = st.session_state.get("student_id")
# if the app restarted, the saved student no longer exists, so go back to the welcome page
if me is not None and me not in users.profiles:
    me = None
    del st.session_state["student_id"]

if me is None:
    welcome_page()
else:
    with st.sidebar:
        st.write(f"Logged in as **{name_of(me)}**")
        if st.button("Log out"):
            del st.session_state["student_id"]
            st.rerun()
        if st.button("Add 4 example students"):
            load_demo_students()
            st.rerun()
    home_page(me)
