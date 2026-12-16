# main program: connects users.py, matching.py, priority.py and wallet.py
# into one complete user journey
import users
import matching
import priority
from wallet import Wallet

wallet = Wallet()


# starts again with no students and an empty wallet
def reset():
    global wallet
    users.profiles.clear()
    users.offers_by_category.clear()
    users.ids_by_email.clear()
    wallet = Wallet()


# registers the profile in users.py, then opens a wallet with the same student ID
def sign_up(name, email, offers, needs):
    student_id = users.register(name, email, offers, needs)
    wallet.register(student_id)
    return student_id


# finds the student's matches with matching.py and ranks them with priority.py
def matches_for(student_id):
    found = matching.find_all_matches(users.profiles, student_id)
    return priority.rank_matches(found)


# runs an exchange in the wallet: each student pays the student who helps them
# credits are reserved first, then both sides confirm and the wallet transfers them
def run_exchange(match, tag):
    # check every payer first, so a failed exchange never leaves half the credits reserved
    for i in range(len(match)):
        receiver = match[(i + 1) % len(match)]
        if wallet.balance(receiver) < 10:
            raise ValueError(f"{receiver} does not have enough credits for this exchange")
    transaction_ids = []
    for i in range(len(match)):
        giver = match[i]
        receiver = match[(i + 1) % len(match)]
        transaction_id = f"{tag}-{i + 1}"
        wallet.reserve(transaction_id, receiver, giver)
        transaction_ids.append(transaction_id)
    for transaction_id in transaction_ids:
        t = wallet.transactions[transaction_id]
        wallet.confirm(transaction_id, t["payer"])
        wallet.confirm(transaction_id, t["provider"])
    return transaction_ids


# end-to-end test of the whole journey
if __name__ == "__main__":
    reset()
    ana = sign_up("Ana", "ana@student.ie.edu", ["python"], ["cv review"])
    sign_up("Ben", "ben@student.ie.edu", ["cv review"], ["python"])
    sign_up("Carla", "carla@student.ie.edu", ["spanish"], ["python"])
    sign_up("Dan", "dan@student.ie.edu", ["cv review"], ["spanish"])

    ranked = matches_for(ana)
    print("Ana's matches, best first:", ranked)
    assert ranked == [["S001", "S002"], ["S001", "S003", "S004"]]

    best = ranked[0]
    for line in matching.describe_match(users.profiles, best):
        print(" ", line)
    run_exchange(best, "T1")
    print("Balances after the exchange:",
          {sid: wallet.balance(sid) for sid in users.profiles})
    # Ana and Ben each paid 10 and earned 10, so both are back to 15
    assert wallet.balance("S001") == 15 and wallet.balance("S002") == 15
    print("End-to-end test passed")
