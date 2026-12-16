# web prototype: an app-style interface on top of users.py, matching.py,
# priority.py and wallet.py (through main.py)
# pages: Feed, Matches, Add, Wallet, Profile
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

PAGES = ["🏠 Feed", "🔁 Matches", "➕ Add", "💳 Wallet", "👤 Profile"]

DEMO_STUDENTS = [
    ("Ana", "ana@student.ie.edu", ["python"], ["cv review"]),
    ("Ben", "ben@student.ie.edu", ["cv review"], ["python"]),
    ("Carla", "carla@student.ie.edu", ["spanish"], ["python"]),
    ("Dan", "dan@student.ie.edu", ["cv review"], ["spanish"]),
]


# one shared record for all visitors
# exchanges:     exchange ID -> {"match": [student IDs], "transactions": [...], "confirmed": set()}
# opportunities: opportunity ID -> {"title", "category", "details", "poster"}
@st.cache_resource
def shared_state():
    return {"exchanges": {}, "opportunities": {}, "lock": threading.Lock()}


state = shared_state()
exchanges = state["exchanges"]
opportunities = state["opportunities"]
lock = state["lock"]  # stops two visitors changing the data at the same moment


def name_of(student_id):
    return users.profiles[student_id]["name"]


# ---------- actions: each one calls the group's own modules ----------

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


# posts an opportunity; wallet.verify_opportunity gives the poster 2 credits
# in a real app a moderator would verify it first, here it is verified straight away
def post_opportunity(student_id, title, category, details):
    with lock:
        opportunity_id = f"O{len(opportunities) + 1}"
        main.wallet.verify_opportunity(opportunity_id, student_id)
        opportunities[opportunity_id] = {"title": title, "category": category,
                                         "details": details, "poster": student_id}
    return opportunity_id


def add_need(student_id, category):
    with lock:
        if category in users.profiles[student_id]["needs"]:
            return "You already listed this need"
        users.profiles[student_id]["needs"].append(category)
    return "Need added"


def load_demo_students():
    with lock:
        for name, email, offers, needs in DEMO_STUDENTS:
            if email not in users.ids_by_email:
                main.sign_up(name, email, list(offers), list(needs))


# shows a message on the next refresh of the page
def notify(message):
    st.session_state["notice"] = message
    st.rerun()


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
            if st.form_submit_button("Create my account", type="primary"):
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
            if st.form_submit_button("Log in", type="primary"):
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


# ---------- page: Feed ----------
# refreshes every 5 seconds, so posts and sign-ups by other students appear without reloading
@st.fragment(run_every=5)
def feed_page(me):
    st.header("Feed")
    my_needs = users.profiles[me]["needs"]

    st.subheader("Opportunities")
    if not opportunities:
        st.info("No opportunities posted yet. Post the first one from the Add page.")
    for opportunity_id, post in reversed(list(opportunities.items())):
        with st.container(border=True):
            st.markdown(f"**{post['title']}**")
            st.caption(f"{post['category']} · posted by {name_of(post['poster'])}")
            if post["poster"] == me:
                st.write(post["details"])
                st.caption("Your post. You earned 2 credits for posting it.")
            elif (me, opportunity_id) in main.wallet.unlocked:
                st.write(post["details"])
                if opportunity_id in main.wallet.usage_rewarded:
                    st.caption("Unlocked. The poster has been rewarded for this opportunity.")
                elif st.button("I used this opportunity", key="used-" + opportunity_id):
                    with lock:
                        main.wallet.confirm_usage(me, opportunity_id)
                    notify(f"Thanks. {name_of(post['poster'])} earned 8 credits.")
            else:
                st.caption("Details are hidden until you unlock.")
                if st.button(f"Unlock for {main.wallet.unlock_opportunity_credits} credits",
                             key="unlock-" + opportunity_id):
                    try:
                        with lock:
                            main.wallet.unlock(me, opportunity_id)
                        notify("Unlocked. The details are now visible in your feed.")
                    except ValueError as error:
                        st.error(str(error))

    st.subheader("Skills on offer")
    choice = st.selectbox("Show", ["everything", "only what I need"] + CATEGORIES,
                          label_visibility="collapsed")
    shown = 0
    for category in sorted(users.offers_by_category):
        if choice == "only what I need" and category not in my_needs:
            continue
        if choice in CATEGORIES and category != choice:
            continue
        others = [s for s in users.who_offers(category) if s != me]
        if not others:
            continue
        shown += 1
        with st.container(border=True):
            label = f"**{category}**" + ("  ·  you need this" if category in my_needs else "")
            st.markdown(label)
            st.write(", ".join(name_of(s) for s in others))
    if shown == 0:
        st.info("Nothing to show yet. Skills appear here as other students sign up.")
    st.caption("To trade for a skill, open Matches.")


# ---------- page: Matches ----------
@st.fragment(run_every=5)
def matches_page(me):
    st.header("Matches")
    ranked = main.matches_for(me)  # matching.py finds them, priority.py ranks them
    if not ranked:
        st.info("No matches yet. They appear here as soon as another student offers "
                "what you need and needs what you offer.")
    for number, match in enumerate(ranked, start=1):
        kind = "Direct swap" if len(match) == 2 else f"{len(match)}-way exchange"
        with st.container(border=True):
            st.markdown(f"**Option {number}: {kind}**")
            for line in matching.describe_match(users.profiles, match):
                st.write("- " + line)
            st.caption(f"Each student pays {COST} credits for the help they receive "
                       f"and earns {COST} for the help they give.")
            if st.button("Propose this exchange", key="propose-" + "-".join(match)):
                try:
                    exchange_id = propose(match)
                    notify(f"Exchange {exchange_id} proposed. Credits are reserved until "
                           "everyone confirms.")
                except ValueError as error:
                    st.error(str(error))

    st.subheader("My exchanges")
    mine = {eid: e for eid, e in exchanges.items() if me in e["match"]}
    if not mine:
        st.caption("You have no exchanges yet.")
    for exchange_id, exchange in reversed(list(mine.items())):
        status = status_of(exchange)
        with st.container(border=True):
            st.markdown(f"**{exchange_id}: {status}**")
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


# ---------- page: Add ----------
def add_page(me):
    st.header("Add")

    with st.form("add_offer", clear_on_submit=True):
        st.markdown("**A skill you can offer**")
        category = st.selectbox("Skill", CATEGORIES, key="offer_category")
        if st.form_submit_button("Add to my offers"):
            with lock:
                result = users.add_offer(me, category)
            notify(result)

    with st.form("add_need", clear_on_submit=True):
        st.markdown("**Something you need**")
        category = st.selectbox("Need", CATEGORIES, key="need_category")
        if st.form_submit_button("Add to my needs"):
            notify(add_need(me, category))

    with st.form("add_opportunity", clear_on_submit=True):
        st.markdown("**Post an opportunity**")
        st.caption("For example a referral, an internship lead or an event. You earn 2 credits "
                   "for posting, and 8 more when someone uses it.")
        title = st.text_input("Title", max_chars=60)
        category = st.selectbox("Category", CATEGORIES, key="opportunity_category")
        details = st.text_area("Details (only shown to students who unlock it)", max_chars=400)
        if st.form_submit_button("Post", type="primary"):
            if not title.strip() or not details.strip():
                st.error("Please fill in the title and the details.")
            else:
                post_opportunity(me, title.strip(), category, details.strip())
                notify("Posted. You earned 2 credits. It is now in everyone's feed.")


# ---------- page: Wallet ----------
@st.fragment(run_every=5)
def wallet_page(me):
    st.header("Wallet")
    balance_box, reserved_box = st.columns(2)
    balance_box.metric("Credits available", main.wallet.balance(me))
    reserved_box.metric("Credits reserved", main.wallet.reserved_balance(me))
    st.caption("Reserved credits are held for an exchange until both sides confirm. "
               "They come back to you if it is cancelled.")
    st.subheader("History")
    history = main.wallet.get_history(me)
    for entry in reversed(history):  # newest first
        sign = "+" if entry["amount"] > 0 else ""
        with st.container(border=True):
            left, right = st.columns([3, 1])
            left.write(entry["description"])
            left.caption(f"Balance after: {entry['balance']}")
            right.markdown(f"**{sign}{entry['amount']}**")


# ---------- page: Profile ----------
def profile_page(me):
    profile = users.get_profile(me)
    st.header(profile["name"])
    st.caption(f"{profile['email']} · student ID {me}")
    st.markdown("**You offer**")
    st.write(", ".join(profile["offers"]))
    st.markdown("**You need**")
    st.write(", ".join(profile["needs"]) or "Nothing yet. Add a need from the Add page.")
    st.divider()
    st.caption(f"{len(users.profiles)} students are registered.")
    if st.button("Add 4 example students"):
        load_demo_students()
        st.rerun()
    if st.button("Log out"):
        del st.session_state["student_id"]
        st.rerun()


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
    # the menu at the top works like the tab bar of a phone app
    page = st.radio("Menu", PAGES, horizontal=True, label_visibility="collapsed")
    if "notice" in st.session_state:
        st.success(st.session_state.pop("notice"))
    if page == PAGES[0]:
        feed_page(me)
    elif page == PAGES[1]:
        matches_page(me)
    elif page == PAGES[2]:
        add_page(me)
    elif page == PAGES[3]:
        wallet_page(me)
    else:
        profile_page(me)
