from enum import IntEnum


class SecurityQuestion(IntEnum):
    VACATION_PLACE = 0
    GROW_UP_CITY = 1
    BEST_FRIEND = 2


QUESTION = {
    SecurityQuestion.VACATION_PLACE: "Where is your favorite vacation place?",
    SecurityQuestion.GROW_UP_CITY: "What city did you grow up in?",
    SecurityQuestion.BEST_FRIEND: "What is your best friend's name?",
}
