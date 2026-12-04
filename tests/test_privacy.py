import unittest
from jarvis.cloud_ai import CloudBrain

class PrivacyGuardTests(unittest.TestCase):
    def test_aadhaar_question_is_rejected_before_network_client_check(self):
        brain = CloudBrain(lambda _message: None)
        with self.assertRaisesRegex(ValueError, "not sent to cloud AI"):
            brain.ask("Tell me my Aadhaar number")

    def test_aadhaar_digits_are_rejected_before_network_client_check(self):
        brain = CloudBrain(lambda _message: None)
        with self.assertRaisesRegex(ValueError, "not sent to cloud AI"):
            brain.ask("1234 5678 9012")

    def test_pan_record_request_is_rejected_before_network_client_check(self):
        brain = CloudBrain(lambda _message: None)
        with self.assertRaisesRegex(ValueError, "not sent to cloud AI"):
            brain.ask("Find my PAN card number in my documents")

    def test_roll_number_request_is_rejected_before_network_client_check(self):
        brain = CloudBrain(lambda _message: None)
        with self.assertRaisesRegex(ValueError, "not sent to cloud AI"):
            brain.ask("Tell me my roll number from my marksheet")

if __name__ == "__main__":
    unittest.main()
