# matching module: finds which students can help each other
# input: a dictionary of student profiles, the same structure as profiles in users.py
#   e.g. {"S001": {"name": "Ana", "offers": ["python"], "needs": ["cv review"]}}
# output: a list of matches, each match is a list of student IDs, e.g. ["S001", "S002"]
#   this is the format that priority.py ranks


# builds a dictionary: category -> list of student IDs offering it
# works like offers_by_category in users.py
def build_category_index(students):
    offers_by_category = {}
    for student_id, profile in students.items():
        for category in profile["offers"]:
            if category not in offers_by_category:
                offers_by_category[category] = []
            offers_by_category[category].append(student_id)
    return offers_by_category


# builds a directed graph as an adjacency list (dictionary of lists)
# an arrow from A to B means A offers something B needs
def build_graph(students):
    offers_by_category = build_category_index(students)
    graph = {student_id: [] for student_id in students}
    for receiver, profile in students.items():
        for need in profile["needs"]:
            # only students offering this category are checked, not every student
            for provider in offers_by_category.get(need, []):
                # a student cannot help themselves, and each link is stored once
                if provider != receiver and receiver not in graph[provider]:
                    graph[provider].append(receiver)
    return graph


# finds pairs of students who help each other (A -> B and B -> A)
def find_direct_matches(graph):
    matches = []
    for a in graph:
        for b in graph[a]:
            # a < b means each pair is only recorded once
            if a < b and a in graph[b]:
                matches.append([a, b])
    return matches


# recursive depth-first search that follows the arrows from start
# when it gets back to start, the path is a cycle
def dfs_cycles(graph, start, current, path, cycles, max_size):
    for neighbour in graph[current]:
        # back at the start with at least 3 students: a cycle (2 students = a direct match)
        if neighbour == start and len(path) >= 3:
            # copy the path, because path keeps changing while we backtrack
            cycles.append(list(path))
        # only move to students with a higher ID than start, so each cycle is found once
        elif neighbour > start and neighbour not in path and len(path) < max_size:
            path.append(neighbour)
            dfs_cycles(graph, start, neighbour, path, cycles, max_size)
            # step back to try the other links
            path.pop()


# finds every cycle of 3 up to max_size students (4, as decided in Memo 1)
def find_cycles(graph, max_size=4):
    cycles = []
    for start in graph:
        dfs_cycles(graph, start, start, [start], cycles, max_size)
    return cycles


# keeps only the cycles that include the student making the request
def find_cycles_for_student(graph, student_id, max_size=4):
    return [cycle for cycle in find_cycles(graph, max_size) if student_id in cycle]


# combines direct matches and cycles into one list
# if student_id is given, only that student's matches are returned
def find_all_matches(students, student_id=None, max_size=4):
    graph = build_graph(students)
    matches = []
    matches.extend(find_direct_matches(graph))
    matches.extend(find_cycles(graph, max_size))
    if student_id is not None:
        matches = [match for match in matches if student_id in match]
    return matches


# turns a match into readable text, e.g. "Ana gives python to Carla"
def describe_match(students, match):
    lines = []
    for i in range(len(match)):
        giver = match[i]
        receiver = match[(i + 1) % len(match)]  # the last student gives to the first
        # what the giver offers that the receiver needs
        for category in students[giver]["offers"]:
            if category in students[receiver]["needs"]:
                lines.append(f"{students[giver]['name']} gives {category} "
                             f"to {students[receiver]['name']}")
                break
    return lines


# testing
if __name__ == "__main__":
    students = {
        # 3-way cycle from Memo 2: Ana -> Carla -> Ben -> Ana
        "S001": {"name": "Ana", "offers": ["python"], "needs": ["cv review"]},
        "S002": {"name": "Ben", "offers": ["cv review"], "needs": ["spanish"]},
        "S003": {"name": "Carla", "offers": ["spanish"], "needs": ["python"]},
        # direct match: Dan and Eva help each other
        "S004": {"name": "Dan", "offers": ["maths"], "needs": ["french"]},
        "S005": {"name": "Eva", "offers": ["french"], "needs": ["maths"]},
        # 4-way cycle: Finn -> Gia -> Hugo -> Iris -> Finn
        "S006": {"name": "Finn", "offers": ["design"], "needs": ["marketing"]},
        "S007": {"name": "Gia", "offers": ["excel"], "needs": ["design"]},
        "S008": {"name": "Hugo", "offers": ["guitar"], "needs": ["excel"]},
        "S009": {"name": "Iris", "offers": ["marketing"], "needs": ["guitar"]},
        # needs what they offer: must not match themselves
        "S010": {"name": "Jon", "offers": ["chess"], "needs": ["chess"]},
        # needs something nobody offers: no matches
        "S011": {"name": "Kim", "offers": ["drawing"], "needs": ["piano"]},
    }
    graph = build_graph(students)

    # test 1: exactly one direct match
    assert find_direct_matches(graph) == [["S004", "S005"]]
    # test 2: the 3-way and the 4-way cycle are both found
    cycles = find_cycles(graph)
    assert ["S001", "S003", "S002"] in cycles
    assert ["S006", "S007", "S008", "S009"] in cycles
    # test 3: no cycle is found twice
    assert len(cycles) == 2
    # test 4: a student is never matched with themselves
    assert graph["S010"] == []
    # test 5: a student whose need nobody offers gets no matches
    assert find_all_matches(students, "S011") == []
    # test 6: with a limit of 3, the 4-way cycle is not found
    assert find_cycles(graph, max_size=3) == [["S001", "S003", "S002"]]
    # test 7: only the requesting student's cycles are returned
    assert find_cycles_for_student(graph, "S001") == [["S001", "S003", "S002"]]
    # test 8: empty input gives an empty list
    assert find_all_matches({}) == []
    print("All 8 tests passed")

    print("\nAll matches:", find_all_matches(students))
    print("\nAna's match:")
    for line in describe_match(students, ["S001", "S003", "S002"]):
        print(" ", line)
