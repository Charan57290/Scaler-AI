import sys
import os
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from evaluator import Evaluator

class TestEvaluator(unittest.TestCase):
    def test_metrics_calculation(self):
        # Dummy ground truth
        gt = {
            "EMAIL": ["test@example.com", "missed@example.com"],
            "COMPANY": ["Found Company Limited", "Missed Company Limited"]
        }
        
        evaluator = Evaluator(gt)
        
        # Inject fake metric counts to test the calculation logic
        evaluator.metrics["EMAIL"]["TP"] = 1
        evaluator.metrics["EMAIL"]["FP"] = 2
        evaluator.metrics["EMAIL"]["FN"] = 1
        
        evaluator.metrics["COMPANY"]["TP"] = 0
        evaluator.metrics["COMPANY"]["FP"] = 0
        evaluator.metrics["COMPANY"]["FN"] = 2
        
        # Test zero-division handling
        evaluator.metrics["PHONE"]["TP"] = 0
        evaluator.metrics["PHONE"]["FP"] = 0
        evaluator.metrics["PHONE"]["FN"] = 0
        
        results = evaluator.calculate_precision_recall()
        
        # Check EMAIL metrics
        self.assertEqual(results["EMAIL"]["Precision"], round(1 / 3, 4))
        self.assertEqual(results["EMAIL"]["Recall"], round(1 / 2, 4))
        
        # Check COMPANY metrics
        self.assertEqual(results["COMPANY"]["Precision"], 0.0)
        self.assertEqual(results["COMPANY"]["Recall"], 0.0)
        
        # Check ZERO DIVISION / Empty
        self.assertEqual(results["PHONE"]["Precision"], 0.0)
        self.assertEqual(results["PHONE"]["Recall"], 0.0)
        
        # Check overall
        # Total TP = 1, Total FP = 2, Total FN = 3
        # Overall Precision = 1 / 3
        # Overall Recall = 1 / 4
        self.assertEqual(results["OVERALL"]["Precision"], round(1 / 3, 4))
        self.assertEqual(results["OVERALL"]["Recall"], round(1 / 4, 4))

if __name__ == '__main__':
    unittest.main()
