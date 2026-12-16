import heapq


# orders matches best to worst with a priority queue
# shorter exchange cycles get higher priority
def rank_matches(matches):
    priority_queue = []
    # add each match to the priority queue
    for position, match in enumerate(matches): # enumerate gives each match's position in the OG list
        # fewer students means higher priority
        number_of_students = len(match)
        heapq.heappush(priority_queue, (number_of_students, position, match))

    ranked_matches = []
    # remove matches in priority order
    while priority_queue:
        priority, position, match = heapq.heappop(priority_queue)
        ranked_matches.append(match)
    return ranked_matches


# testing algorithm
# each match is a list of student IDs, the format matching.py produces
if __name__ == "__main__":
    matches = [
        ["S001", "S002", "S003", "S004"],
        ["S001", "S002"],
        ["S001", "S002", "S003"],
        ["S005", "S006"],
    ]
    ranked = rank_matches(matches)
    print("Matches ranked from best to worst:")
    for match in ranked:
        print(match, "-", len(match), "students")
    # test 1: shorter matches come first
    assert [len(match) for match in ranked] == [2, 2, 3, 4]
    # test 2: matches of the same size keep their original order
    assert ranked[0] == ["S001", "S002"] and ranked[1] == ["S005", "S006"]
    # test 3: an empty list gives an empty list
    assert rank_matches([]) == []
    # test 4: a single match is returned unchanged
    assert rank_matches([["S001", "S002"]]) == [["S001", "S002"]]
    # test 5: the original list is not changed
    assert matches[0] == ["S001", "S002", "S003", "S004"]
    print("All 5 tests passed")
