import unittest

from bastion_natural_language import (
    NaturalLanguageError,
    build_reasoning_prompt,
    validate_natural_language_response,
)


class TestNaturalLanguageContract(unittest.TestCase):

    def valid_response(self):
        return {
            "answer": "Here is a useful answer.",
            "intent": "instructional",
            "steps": ["Follow the first step."],
            "alternatives": [
                {
                    "name": "First approach",
                    "description": "A practical approach."
                }
            ],
            "clarifying_questions": [],
            "limitations": []
        }

    def test_prompt_accepts_unfamiliar_subjects(self):
        prompt = build_reasoning_prompt(
            "How can I learn to ride a bicycle?"
        )
        self.assertIn("Do not depend on predefined keywords", prompt)
        self.assertIn("ride a bicycle", prompt)

    def test_prompt_rejects_empty_request(self):
        with self.assertRaises(NaturalLanguageError):
            build_reasoning_prompt("  ")

    def test_prompt_rejects_oversized_request(self):
        with self.assertRaises(NaturalLanguageError):
            build_reasoning_prompt("x" * 4001)

    def test_valid_response_is_accepted(self):
        result = self.valid_response()
        self.assertIs(
            validate_natural_language_response(result),
            result
        )

    def test_prompt_encourages_understanding_short_everyday_questions(self):
        prompt = build_reasoning_prompt("How to cook pasta?")
        self.assertIn("short, informal", prompt)
        self.assertIn("Do not demand extra", prompt)
        self.assertIn("beginner-friendly", prompt)

    def test_malformed_optional_questions_do_not_destroy_answer(self):
        result = self.valid_response()
        result["clarifying_questions"] = [
            "Would you like another example?",
            {"question": "Invalid format"},
            "",
            123,
        ]

        validated = validate_natural_language_response(result)

        self.assertEqual(
            validated["clarifying_questions"],
            ["Would you like another example?"]
        )
        self.assertEqual(validated["answer"], "Here is a useful answer.")

    def test_malformed_optional_limitations_are_discarded(self):
        result = self.valid_response()
        result["limitations"] = [
            "Results may vary.",
            {"detail": "Invalid format"},
        ]

        validated = validate_natural_language_response(result)

        self.assertEqual(validated["limitations"], ["Results may vary."])

    def test_non_list_optional_sections_become_empty_lists(self):
        result = self.valid_response()
        result["clarifying_questions"] = "Not a valid list"
        result["limitations"] = None

        validated = validate_natural_language_response(result)

        self.assertEqual(validated["clarifying_questions"], [])
        self.assertEqual(validated["limitations"], [])

    def test_unknown_intent_is_rejected(self):
        result = self.valid_response()
        result["intent"] = "execute_everything"

        with self.assertRaises(NaturalLanguageError):
            validate_natural_language_response(result)

    def test_extra_fields_are_rejected(self):
        result = self.valid_response()
        result["execution_authorized"] = True

        with self.assertRaises(NaturalLanguageError):
            validate_natural_language_response(result)

    def test_invalid_alternative_is_rejected(self):
        result = self.valid_response()
        result["alternatives"] = [{"name": "Incomplete"}]

        with self.assertRaises(NaturalLanguageError):
            validate_natural_language_response(result)

    def test_invalid_answer_is_rejected(self):
        result = self.valid_response()
        result["answer"] = ""

        with self.assertRaises(NaturalLanguageError):
            validate_natural_language_response(result)


if __name__ == "__main__":
    unittest.main()
