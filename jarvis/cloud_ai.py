"""Cloud knowledge assistant. Sends only the user's typed/spoken question, never local files."""
import os
import threading
import re


class CloudBrain:
    def __init__(self, logger):
        self.log = logger
        self._lock = threading.Lock()
        self.previous_response_id = None
        self.client = None
        self.model = os.getenv("OPENAI_MODEL", "gpt-6.1-sol")
        self._load_client()

    def _load_client(self):
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not key:
            return
        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=key)
        except Exception as exc:
            self.log(f"Cloud AI unavailable: {type(exc).__name__}. Install/update the openai package.")

    @property
    def available(self):
        return self.client is not None

    def reload(self):
        self.client = None
        self.previous_response_id = None
        self.model = os.getenv("OPENAI_MODEL", "gpt-6.1-sol")
        self._load_client()

    def ask(self, question):
        # Defence in depth: reject document/personal-record requests and obvious
        # identifiers before constructing any network request.
        q = str(question).casefold()
        sensitive = (
            any(term in q for term in (
                "aadhaar", "aadhar", "आधार", "pan card", "pan number", "पैन कार्ड", "पैन नंबर",
                "my documents", "my files", "local files", "मेरी फाइल", "मेरे डॉक्यूमेंट",
                "my marksheet", "मेरी मार्कशीट", "my date of birth", "my dob", "my roll number",
                "my address", "my phone number", "my mobile number", "my father's name",
                "मेरी जन्मतिथि", "मेरा रोल नंबर", "मेरा पता", "मेरा मोबाइल नंबर"
            ))
            or bool(re.search(r"(?<!\d)(?:\d[ -]?){11}\d(?!\d)", q))
            or bool(re.search(r"\b[A-Z]{5}\d{4}[A-Z]\b", str(question), re.I))
        )
        if sensitive:
            raise ValueError("Privacy guard: this looks like personal-record content. It was not sent to cloud AI. Use a local file search command instead.")
        if not self.available:
            raise RuntimeError("Cloud AI is not configured. Open Settings and add your OpenAI API key.")
        # The model is a knowledge/conversation layer only. It cannot invoke PC actions.
        instructions = (
            "You are JARVIS PRO, a helpful bilingual Hindi-English desktop assistant. "
            "Answer general knowledge, science, technology, maths, reasoning and everyday questions. "
            "Reply in the language the user uses; understand Hindi, English and Hinglish. "
            "Be accurate, explain simply when useful, and admit uncertainty. "
            "You cannot control the computer, open apps, inspect files, send messages or perform actions. "
            "Never claim that you performed a computer action. Do not ask for or request local documents. "
            "Only answer the question. Local files are never attached to this request."
        )
        with self._lock:
            kwargs = {"model": self.model, "instructions": instructions, "input": question}
            if self.previous_response_id:
                kwargs["previous_response_id"] = self.previous_response_id
            response = self.client.responses.create(**kwargs)
            self.previous_response_id = getattr(response, "id", None)
            answer = (getattr(response, "output_text", "") or "").strip()
            if not answer:
                raise RuntimeError("The AI service returned an empty answer.")
            return answer
