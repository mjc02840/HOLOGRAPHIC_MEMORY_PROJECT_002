#!/usr/bin/env python3

"""
Analyze persistent problems across all 9 months
Find problems that appear multiple times and track if they were solved
"""

import sqlite3
from datetime import datetime
from collections import defaultdict

DB_PATH = "/var/www/html/we_are_lost_002/conversations_level3.db"

db = sqlite3.connect(DB_PATH)
db.row_factory = sqlite3.Row

# Get all problems
cursor = db.execute("""
    SELECT id, problem_statement, first_mentioned_timestamp,
           resolved_timestamp, status, domains, confidence
    FROM problems
    ORDER BY first_mentioned_timestamp
""")

problems = cursor.fetchall()

print("=" * 100)
print("PERSISTENT PROBLEMS ANALYSIS - 9 MONTHS (May 2025 - Feb 2026)")
print("=" * 100)

# Group by similar problems (first 40 chars as key)
problem_groups = defaultdict(list)

for prob in problems:
    # Use first 40 chars as grouping key
    key = prob['problem_statement'][:40].strip()
    problem_groups[key].append({
        'id': prob['id'],
        'full_text': prob['problem_statement'],
        'date': prob['first_mentioned_timestamp'][:10],
        'status': prob['status'],
        'domains': prob['domains'],
        'resolved_date': prob['resolved_timestamp'][:10] if prob['resolved_timestamp'] else 'NEVER',
        'confidence': prob['confidence']
    })

# Find duplicates (problems appearing 2+ times)
persistent = {k: v for k, v in problem_groups.items() if len(v) > 1}

print(f"\nTotal unique problems: {len(problem_groups)}")
print(f"Persistent problems (2+ occurrences): {len(persistent)}\n")

if persistent:
    print("=" * 100)
    print("PERSISTENT PROBLEMS FOUND")
    print("=" * 100)

    for i, (key, occurrences) in enumerate(sorted(persistent.items(), key=lambda x: len(x[1]), reverse=True), 1):
        print(f"\n[{i}] PROBLEM: {key}...")
        print(f"    Occurrences: {len(occurrences)}")

        # Show each occurrence
        statuses = set()
        dates = []
        for occ in occurrences:
            print(f"      • {occ['date']} | Status: {occ['status']:10} | {occ['full_text'][:60]}...")
            statuses.add(occ['status'])
            dates.append(occ['date'])

        # Analyze resolution
        all_open = all(o['status'] == 'open' for o in occurrences)
        all_resolved = all(o['status'] == 'resolved' for o in occurrences)
        mixed = not all_open and not all_resolved

        if all_open:
            print(f"    ⚠️ STATUS: STILL OPEN - Never resolved across {len(occurrences)} occurrences")
            print(f"    Timeline: {min(dates)} to {max(dates)} ({(datetime.fromisoformat(max(dates)) - datetime.fromisoformat(min(dates))).days} days)")
        elif all_resolved:
            last_resolved = max(o['resolved_date'] for o in occurrences if o['resolved_date'] != 'NEVER')
            print(f"    ✅ STATUS: RESOLVED - All occurrences resolved by {last_resolved}")
        else:
            open_count = sum(1 for o in occurrences if o['status'] == 'open')
            resolved_count = sum(1 for o in occurrences if o['status'] == 'resolved')
            print(f"    ⚠️ STATUS: MIXED - {resolved_count} resolved, {open_count} still open")

        # Show domain affected
        domains_involved = set()
        for occ in occurrences:
            if occ['domains']:
                domains_involved.update(occ['domains'].split(','))
        if domains_involved:
            print(f"    Domains affected: {', '.join(sorted(domains_involved))}")

else:
    print("\n❌ No duplicate problems found (all problems unique)")

# Additional analysis: Most problematic domains
print("\n" + "=" * 100)
print("PROBLEMS BY DOMAIN (showing most affected)")
print("=" * 100)

domain_problem_count = defaultdict(int)
domain_critical_count = defaultdict(int)
domain_open_count = defaultdict(int)

for prob in problems:
    if prob['domains']:
        for domain in prob['domains'].split(','):
            domain_problem_count[domain] += 1
            if 'critical' in prob['problem_statement'].lower() or prob['confidence'] > 0.7:
                domain_critical_count[domain] += 1
            if prob['status'] == 'open':
                domain_open_count[domain] += 1

print("\nDomain Problem Summary:")
for domain, count in sorted(domain_problem_count.items(), key=lambda x: x[1], reverse=True)[:15]:
    critical = domain_critical_count.get(domain, 0)
    open_cnt = domain_open_count.get(domain, 0)
    print(f"  {domain:20} {count:4} problems | {critical:3} critical | {open_cnt:3} still open")

# Most stubborn problems (open longest)
print("\n" + "=" * 100)
print("MOST STUBBORN PROBLEMS (Open the longest)")
print("=" * 100)

open_problems = [p for p in problems if p['status'] == 'open']
open_problems_sorted = sorted(open_problems, key=lambda x: x['first_mentioned_timestamp'])

for i, prob in enumerate(open_problems_sorted[:15], 1):
    days_open = (datetime.fromisoformat("2026-02-23") - datetime.fromisoformat(prob['first_mentioned_timestamp'][:10])).days
    print(f"\n[{i}] Open for {days_open} days ({prob['first_mentioned_timestamp'][:10]} → Feb 23)")
    print(f"    Problem: {prob['problem_statement'][:70]}...")
    print(f"    Domains: {prob['domains']}")

print("\n" + "=" * 100)
db.close()
