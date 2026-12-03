import unittest

from bastion_problem_analysis import (
    analyze_problem,
    validate_problem_analysis,
)


class TestComputerPerformanceAnalysis(unittest.TestCase):

    def test_slow_business_computer_gets_performance_analysis(self):
        result = analyze_problem(
            "A small business computer is running slowly."
        )
        self.assertIn("performance", result["summary"].lower())
        self.assertEqual(len(result["alternatives"]), 3)
        self.assertTrue(result["follow_up_questions"])

    def test_performance_alternatives_are_valid(self):
        result = analyze_problem("My laptop is very slow and keeps freezing.")
        self.assertIs(validate_problem_analysis(result), result)

    def test_high_cpu_problem_is_recognized(self):
        result = analyze_problem("My PC has unusually high CPU usage.")
        self.assertIn("resource", result["summary"].lower())

    def test_startup_problem_still_works(self):
        result = analyze_problem("My computer is stuck on the booting logo.")
        self.assertIn("startup", result["summary"].lower())

    def test_security_problem_still_works(self):
        result = analyze_problem("I think my computer has malware.")
        self.assertIn("security", result["summary"].lower())

    def test_empty_problem_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_problem("")


if __name__ == "__main__":
    unittest.main()


class TestBusinessAndMathematicsAnalysis(unittest.TestCase):

    def test_business_sales_problem_gets_specific_analysis(self):
        result = analyze_problem(
            "Sales have declined for three months in my small business."
        )
        self.assertIn("sales-performance", result["summary"])
        self.assertEqual(len(result["alternatives"]), 3)

    def test_mathematics_business_calculation(self):
        result = analyze_problem(
            "Calculate: a business purchases 120 products at 3500 naira "
            "each and sells each product at 4800 naira. Calculate total "
            "cost, total revenue and gross profit."
        )
        summary = result["summary"]
        self.assertIn("420,000", summary)
        self.assertIn("576,000", summary)
        self.assertIn("156,000", summary)
        self.assertEqual(len(result["alternatives"]), 3)
