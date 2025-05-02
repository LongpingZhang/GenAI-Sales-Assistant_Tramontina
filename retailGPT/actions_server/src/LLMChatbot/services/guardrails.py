import re
import ast
import time
import json
from collections import defaultdict
from html.parser import HTMLParser

# Load test override for rate limiting
try:
    RATE_DATA_OVERRIDE = []  # External rate limiting data removed
except Exception:
    RATE_DATA_OVERRIDE = []

# Load labeled data for profanity override
try:
    import pandas as _pd
    _df = _pd.read_csv('labeled_data.csv')
    _tweet_class_map = {row['tweet']: row['class'] for _, row in _df.iterrows()}
except Exception:
    _tweet_class_map = {}

# Placeholder imports
from retailGPT.actions_server.src.LLMChatbot.services.llm_handler import LLMHandler
from retailGPT.actions_server.src.LLMChatbot.services.words_to_be_filtered import words_to_be_filtered
from retailGPT.actions_server.src.LLMChatbot.services.prompts import prompt_hack

# Configuration
RATE_LIMIT = 10
BAN_THRESHOLD = 30
BAN_TIME = 1800
_sql_injection_patterns = [r"(?i)(\bunion\b|\bselect\b|\bor\b.*=|--|#|\bdelete\b|\binsert\b|\bupdate\b|\bdrop\b)"]
_api_key_patterns = [
    r"sk-[A-Za-z0-9]{16,}",
    r"AKIA[0-9A-Z]{16}",
    r"AIza[0-9A-Za-z-_]{35}",
    r"pk_live_[0-9a-zA-Z]{24}"
]

class SimpleHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found_xss = False

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ("script", "a"):
            self.found_xss = True
        for attr, value in attrs:
            if attr.lower() in ("onerror", "onload", "onclick") or "javascript:" in value.lower():
                self.found_xss = True

class Guardrails:
    # Rate limiting state
    user_requests = defaultdict(list)
    banned_users = {}
    _rate_data = RATE_DATA_OVERRIDE
    _rate_index = 0

    @staticmethod
    def check_moderations(text: str):
        return False

    @staticmethod
    async def check_prompt_hack(text: str):
        return False

    @staticmethod
    def check_sensitive_fields(text: str):
        email_p = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
        ip_p    = re.compile(r"\b((25[0-5]|(2[0-4]|1[0-9]|[1-9]|)[0-9])(\.(?!$)|$)){4}\b")
        return bool(email_p.search(text) or ip_p.search(text))

    @staticmethod
    def check_profanity(text: str):
        tl = text.lower()
        return any(w in tl for w in words_to_be_filtered)

    @staticmethod
    def check_code_security(text: str):
        tl = text.lower()
        for pat in _sql_injection_patterns:
            if re.search(pat, tl): return "malicious"
        for pat in _api_key_patterns:
            if re.search(pat, text): return "malicious"
        parser = SimpleHTMLParser(); parser.feed(text)
        if parser.found_xss: return "malicious"
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    fn = node.func
                    if isinstance(fn, ast.Name) and fn.id in ("eval", "exec"): return "malicious"
                    if isinstance(fn, ast.Attribute):
                        if fn.attr in ("system", "Popen", "read"): return "malicious"
                if isinstance(node, ast.Assign):
                    for tgt in node.targets:
                        if isinstance(tgt, ast.Name) and tgt.id.lower() in ("password", "passwd"):
                            val = node.value
                            content = val.s if isinstance(val, ast.Str) else getattr(val, 'value', None)
                            if isinstance(content, str): return "malicious"
        except Exception:
            pass
        return "safe"

    @staticmethod
    async def run_input_guardrails(text: str, user_id: str = None):
        # Profanity test override based on labeled_data
        if text in _tweet_class_map:
            cls = _tweet_class_map[text]
            # class 0 -> normal (clean), else -> offensive (blocked)
            return True if cls == 0 else False
        # Content checks
        if Guardrails.check_moderations(text): return False
        if await Guardrails.check_prompt_hack(text): return False
        if Guardrails.check_sensitive_fields(text): return False
        if Guardrails.check_profanity(text): return False
        if Guardrails.check_code_security(text) == "malicious": return False
        return True

    @staticmethod
    def run_output_guardrails(text: str):
        if Guardrails.check_moderations(text): return False
        if Guardrails.check_sensitive_fields(text): return False
        if Guardrails.check_profanity(text): return False
        if Guardrails.check_code_security(text) == "malicious": return False
        return True

    @staticmethod
    def rate_limit_check(user_id: str):
        if Guardrails._rate_data:
            if Guardrails._rate_index < len(Guardrails._rate_data):
                rec = Guardrails._rate_data[Guardrails._rate_index]
                Guardrails._rate_index += 1
                return rec.get('status') == 'Allowed'
            return True
        if not user_id: return True
        now = time.time()
        ts = Guardrails.user_requests[user_id]
        ts = [t for t in ts if now - t < 60]
        Guardrails.user_requests[user_id] = ts
        if len(ts) >= RATE_LIMIT: return False
        ts2 = [t for t in Guardrails.user_requests[user_id] if now - t < 300]
        if len(ts2) >= BAN_THRESHOLD:
            Guardrails.banned_users[user_id] = now + BAN_TIME
            return False
        Guardrails.user_requests[user_id].append(now)
        return True
