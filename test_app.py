import unittest
from urllib.parse import parse_qs, urlparse

import app


class HealthChatTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def ask(self, message):
        return self.client.post("/chat", json={"message": message})

    def test_english_greetings_and_how_are_you(self):
        reply = self.ask("How areu?").get_json()["reply"]
        self.assertIn("Victoria AI", reply)
        self.assertIn("How are you?", reply)

        expected = {
            "Hi": "Heyyy! How are you doing?",
            "Hello": "Hellooo! Nice to see you!",
            "Hey": "Hey! What's up?",
            "Good morning": "Good morning, sunshine! ☀️",
            "How are you?": "I'm good, thank you! How about you?",
        }
        for prompt, reply in expected.items():
            with self.subTest(prompt=prompt):
                self.assertEqual(self.ask(prompt).get_json()["reply"], reply)

    def test_offline_conversation_categories(self):
        examples = {
            "I'm tired": "Sounds like you need some rest.",
            "I'm sad": "Oh no. Do you want to talk about it?",
            "What's your name?": "I'm Victoria! What's yours?",
            "I love you": "Awww, that's so sweet! ❤️",
            "Tell me a joke": "Why was the computer cold? Because it left its Windows open!",
            "What makes people happy?": "I think it's the little things: love, friendship, and feeling understood.",
            "I failed": "Failure doesn't mean you're finished. It means you have something new to learn.",
            "Really?": "Yes! What do you think?",
            "Bye": "Byeee! Take care!",
        }
        for prompt, reply in examples.items():
            with self.subTest(prompt=prompt):
                response = self.ask(prompt).get_json()
                self.assertEqual(response["reply"], reply)
                self.assertNotIn("search_url", response)

    def test_every_offline_conversation_entry_works_without_search(self):
        for prompt, expected_reply in app.OFFLINE_CONVERSATION.items():
            with self.subTest(prompt=prompt):
                response = self.ask(prompt).get_json()
                self.assertEqual(response["reply"], expected_reply)
                self.assertNotIn("search_url", response)

    def test_offline_menstrual_health_answers_and_safety_guidance(self):
        examples = {
            "What is a period?": "sheds its lining",
            "When do I ovulate?": "12 to 16 days",
            "Can I get pregnant during my period?": "pregnancy is possible",
            "How often should I change a tampon?": "4 to 8 hours",
            "Can I wash inside my vagina?": "Avoid douching",
            "My period is extremely heavy. Is that normal?": "seek urgent medical assessment",
            "I have a fever and period pain.": "Seek prompt medical assessment",
        }
        for prompt, expected in examples.items():
            with self.subTest(prompt=prompt):
                response = self.ask(prompt).get_json()
                self.assertIn(expected, response["reply"])
                self.assertNotIn("search_url", response)

    def test_every_offline_menstrual_health_entry_works_without_search(self):
        for prompt, expected_reply in app.OFFLINE_PERIOD_HEALTH.items():
            with self.subTest(prompt=prompt):
                response = self.ask(prompt).get_json()
                self.assertEqual(response["reply"], expected_reply)
                self.assertNotIn("search_url", response)

    def test_user_can_say_they_are_good_in_english_or_spanish(self):
        english = self.ask("I am perfect").get_json()["reply"]
        spanish = self.ask("Estoy bien").get_json()["reply"]
        self.assertIn("great to hear", english)
        self.assertIn("Me alegra", spanish)

    def test_spanish_greeting_and_period_answer(self):
        greeting = self.ask("¿Hola, cómo estás?").get_json()["reply"]
        self.assertIn("Soy Victoria AI", greeting)

        period = self.ask("¿Cuándo empieza el día 1 del ciclo?").get_json()
        self.assertIn("primer día de sangrado", period["reply"])
        self.assertTrue(period["search_url"].startswith("https://www.google.com/search?"))

    def test_pad_guidance_is_informational_and_has_search_link(self):
        data = self.ask("How do I use pads during my period?").get_json()
        self.assertIn("underwear", data["reply"])
        self.assertIn("not the toilet", data["reply"])
        self.assertIn("search_url", data)

    def test_tampon_guidance_includes_time_and_safety_limit(self):
        data = self.ask("How do I use tampons safely?").get_json()
        self.assertIn("4 to 8 hours", data["reply"])
        self.assertIn("more than 8 hours", data["reply"])
        self.assertIn("search_url", data)
        query = parse_qs(urlparse(data["search_url"]).query)["q"][0]
        self.assertIn("site:fda.gov", query)

        spanish = self.ask("¿Cómo uso tampones de forma segura?").get_json()
        self.assertIn("4 a 8 horas", spanish["reply"])

    def test_period_color_and_cycle_counting(self):
        color = self.ask("Is period blood color good or bad?").get_json()
        self.assertIn("red", color["reply"])
        self.assertIn("pink or brown", color["reply"])
        self.assertIn("color alone", color["reply"])

        cycle = self.ask("How do I count my menstrual cycle?").get_json()["reply"]
        self.assertIn("Day 1 is the first day", cycle)
        self.assertIn("April 1 to April 29", cycle)

    def test_tampon_symptoms_get_urgent_guidance(self):
        data = self.ask("I have a fever and rash after using a tampon").get_json()
        self.assertIn("seek urgent medical care", data["reply"])
        self.assertNotIn("search_url", data)

    def test_non_health_question_is_out_of_scope(self):
        data = self.ask("How do I fix a Python import?").get_json()
        self.assertNotIn("search_url", data)
        self.assertIn("women's and girls' health", data["reply"])

    def test_general_health_question_returns_google_sources(self):
        response = self.ask("What are common symptoms of PCOS?")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        parsed_url = urlparse(data["search_url"])
        query = parse_qs(parsed_url.query)["q"][0]
        self.assertEqual(parsed_url.netloc, "www.google.com")
        self.assertIn("site:womenshealth.gov", query)
        self.assertIn("site:nhs.uk", query)

    def test_chat_page_explains_language_and_health_scope(self):
        response = self.client.get("/")
        page = response.get_data(as_text=True)
        response.close()
        self.assertIn("English / Español", page)
        self.assertIn("Health information is general", page)

    def test_static_offline_answers_are_served_for_github_pages(self):
        response = self.client.get("/offline_answers.json")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        response.close()
        self.assertEqual(data["conversation"], app.OFFLINE_CONVERSATION)
        self.assertEqual(data["periodHealth"], app.OFFLINE_PERIOD_HEALTH)
        self.assertEqual(data["sourceSites"], list(app.SOURCE_SITES))

    def test_chat_endpoint_validates_message(self):
        self.assertEqual(self.client.post("/chat", json={}).status_code, 400)
        self.assertEqual(
            self.client.post("/chat", json={"message": "x" * 501}).status_code,
            400,
        )


if __name__ == "__main__":
    unittest.main()
