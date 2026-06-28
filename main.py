import os
import sys
import json
import argparse
from mail_client import MailClient
from classifier import EmailClassifier

def load_config(config_path="config.json"):
    if not os.path.exists(config_path):
        print(f"Error: Config file not found at {config_path}. Creating a default one.")
        default_config = {
            "ollama": {
                "host": "http://localhost:11434",
                "model": "qwen2.5:7b",
                "temperature": 0.1
            },
            "mail": {
                "account": "iCloud",
                "mailbox": "INBOX",
                "limit": 10,
                "unread_only": False
            },
            "rules": {
                "Important": {"action": "keep", "flag": False},
                "Newsletter/Promotion": {"action": "archive", "mark_as_read": true},
                "Receipt/Transaction": {"action": "keep", "mark_as_read": false},
                "Spam/Junk": {"action": "junk", "mark_as_read": true},
                "Update/Notification": {"action": "archive", "mark_as_read": true}
            },
            "dry_run": True
        }
        with open(config_path, 'w') as f:
            json.dump(default_config, f, indent=2)
        return default_config

    with open(config_path, 'r') as f:
        return json.load(f)

def run():
    parser = argparse.ArgumentParser(description="Apple Mail AI Organizer using local Ollama model.")
    parser.add_argument("--config", default="config.json", help="Path to config.json")
    parser.add_argument("--dry-run", action="store_true", help="Log actions without modifying Apple Mail")
    parser.add_argument("--active", action="store_true", help="Execute moves and modifications in Apple Mail")
    parser.add_argument("--limit", type=int, help="Number of emails to fetch and process")
    parser.add_argument("--unread-only", action="store_true", help="Process only unread messages")
    parser.add_argument("--model", type=str, help="Ollama model name (override config)")
    args = parser.parse_args()

    # Load configuration
    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"Error loading config: {e}")
        sys.exit(1)

    # Determine runtime options (CLI args override config file)
    dry_run = config.get("dry_run", True)
    if args.dry_run:
        dry_run = True
    elif args.active:
        dry_run = False

    mail_cfg = config.get("mail", {})
    account = mail_cfg.get("account", "iCloud")
    mailbox = mail_cfg.get("mailbox", "INBOX")
    limit = args.limit if args.limit is not None else mail_cfg.get("limit", 10)
    unread_only = args.unread_only if args.unread_only else mail_cfg.get("unread_only", False)

    ollama_cfg = config.get("ollama", {})
    ollama_host = ollama_cfg.get("host", "http://localhost:11434")
    model = args.model if args.model else ollama_cfg.get("model", "qwen2.5:7b")
    temperature = ollama_cfg.get("temperature", 0.1)

    rules = config.get("rules", {})

    print("=" * 60)
    print(" Apple Mail AI Organizer Configuration ")
    print("=" * 60)
    print(f"Account:      {account}")
    print(f"Mailbox:      {mailbox}")
    print(f"Scan Limit:   {limit}")
    print(f"Unread Only:  {unread_only}")
    print(f"Ollama Model: {model} ({ollama_host})")
    print(f"Mode:         {'[DRY RUN - No changes will be saved]' if dry_run else '[ACTIVE - Modifications will be applied]'}")
    print("=" * 60)

    # Initialize clients
    print("Connecting to Apple Mail...")
    try:
        mail_client = MailClient(account_name=account, default_mailbox=mailbox)
    except Exception as e:
        print(f"Error initializing Apple Mail connection: {e}")
        sys.exit(1)

    print("Initializing Ollama Classifier...")
    classifier = EmailClassifier(
        host=ollama_host,
        model=model,
        temperature=temperature,
        categories=list(rules.keys())
    )

    # Fetch emails
    print("Fetching emails...")
    try:
        emails = mail_client.fetch_emails(mailbox_name=mailbox, limit=limit, unread_only=unread_only)
    except Exception as e:
        print(f"Error fetching emails: {e}")
        sys.exit(1)

    if not emails:
        print("No emails found matching the criteria.")
        return

    print(f"Found {len(emails)} email(s) to process.\n")

    summary = {
        "processed": 0,
        "categories": {cat: 0 for cat in rules.keys()},
        "actions_taken": []
    }

    # Process each email
    for idx, email in enumerate(emails, 1):
        print("-" * 50)
        print(f"[{idx}/{len(emails)}] Subject: {email['subject']}")
        print(f"From:    {email['sender']}")
        print(f"Date:    {email['date']}")
        
        # Run classification
        print("Classifying...")
        res = classifier.classify(email)
        category = res.get("category", "Update/Notification")
        confidence = res.get("confidence", 0.0)
        reasoning = res.get("reasoning", "No explanation provided.")

        print(f"AI Result:  [{category}] (Confidence: {confidence:.2f})")
        print(f"Reasoning:  {reasoning}")

        summary["processed"] += 1
        if category in summary["categories"]:
            summary["categories"][category] += 1
        else:
            summary["categories"][category] = 1

        # Apply rules if defined
        rule = rules.get(category)
        if not rule:
            print("No rule defined for this category. Skipping action.")
            continue

        # Check action
        action_type = rule.get("action", "keep")
        mark_read = rule.get("mark_as_read", False)
        flag = rule.get("flag", False)

        # Apply mark as read if requested and currently unread
        if mark_read and not email["read"]:
            if dry_run:
                print(f" -> [DRY RUN] Would mark message {email['id']} as READ")
                summary["actions_taken"].append(f"Mark read: {email['id']}")
            else:
                try:
                    mail_client.set_read_status(email["id"], True, mailbox_name=mailbox)
                    print(f" -> Marked as READ")
                    summary["actions_taken"].append(f"Mark read: {email['id']}")
                except Exception as e:
                    print(f" -> Failed to mark as read: {e}")

        # Apply flag
        if flag:
            if dry_run:
                print(f" -> [DRY RUN] Would FLAG message {email['id']}")
                summary["actions_taken"].append(f"Flagged: {email['id']}")
            else:
                try:
                    mail_client.set_flagged_status(email["id"], True, mailbox_name=mailbox)
                    print(f" -> Flagged")
                    summary["actions_taken"].append(f"Flagged: {email['id']}")
                except Exception as e:
                    print(f" -> Failed to flag: {e}")

        # Execute folder moves
        if action_type == "keep":
            print(" -> Kept in inbox")
        else:
            target_mb = None
            if action_type == "archive":
                target_mb = "Archive"
            elif action_type == "junk":
                target_mb = "Junk"
            else:
                target_mb = action_type # Use custom mailbox name directly

            if target_mb:
                if dry_run:
                    print(f" -> [DRY RUN] Would MOVE message {email['id']} to mailbox '{target_mb}'")
                    summary["actions_taken"].append(f"Moved to {target_mb}: {email['id']}")
                else:
                    try:
                        mail_client.move_message(email["id"], target_mb, source_mailbox=mailbox)
                        print(f" -> Moved to '{target_mb}'")
                        summary["actions_taken"].append(f"Moved to {target_mb}: {email['id']}")
                    except Exception as e:
                        print(f" -> Failed to move message: {e}")

    # Print summary report
    print("\n" + "=" * 60)
    print(" Execution Summary ")
    print("=" * 60)
    print(f"Total Emails Processed: {summary['processed']}")
    print("Category Breakdown:")
    for cat, count in summary["categories"].items():
        print(f" - {cat}: {count}")
    print(f"Total Actions Simulated/Taken: {len(summary['actions_taken'])}")
    print("=" * 60)

if __name__ == "__main__":
    run()
