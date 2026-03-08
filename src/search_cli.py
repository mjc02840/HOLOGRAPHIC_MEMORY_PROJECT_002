#!/usr/bin/env python3

"""
SEARCH INTERFACE - Query the parsed conversations
Level 3 Heavy Inference Search

Usage:
    python3 search_cli.py --help
    python3 search_cli.py "search term"
    python3 search_cli.py "vps" --domain VPS
    python3 search_cli.py "error" --type problem
    python3 search_cli.py --decisions
    python3 search_cli.py --problems --critical
"""

import sqlite3
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict

DB_PATH = Path("/var/www/html/we_are_lost_002/conversations_level3.db")

class SearchInterface:
    """Query interface for parsed conversations"""

    def __init__(self):
        self.db = sqlite3.connect(DB_PATH)
        self.db.row_factory = sqlite3.Row
        self.results = []

    def close(self):
        """Close database connection"""
        self.db.close()

    def print_header(self, title):
        """Print formatted header"""
        print("\n" + "=" * 80)
        print(f"  {title}")
        print("=" * 80)

    def print_separator(self):
        """Print separator line"""
        print("-" * 80)

    def print_result(self, title, count, data=None):
        """Print result summary"""
        print(f"\n✓ {title}: {count} results")
        if data:
            for item in data[:5]:  # Show first 5
                if isinstance(item, dict):
                    print(f"  • {item.get('text', item.get('decision_text', item.get('problem_statement', str(item)))[:70])}")
                else:
                    print(f"  • {str(item)[:70]}")
            if count > 5:
                print(f"  ... and {count - 5} more")

    # =========================================================================
    # SEARCH FUNCTIONS
    # =========================================================================

    def search_text(self, query, domain=None, urgency=None, msg_type=None):
        """Full-text search across messages"""
        self.print_header(f"SEARCH: '{query}'")

        sql = "SELECT id, conversation_id, timestamp, sender, raw_text, type, urgency, domains FROM messages WHERE 1=1"
        params = []

        # Text search
        if query:
            sql += " AND raw_text LIKE ?"
            params.append(f"%{query}%")

        # Filter by domain
        if domain:
            sql += " AND domains LIKE ?"
            params.append(f"%{domain}%")

        # Filter by urgency
        if urgency:
            sql += " AND urgency = ?"
            params.append(urgency)

        # Filter by message type
        if msg_type:
            sql += " AND type = ?"
            params.append(msg_type)

        sql += " ORDER BY timestamp DESC LIMIT 100"

        cursor = self.db.execute(sql, params)
        results = cursor.fetchall()

        print(f"\nFound {len(results)} messages:")
        for i, row in enumerate(results[:20], 1):
            print(f"\n[{i}] {row['timestamp'][:10]} | {row['type']:10} | {row['urgency']:10} | {row['sender']:8}")
            print(f"    Conv: {row['conversation_id'][:8]}...")
            print(f"    Text: {row['raw_text'][:70]}...")
            if row['domains']:
                print(f"    Domains: {row['domains']}")
            print(f"    📌 Resume: claude --resume {row['conversation_id']}")

        if len(results) > 20:
            print(f"\n... and {len(results) - 20} more (showing first 20)")

        return results

    def show_decisions(self, domain=None, limit=50):
        """Show all extracted decisions"""
        self.print_header("EXTRACTED DECISIONS")

        sql = """
            SELECT d.id, d.decision_text, d.timestamp, d.domains, d.confidence,
                   d.conversation_id, c.name as conversation_name
            FROM decisions d
            JOIN conversations c ON d.conversation_id = c.id
            WHERE 1=1
        """
        params = []

        if domain:
            sql += " AND d.domains LIKE ?"
            params.append(f"%{domain}%")

        sql += " ORDER BY d.timestamp DESC LIMIT ?"
        params.append(limit)

        cursor = self.db.execute(sql, params)
        results = cursor.fetchall()

        print(f"\nFound {len(results)} decisions:")
        for i, row in enumerate(results, 1):
            print(f"\n[{i}] {row['timestamp'][:10]}")
            print(f"    Decision: {row['decision_text'][:70]}")
            print(f"    Conversation: {row['conversation_name'][:50]}")
            print(f"    Domains: {row['domains']}")
            print(f"    Confidence: {row['confidence']:.1%}")
            print(f"    📌 Resume: claude --resume {row['conversation_id']}")

        return results

    def show_problems(self, domain=None, limit=50, status=None):
        """Show all extracted problems"""
        self.print_header("EXTRACTED PROBLEMS")

        sql = """
            SELECT p.id, p.problem_statement, p.first_mentioned_timestamp,
                   p.solution, p.status, p.domains, p.confidence,
                   p.conversation_id, c.name as conversation_name
            FROM problems p
            JOIN conversations c ON p.conversation_id = c.id
            WHERE 1=1
        """
        params = []

        if domain:
            sql += " AND p.domains LIKE ?"
            params.append(f"%{domain}%")

        if status:
            sql += " AND p.status = ?"
            params.append(status)

        sql += " ORDER BY p.first_mentioned_timestamp DESC LIMIT ?"
        params.append(limit)

        cursor = self.db.execute(sql, params)
        results = cursor.fetchall()

        print(f"\nFound {len(results)} problems:")
        for i, row in enumerate(results, 1):
            print(f"\n[{i}] {row['first_mentioned_timestamp'][:10]} | Status: {row['status']}")
            print(f"    Problem: {row['problem_statement'][:70]}")
            if row['solution']:
                print(f"    Solution: {row['solution'][:70]}")
            print(f"    Conversation: {row['conversation_name'][:50]}")
            print(f"    Domains: {row['domains']}")
            print(f"    📌 Resume: claude --resume {row['conversation_id']}")

        return results

    def show_blockers(self, limit=50):
        """Show all extracted blockers"""
        self.print_header("EXTRACTED BLOCKERS")

        sql = """
            SELECT b.id, b.blocker_text, b.timestamp, b.status,
                   c.name as conversation_name,
                   m.raw_text as context
            FROM blockers b
            JOIN conversations c ON b.conversation_id = c.id
            JOIN messages m ON b.message_id = m.id
            ORDER BY b.timestamp DESC
            LIMIT ?
        """

        cursor = self.db.execute(sql, (limit,))
        results = cursor.fetchall()

        print(f"\nFound {len(results)} blockers:")
        for i, row in enumerate(results, 1):
            print(f"\n[{i}] {row['timestamp'][:10]} | Status: {row['status']}")
            print(f"    Blocker: {row['blocker_text'][:70]}")
            print(f"    Conversation: {row['conversation_name'][:50]}")
            print(f"    Context: {row['context'][:70]}...")

        return results

    def stats_by_domain(self):
        """Show statistics by domain"""
        self.print_header("STATISTICS BY DOMAIN")

        sql = """
            SELECT domains, COUNT(*) as count,
                   SUM(CASE WHEN urgency='critical' THEN 1 ELSE 0 END) as critical_count
            FROM messages
            WHERE domains IS NOT NULL
            GROUP BY domains
            ORDER BY count DESC
            LIMIT 20
        """

        cursor = self.db.execute(sql)
        results = cursor.fetchall()

        print("\nDomain Breakdown:")
        total_messages = 0
        for row in results:
            total_messages += row['count']
            percent = (row['count'] / 7894) * 100
            critical = row['critical_count'] or 0
            print(f"  {row['domains']:30} {row['count']:5} messages ({percent:5.1f}%) | {critical} critical")

        return results

    def stats_by_urgency(self):
        """Show statistics by urgency"""
        self.print_header("STATISTICS BY URGENCY")

        sql = """
            SELECT urgency, COUNT(*) as count,
                   COUNT(DISTINCT conversation_id) as conversations
            FROM messages
            GROUP BY urgency
            ORDER BY count DESC
        """

        cursor = self.db.execute(sql)
        results = cursor.fetchall()

        print("\nUrgency Breakdown:")
        for row in results:
            percent = (row['count'] / 7894) * 100
            print(f"  {row['urgency']:15} {row['count']:5} messages ({percent:5.1f}%) across {row['conversations']} conversations")

        return results

    def stats_by_type(self):
        """Show statistics by message type"""
        self.print_header("STATISTICS BY MESSAGE TYPE")

        sql = """
            SELECT type, COUNT(*) as count,
                   COUNT(DISTINCT conversation_id) as conversations,
                   AVG(confidence) as avg_confidence
            FROM messages
            GROUP BY type
            ORDER BY count DESC
        """

        cursor = self.db.execute(sql)
        results = cursor.fetchall()

        print("\nMessage Type Breakdown:")
        for row in results:
            percent = (row['count'] / 7894) * 100
            print(f"  {row['type']:15} {row['count']:5} messages ({percent:5.1f}%) | confidence: {row['avg_confidence']:.1%}")

        return results

    def timeline_analysis(self, domain=None):
        """Show timeline of decisions/problems over time"""
        self.print_header("TIMELINE ANALYSIS")

        if domain:
            sql = """
                SELECT DATE(timestamp) as date,
                       COUNT(*) as message_count,
                       SUM(CASE WHEN type='decision' THEN 1 ELSE 0 END) as decisions,
                       SUM(CASE WHEN type='problem' THEN 1 ELSE 0 END) as problems,
                       SUM(CASE WHEN urgency='critical' THEN 1 ELSE 0 END) as critical
                FROM messages
                WHERE domains LIKE ?
                GROUP BY DATE(timestamp)
                ORDER BY date
            """
            cursor = self.db.execute(sql, (f"%{domain}%",))
            print(f"\nTimeline for domain: {domain}")
        else:
            sql = """
                SELECT DATE(timestamp) as date,
                       COUNT(*) as message_count,
                       SUM(CASE WHEN type='decision' THEN 1 ELSE 0 END) as decisions,
                       SUM(CASE WHEN type='problem' THEN 1 ELSE 0 END) as problems,
                       SUM(CASE WHEN urgency='critical' THEN 1 ELSE 0 END) as critical
                FROM messages
                GROUP BY DATE(timestamp)
                ORDER BY date
            """
            cursor = self.db.execute(sql)
            print("\nFull Timeline (May 2025 - Feb 2026)")

        results = cursor.fetchall()

        for row in results:
            critical_str = f" [🔴 {row['critical']} CRITICAL]" if row['critical'] > 0 else ""
            print(f"  {row['date']} | {row['message_count']:4} msgs | {row['decisions']:2} decisions | {row['problems']:3} problems{critical_str}")

        return results

    def conversation_summary(self, conv_id):
        """Show detailed summary of single conversation"""
        self.print_header(f"CONVERSATION SUMMARY")

        # Get conversation info
        conv_sql = "SELECT * FROM conversations WHERE id = ?"
        conv = self.db.execute(conv_sql, (conv_id,)).fetchone()

        if not conv:
            print(f"\n❌ Conversation not found: {conv_id}")
            return None

        print(f"\nName: {conv['name']}")
        print(f"Created: {conv['created_at']}")
        print(f"Messages: {conv['message_count']}")
        print(f"Primary Domain: {conv['primary_domain']}")

        # Get messages
        msg_sql = """
            SELECT timestamp, sender, type, urgency, raw_text FROM messages
            WHERE conversation_id = ?
            ORDER BY timestamp
        """
        messages = self.db.execute(msg_sql, (conv_id,)).fetchall()

        print(f"\nMessages ({len(messages)}):")
        for i, msg in enumerate(messages, 1):
            print(f"  [{i}] {msg['timestamp'][:10]} | {msg['sender']:8} | {msg['type']:10} | {msg['raw_text'][:60]}...")

        # Get decisions
        dec_sql = "SELECT decision_text FROM decisions WHERE conversation_id = ?"
        decisions = self.db.execute(dec_sql, (conv_id,)).fetchall()

        if decisions:
            print(f"\nDecisions ({len(decisions)}):")
            for i, dec in enumerate(decisions, 1):
                print(f"  [{i}] {dec['decision_text'][:70]}")

        # Get problems
        prob_sql = "SELECT problem_statement, status FROM problems WHERE conversation_id = ?"
        problems = self.db.execute(prob_sql, (conv_id,)).fetchall()

        if problems:
            print(f"\nProblems ({len(problems)}):")
            for i, prob in enumerate(problems, 1):
                print(f"  [{i}] [{prob['status']}] {prob['problem_statement'][:70]}")

        return conv

    def database_stats(self):
        """Show overall database statistics"""
        self.print_header("DATABASE STATISTICS")

        stats = {
            "Total Conversations": self.db.execute("SELECT COUNT(*) as c FROM conversations").fetchone()['c'],
            "Total Messages": self.db.execute("SELECT COUNT(*) as c FROM messages").fetchone()['c'],
            "Total Decisions": self.db.execute("SELECT COUNT(*) as c FROM decisions").fetchone()['c'],
            "Total Problems": self.db.execute("SELECT COUNT(*) as c FROM problems").fetchone()['c'],
            "Total Blockers": self.db.execute("SELECT COUNT(*) as c FROM blockers").fetchone()['c'],
        }

        print("\nDatabase Contents:")
        for key, value in stats.items():
            print(f"  {key}: {value}")

        # Critical count
        critical = self.db.execute("SELECT COUNT(*) as c FROM messages WHERE urgency='critical'").fetchone()['c']
        print(f"\n  Messages marked CRITICAL: {critical} ({critical/stats['Total Messages']*100:.1f}%)")

        return stats

# =============================================================================
# CLI
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Search interface for parsed conversations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 search_cli.py "vps setup"                      # Search for VPS setup
  python3 search_cli.py "error" --type problem           # Find problem messages
  python3 search_cli.py "security" --domain Security     # Search Security domain
  python3 search_cli.py --decisions                      # Show all decisions
  python3 search_cli.py --problems --critical            # Show critical problems
  python3 search_cli.py --stats                          # Show database statistics
  python3 search_cli.py --timeline --domain VPS          # Timeline for VPS domain
        """
    )

    parser.add_argument("query", nargs="?", help="Search query")
    parser.add_argument("--domain", help="Filter by domain (VPS, Security, Database, API, etc.)")
    parser.add_argument("--type", dest="msg_type", help="Filter by message type (decision, problem, question, etc.)")
    parser.add_argument("--urgency", help="Filter by urgency (critical, important, routine)")
    parser.add_argument("--decisions", action="store_true", help="Show all decisions")
    parser.add_argument("--problems", action="store_true", help="Show all problems")
    parser.add_argument("--blockers", action="store_true", help="Show all blockers")
    parser.add_argument("--critical", action="store_true", help="Filter by critical urgency")
    parser.add_argument("--stats", action="store_true", help="Show database statistics")
    parser.add_argument("--timeline", action="store_true", help="Show timeline analysis")
    parser.add_argument("--conv", help="Show specific conversation summary")
    parser.add_argument("--limit", type=int, default=50, help="Limit results (default: 50)")

    args = parser.parse_args()

    search = SearchInterface()

    try:
        if args.conv:
            search.conversation_summary(args.conv)
        elif args.decisions:
            search.show_decisions(domain=args.domain, limit=args.limit)
        elif args.problems:
            search.show_problems(domain=args.domain, limit=args.limit, status="open" if args.critical else None)
        elif args.blockers:
            search.show_blockers(limit=args.limit)
        elif args.stats:
            search.database_stats()
            print("\n")
            search.stats_by_domain()
            print("\n")
            search.stats_by_urgency()
            print("\n")
            search.stats_by_type()
        elif args.timeline:
            search.timeline_analysis(domain=args.domain)
        elif args.query:
            urgency = "critical" if args.critical else args.urgency
            search.search_text(args.query, domain=args.domain, urgency=urgency, msg_type=args.msg_type)
        else:
            parser.print_help()

    finally:
        search.close()

if __name__ == "__main__":
    main()
