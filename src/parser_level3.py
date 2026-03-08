#!/usr/bin/env python3

"""
LEVEL 3 PARSER - Heavy Inference
Parse 44MB conversations.json with maximum intelligence extraction
7,894 messages across 255 conversations (May 2025 - Feb 2026)

Usage: python3 parser_level3.py
"""

import json
import sqlite3
import re
import uuid
from datetime import datetime
from pathlib import Path
from collections import defaultdict

# =============================================================================
# CONFIGURATION
# =============================================================================

SOURCE_JSON = Path.home() / "@@-0228-MASSIVE-CLAUDE-DOWNLOAD-OF-AL-NINE-MONTHS-OF-CONVERSATIIONS/data-2026-02-28-17-43-32-batch-0000/conversations.json"
DB_PATH = Path("/var/www/html/we_are_lost_002/conversations_level3.db")
LOG_FILE = Path("/var/www/html/we_are_lost_002/parse_log.txt")

# Domain keywords for classification
DOMAIN_KEYWORDS = {
    "VPS": ["vps", "virtual private server", "t630", "debian", "linux", "server", "infrastructure"],
    "Security": ["security", "authentication", "auth", "password", "token", "api key", "encryption", "ssl", "tls"],
    "Database": ["database", "sql", "sqlite", "postgres", "mysql", "query", "table", "index", "schema"],
    "API": ["api", "endpoint", "rest", "http", "request", "response", "json", "backend"],
    "Frontend": ["frontend", "ui", "react", "vue", "javascript", "html", "css", "component"],
    "Testing": ["test", "unit test", "integration test", "qa", "bug", "issue", "error"],
    "DevOps": ["deploy", "deployment", "ci/cd", "github", "git", "docker", "container", "kubernetes"],
    "Performance": ["performance", "slow", "optimize", "latency", "cache", "memory", "cpu"],
    "Documentation": ["documentation", "docs", "readme", "guide", "tutorial", "example"],
}

# Message type patterns
MESSAGE_TYPE_PATTERNS = {
    "decision": [r"we (decided|chose|will use|will implement)", r"decision: ", r"we should"],
    "problem": [r"(error|problem|issue|bug|broken|not working|failing)", r"error:", r"exception"],
    "solution": [r"(solution|fix|resolved|fixed|works now)", r"here's how", r"try this"],
    "blocker": [r"(blocked|waiting|depends on|blocked by)", r"can't proceed", r"stuck"],
    "status": [r"(status|update|progress|complete|done)", r"so far"],
    "question": [r"\?$", r"how (do|can|should)", r"what (is|should|can)"],
}

URGENCY_KEYWORDS = {
    "critical": ["critical", "urgent", "broken", "down", "emergency", "asap"],
    "important": ["important", "must", "priority", "should", "need"],
    "routine": ["nice to have", "eventually", "maybe", "consider"],
}

# =============================================================================
# DATABASE SCHEMA
# =============================================================================

DATABASE_SCHEMA = """
-- Conversations
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    uuid TEXT UNIQUE,
    name TEXT,
    summary TEXT,
    created_at DATETIME,
    updated_at DATETIME,
    message_count INTEGER,
    primary_domain TEXT
);

-- Messages with inference
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT,
    timestamp DATETIME,
    sender TEXT,
    raw_text TEXT,
    word_count INTEGER,
    type TEXT,
    urgency TEXT,
    status TEXT,
    domains TEXT,
    confidence REAL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);

-- Extracted decisions
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    message_id TEXT,
    conversation_id TEXT,
    timestamp DATETIME,
    decision_text TEXT,
    rationale TEXT,
    domains TEXT,
    status TEXT,
    confidence REAL,
    FOREIGN KEY (message_id) REFERENCES messages(id),
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);

-- Extracted problems
CREATE TABLE IF NOT EXISTS problems (
    id TEXT PRIMARY KEY,
    conversation_id TEXT,
    first_mentioned_timestamp DATETIME,
    resolved_timestamp DATETIME,
    problem_statement TEXT,
    root_cause TEXT,
    solution TEXT,
    status TEXT,
    domains TEXT,
    confidence REAL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);

-- Extracted blockers
CREATE TABLE IF NOT EXISTS blockers (
    id TEXT PRIMARY KEY,
    message_id TEXT,
    conversation_id TEXT,
    timestamp DATETIME,
    blocker_text TEXT,
    blocking_what TEXT,
    blocked_by_what TEXT,
    status TEXT,
    confidence REAL,
    FOREIGN KEY (message_id) REFERENCES messages(id)
);

-- Full-text search index
CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
    id,
    conversation_id,
    raw_text,
    type,
    domains
);

-- Statistics
CREATE TABLE IF NOT EXISTS parse_stats (
    key TEXT PRIMARY KEY,
    value TEXT,
    timestamp DATETIME
);
"""

# =============================================================================
# INFERENCE ENGINE
# =============================================================================

class InferenceEngine:
    """Extract intelligence from messages"""

    def __init__(self):
        self.decision_count = 0
        self.problem_count = 0
        self.blocker_count = 0

    def classify_message_type(self, text):
        """Determine message type with confidence score"""
        text_lower = text.lower()
        scores = {}

        for msg_type, patterns in MESSAGE_TYPE_PATTERNS.items():
            matches = sum(1 for pattern in patterns if re.search(pattern, text_lower, re.IGNORECASE))
            scores[msg_type] = matches

        if max(scores.values()) == 0:
            return "other", 0.0

        best_type = max(scores, key=scores.get)
        confidence = min(scores[best_type] / 2.0, 1.0)  # Normalize to 0-1
        return best_type, confidence

    def classify_urgency(self, text):
        """Determine message urgency"""
        text_lower = text.lower()

        for urgency_level, keywords in URGENCY_KEYWORDS.items():
            if any(keyword in text_lower for keyword in keywords):
                return urgency_level

        return "routine"

    def detect_domains(self, text):
        """Detect which domains this message touches"""
        text_lower = text.lower()
        detected = []

        for domain, keywords in DOMAIN_KEYWORDS.items():
            if any(keyword in text_lower for keyword in keywords):
                detected.append(domain)

        return detected if detected else ["Other"]

    def extract_decisions(self, text):
        """Extract decision statements"""
        patterns = [
            r"we (decided|chose|will use|will implement|agreed to) ([^\.]+)",
            r"decision: ([^\.]+)",
            r"we should ([^\.]+)",
        ]

        decisions = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    decision_text = match[-1] if match else ""
                else:
                    decision_text = match
                if decision_text:
                    decisions.append(decision_text.strip())

        return decisions

    def extract_problems(self, text):
        """Extract problem statements"""
        patterns = [
            r"(error|problem|issue|bug|broken|not working): ([^\.]+)",
            r"the (error|problem|issue) is ([^\.]+)",
            r"we (found|discovered|identified) ([^\.]+)",
        ]

        problems = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    problem_text = match[-1] if match else ""
                else:
                    problem_text = match
                if problem_text:
                    problems.append(problem_text.strip())

        return problems

    def extract_blockers(self, text):
        """Extract blocker statements"""
        patterns = [
            r"(blocked|waiting|depends on|blocked by): ([^\.]+)",
            r"can't proceed ([^\.]+)",
            r"stuck on ([^\.]+)",
        ]

        blockers = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    blocker_text = match[-1] if match else ""
                else:
                    blocker_text = match
                if blocker_text:
                    blockers.append(blocker_text.strip())

        return blockers

# =============================================================================
# PARSER
# =============================================================================

class Parser:
    """Main parser for Level 3 inference"""

    def __init__(self, json_path, db_path):
        self.json_path = json_path
        self.db_path = db_path
        self.inference = InferenceEngine()
        self.db = None
        self.stats = {
            "conversations_parsed": 0,
            "messages_parsed": 0,
            "decisions_extracted": 0,
            "problems_extracted": 0,
            "blockers_extracted": 0,
            "parse_time_seconds": 0,
        }
        self.log_messages = []

    def log(self, message):
        """Log message with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        self.log_messages.append(log_msg)

    def init_database(self):
        """Create database and schema"""
        self.log(f"📁 Creating database: {self.db_path}")

        if self.db_path.exists():
            self.db_path.unlink()

        self.db = sqlite3.connect(self.db_path)
        self.db.executescript(DATABASE_SCHEMA)
        self.db.commit()

        self.log("✅ Database initialized")

    def parse_conversations(self):
        """Parse all conversations from JSON"""
        self.log(f"📖 Loading JSON: {self.json_path}")

        with open(self.json_path, 'r') as f:
            conversations = json.load(f)

        self.log(f"📊 Found {len(conversations)} conversations, {sum(len(c['chat_messages']) for c in conversations)} total messages")

        for conv_idx, conversation in enumerate(conversations):
            self.parse_conversation(conversation, conv_idx + 1, len(conversations))

        self.db.commit()
        self.log(f"✅ Parsed {self.stats['conversations_parsed']} conversations, {self.stats['messages_parsed']} messages")

    def parse_conversation(self, conv, current, total):
        """Parse single conversation with all its messages"""
        conv_id = conv['uuid']
        conv_name = conv['name']
        message_count = len(conv['chat_messages'])

        # Insert conversation
        self.db.execute("""
            INSERT INTO conversations (id, uuid, name, summary, created_at, updated_at, message_count)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            conv_id,
            conv_id,
            conv_name,
            conv.get('summary', ''),
            conv['created_at'],
            conv['updated_at'],
            message_count
        ))

        # Parse all messages in conversation
        for msg in conv['chat_messages']:
            self.parse_message(msg, conv_id)

        self.stats['conversations_parsed'] += 1

        if current % 50 == 0:
            self.log(f"  Progress: {current}/{total} conversations...")

    def parse_message(self, msg, conv_id):
        """Parse single message with inference"""
        msg_id = msg['uuid']
        timestamp = msg['created_at']
        sender = msg['sender']
        raw_text = msg['text']
        word_count = len(raw_text.split())

        # Inference
        msg_type, type_confidence = self.inference.classify_message_type(raw_text)
        urgency = self.inference.classify_urgency(raw_text)
        domains = self.inference.detect_domains(raw_text)

        # Insert message
        self.db.execute("""
            INSERT INTO messages (
                id, conversation_id, timestamp, sender, raw_text, word_count,
                type, urgency, domains, confidence
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            msg_id, conv_id, timestamp, sender, raw_text, word_count,
            msg_type, urgency, ",".join(domains), type_confidence
        ))

        # Extract decisions
        decisions = self.inference.extract_decisions(raw_text)
        for decision_text in decisions:
            decision_id = str(uuid.uuid4())
            self.db.execute("""
                INSERT INTO decisions (
                    id, message_id, conversation_id, timestamp, decision_text,
                    domains, status, confidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                decision_id, msg_id, conv_id, timestamp, decision_text,
                ",".join(domains), "active", type_confidence
            ))
            self.stats['decisions_extracted'] += 1

        # Extract problems
        problems = self.inference.extract_problems(raw_text)
        for problem_text in problems:
            problem_id = str(uuid.uuid4())
            self.db.execute("""
                INSERT INTO problems (
                    id, conversation_id, first_mentioned_timestamp, problem_statement,
                    domains, status, confidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                problem_id, conv_id, timestamp, problem_text,
                ",".join(domains), "open", type_confidence
            ))
            self.stats['problems_extracted'] += 1

        # Extract blockers
        blockers = self.inference.extract_blockers(raw_text)
        for blocker_text in blockers:
            blocker_id = str(uuid.uuid4())
            self.db.execute("""
                INSERT INTO blockers (
                    id, message_id, conversation_id, timestamp, blocker_text,
                    status, confidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                blocker_id, msg_id, conv_id, timestamp, blocker_text,
                "open", type_confidence
            ))
            self.stats['blockers_extracted'] += 1

        self.stats['messages_parsed'] += 1

    def run(self):
        """Execute parser"""
        start_time = datetime.now()

        self.log("=" * 70)
        self.log("LEVEL 3 PARSER - Heavy Inference")
        self.log("=" * 70)

        try:
            self.init_database()
            self.parse_conversations()

            # Store stats
            end_time = datetime.now()
            elapsed = (end_time - start_time).total_seconds()
            self.stats['parse_time_seconds'] = elapsed

            for key, value in self.stats.items():
                self.db.execute(
                    "INSERT INTO parse_stats (key, value, timestamp) VALUES (?, ?, ?)",
                    (key, str(value), datetime.now().isoformat())
                )

            self.db.commit()
            self.db.close()

            # Print summary
            self.log("")
            self.log("=" * 70)
            self.log("PARSE COMPLETE")
            self.log("=" * 70)
            for key, value in self.stats.items():
                self.log(f"{key}: {value}")
            self.log(f"Elapsed time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
            self.log(f"Database: {self.db_path}")
            self.log("=" * 70)

            # Save log
            with open(LOG_FILE, 'w') as f:
                f.write("\n".join(self.log_messages))

            self.log(f"Log saved: {LOG_FILE}")

            return True

        except Exception as e:
            self.log(f"❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    parser = Parser(SOURCE_JSON, DB_PATH)
    success = parser.run()
    exit(0 if success else 1)
