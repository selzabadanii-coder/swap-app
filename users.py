# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 18:34:20 2026

@author: selza
"""

# create your 3 dictionaries
# stotres studens profiles using their student id
profiles = {}
#stores students according to th category they offer
offers_by_category = {}
#stores university emails and their students id
ids_by_email = {}

#checks that email is from uni
def register(name, email, offers, needs):
    if not email.endswith("@student.ie.edu"):
        raise ValueError("Invalid University Email.")

#check that the email has not already been registered
    if email in ids_by_email:
        raise ValueError("Email already registered.")

#check that the student offers at least one service
    if not offers:
        raise ValueError("You must offer at least one opportunity or skill.")

    # create a unique student ID ex: S001 (always has S and 3 digit number)
    student_id = f"S{len(profiles) + 1:03d}"

    # store the student info
    profiles[student_id] = {
        "name": name,
        "email": email,
        "offers": offers,
        "needs": needs
    }
    
    ids_by_email[email] = student_id
    

    # incase the category is not in the list
    for category in offers:
        if category not in offers_by_category:
            offers_by_category[category] = []

        offers_by_category[category].append(student_id)
    # Return the new student ID
    return student_id

# checks if a student id exists

def get_profile(student_id):
    if student_id in profiles:
        return profiles[student_id]
    return f"Student ID {student_id} does not exist."

# finds students offering X category (return the category with student list or empty list)
def who_offers(category):
    return offers_by_category.get(category,[])
    

# add an offer. Eveyrtime theres a new category, the profile and the category dictionary must 
# be updated
def add_offer(student_id, category):
    if student_id not in profiles:
        return "Student does not exist"
    if category in profiles[student_id]["offers"]:
        return "Student already offers this category"
    profiles[student_id]["offers"].append(category)
    if category not in offers_by_category:
        offers_by_category[category] = []
        
    offers_by_category[category].append(student_id)
    
    return "Offer added"


# testing: only runs when users.py is run directly, not when main.py imports it
if __name__ == "__main__":
    print("\nTEST: ADD A NEW OFFER")

    # First, register a student
    test_student_id = register(
        "Sophie",
        "sophie@student.ie.edu",
        ["Python", "Maths"],
        ["CV Review"]
    )

    # Now add a new offer
    print(add_offer(test_student_id, "Graphic Design"))

    # Check the updated profile
    print("\nUpdated profile:")
    print(get_profile(test_student_id))

    # Check the category dictionary
    print("\nStudents offering Graphic Design:")
    print(who_offers("Graphic Design"))

    print("\nTEST: INVALID EMAIL")

    try:
        register("John", "john@gmail.com", ["Python"], [])
    except ValueError as error:
        print("Correctly rejected:", error)

    print("\nTEST: DUPLICATE EMAIL")

    try:
        register("Sophie", "sophie@student.ie.edu", ["Maths"], [])
    except ValueError as error:
        print("Correctly rejected:", error)

    print("\nTEST: NO OFFERS")

    try:
        register("Mark", "mark@student.ie.edu", [], ["Python"])
    except ValueError as error:
        print("Correctly rejected:", error)

    print("\nTEST: UNKNOWN STUDENT")

    print(get_profile("S999"))
