import subprocess
import re
from datetime import datetime

class MailClient:
    def __init__(self, account_name="iCloud", default_mailbox="INBOX"):
        self.account_name = account_name
        self.default_mailbox = default_mailbox

    def _run_applescript(self, script_content):
        """Runs the provided AppleScript and returns stdout, stderr."""
        process = subprocess.Popen(
            ['osascript', '-e', script_content],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = process.communicate()
        return stdout, stderr, process.returncode

    def fetch_emails(self, mailbox_name=None, limit=10, unread_only=False):
        """
        Fetches up to `limit` emails from the specified mailbox.
        Returns a list of dicts: [{'id': ..., 'subject': ..., 'sender': ..., 'date': ..., 'read': ..., 'body': ...}]
        """
        mb_name = mailbox_name or self.default_mailbox
        
        # Build the query for messages
        filter_clause = "whose read status is false" if unread_only else ""
        
        applescript = f"""
        tell application "Mail"
            set output to ""
            tell account "{self.account_name}" to tell mailbox "{mb_name}"
                set msgList to every message {filter_clause}
                set msgCount to count of msgList
                if msgCount is 0 then
                    return ""
                end if
                
                set maxLimit to {limit}
                if msgCount < maxLimit then
                    set maxLimit to msgCount
                end if
                
                -- Retrieve the most recent messages (end of list is usually most recent, but we will process the first maxLimit)
                -- Alternatively, we slice from the end to get newest first: (msgCount - maxLimit + 1) thru msgCount
                -- Or just process 1 thru maxLimit. Let's slice 1 thru maxLimit first.
                set sliceList to items 1 thru maxLimit of msgList
                
                repeat with msg in sliceList
                    try
                        set msgId to id of msg
                        set msgSubject to subject of msg
                        set msgSender to sender of msg
                        set msgDate to (date received of msg) as string
                        set msgRead to read status of msg
                        
                        set msgContent to content of msg
                        if length of msgContent > 3000 then
                            set msgContent to (characters 1 thru 3000 of msgContent) as string
                        end if
                        
                        set output to output & msgId & "||FIELD||" & msgSubject & "||FIELD||" & msgSender & "||FIELD||" & msgDate & "||FIELD||" & msgRead & "||FIELD||" & msgContent & "||RECORD||"
                    on error err
                        -- Skip individual messages that fail to fetch (e.g. corruption)
                    end try
                end repeat
            end tell
            return output
        end tell
        """
        
        stdout, stderr, code = self._run_applescript(applescript)
        if code != 0:
            raise Exception(f"AppleScript error: {stderr.strip()}")
            
        if not stdout.strip():
            return []
            
        emails = []
        records = stdout.strip().split("||RECORD||")
        for record in records:
            if not record.strip():
                continue
            fields = record.split("||FIELD||")
            if len(fields) >= 6:
                emails.append({
                    "id": fields[0].strip(),
                    "subject": fields[1].strip(),
                    "sender": fields[2].strip(),
                    "date": fields[3].strip(),
                    "read": fields[4].strip().lower() == "true",
                    "body": fields[5].strip()
                })
        return emails

    def set_read_status(self, message_id, is_read, mailbox_name=None):
        """Sets the read status of a message to true or false."""
        mb_name = mailbox_name or self.default_mailbox
        read_val = "true" if is_read else "false"
        
        applescript = f"""
        tell application "Mail"
            tell account "{self.account_name}" to tell mailbox "{mb_name}"
                try
                    set msg to first message whose id is {message_id}
                    set read status of msg to {read_val}
                    return "success"
                on error err
                    return "error: " & err
                end try
            end tell
        end tell
        """
        stdout, stderr, code = self._run_applescript(applescript)
        if code != 0 or "error" in stdout:
            raise Exception(f"Failed to set read status: {stdout.strip() or stderr.strip()}")
        return True

    def set_flagged_status(self, message_id, is_flagged, mailbox_name=None):
        """Flags or unflags a message."""
        mb_name = mailbox_name or self.default_mailbox
        flagged_val = "true" if is_flagged else "false"
        
        applescript = f"""
        tell application "Mail"
            tell account "{self.account_name}" to tell mailbox "{mb_name}"
                try
                    set msg to first message whose id is {message_id}
                    set flagged status of msg to {flagged_val}
                    return "success"
                on error err
                    return "error: " & err
                end try
            end tell
        end tell
        """
        stdout, stderr, code = self._run_applescript(applescript)
        if code != 0 or "error" in stdout:
            raise Exception(f"Failed to set flagged status: {stdout.strip() or stderr.strip()}")
        return True

    def move_message(self, message_id, target_mailbox, source_mailbox=None):
        """Moves a message from source_mailbox to target_mailbox."""
        src_mb = source_mailbox or self.default_mailbox
        
        applescript = f"""
        tell application "Mail"
            tell account "{self.account_name}"
                try
                    set msg to first message of mailbox "{src_mb}" whose id is {message_id}
                    -- Make sure target mailbox exists
                    if not (exists mailbox "{target_mailbox}") then
                        make new mailbox with properties {{name:"{target_mailbox}"}}
                    end if
                    move msg to mailbox "{target_mailbox}"
                    return "success"
                on error err
                    return "error: " & err
                end try
            end tell
        end tell
        """
        stdout, stderr, code = self._run_applescript(applescript)
        if code != 0 or "error" in stdout:
            raise Exception(f"Failed to move message: {stdout.strip() or stderr.strip()}")
        return True
