# Group 7: student opportunity exchange

Algorithms and Data Structures group project.

Students register what they can offer (for example Python tutoring) and what
they need (for example a CV review). The program finds exchanges between them,
including chains of three or four students when two students cannot swap
directly, ranks the exchanges, and moves credits between wallets when an
exchange is confirmed.

## How to run

Python 3 only. No extra libraries are needed.

    python main.py

The last line printed should be `End-to-end test passed`.

In Spyder: open `main.py` and press F5.

As a web app (the prototype):

    pip install streamlit
    streamlit run app.py

Everyone who opens the same link shares the same students and wallet, so two
people can sign up, see each other, propose an exchange and confirm it.

In Google Colab: upload `demo.ipynb` (File > Upload notebook) and run the cells
from top to bottom. The first cell asks for `Group7_code.zip`. The notebook
walks through the whole journey with a short explanation above each step.

Each module also has its own tests. Run any file directly to see them:

    python users.py
    python wallet.py
    python matching.py
    python priority.py

## Files

| File | What it does | Main data structure or algorithm |
|---|---|---|
| `users.py` | Registers students and looks them up | Three dictionaries (hash tables): profiles by ID, IDs by email, students by offer category |
| `wallet.py` | Credits: welcome credits, reserving, confirming, refunding, opportunity unlocks | `Wallet` class with dictionaries for balances and transactions, sets for confirmations, a list for history |
| `matching.py` | Finds direct swaps and exchange cycles | Directed graph as an adjacency list, recursive depth-first search with backtracking, cycles capped at 4 students |
| `priority.py` | Orders matches from best to worst | Priority queue (`heapq`), shorter exchanges first |
| `main.py` | Connects the four modules into one user journey and runs an end-to-end test | Calls the modules above |
| `app.py` | Web prototype: sign up, matches, exchanges, wallet, community | Calls `main.py`, `matching.py`, `users.py`; shared in-memory state |
| `requirements.txt` | The one library the web prototype needs (`streamlit`) | |
| `demo.ipynb` | Step-by-step demo of the journey for Google Colab | Calls the modules above |

## What main.py does

1. Signs up four students (Ana, Ben, Carla, Dan), each with a wallet of 15 credits.
2. Finds Ana's matches: a direct swap with Ben, and a three-way cycle with Carla and Dan.
3. Ranks them, so the direct swap comes first.
4. Runs the best exchange: each student pays 10 credits to the student who helps them.
5. Checks the final balances.

## Team

| Member | Part |
|---|---|
| Sophie | `users.py` |
| Naia | `priority.py` |
| Lisa | `wallet.py` (credit system) |
| Jad | Matching |
| Aleksandre | UX test plan, app structure and design |

## Disclosure of AI assistance

Generative AI (Claude, by Anthropic) was used on the code in this directory:

- `matching.py` and `main.py` were written with AI assistance.
- `priority.py` was repaired with AI assistance (indentation, and its tests
  were changed to use lists of student IDs).
- `users.py`: the tests were moved under `if __name__ == "__main__":` with AI
  assistance, so they do not run when `main.py` imports the file.
- `app.py` (the web prototype) was written with AI assistance.
- `demo.ipynb` was written with AI assistance.
- This README was drafted with AI assistance.

The group has read and run all of the code and can explain every line.

## Known limitations

- Data is kept in memory only and is lost when the program closes.
- The web prototype keeps data in memory, so all students and credits are lost when the app restarts.
- Logging in only asks for an email. There are no passwords.
- The cycle search is capped at 4 students and gets slower as the number of students grows.
- Every exchange costs a fixed 10 credits.
