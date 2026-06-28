from mail_client import MailClient

def test():
    print("Initializing MailClient for account 'iCloud', mailbox 'INBOX'...")
    client = MailClient(account_name="iCloud", default_mailbox="INBOX")
    
    print("Fetching last 3 emails...")
    try:
        emails = client.fetch_emails(limit=3, unread_only=False)
        print(f"Success! Fetched {len(emails)} emails.")
        for idx, email in enumerate(emails, 1):
            print(f"\nEmail #{idx}:")
            print(f"  ID:      {email['id']}")
            print(f"  Subject: {email['subject']}")
            print(f"  Sender:  {email['sender']}")
            print(f"  Date:    {email['date']}")
            print(f"  Read:    {email['read']}")
            print(f"  Body (first 100 chars): {repr(email['body'][:100])}")
    except Exception as e:
        print(f"Error occurred: {e}")

if __name__ == "__main__":
    test()
