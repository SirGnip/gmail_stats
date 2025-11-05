'''
Read email from an exported .mbox file.
'''
import mailbox
import logging
import sys
from email.utils import getaddresses, parsedate_to_datetime
import pandas as pd
import urllib
from pathlib import Path
from typing import Iterator, Tuple, Optional
from datetime import timezone
from zoneinfo import ZoneInfo
import imap_tools
from imap_tools import MailBox  # https://github.com/ikvk/imap_tools
from imap_tools import A, AND, OR, NOT
import plotly.io as pio
import plotly.express as px

pio.renderers.default = 'browser'

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO
)

# MAX_EMAILS = 1_000_000
MAX_EMAILS = 1_000
MAIL_SERVER = 'imap.gmail.com'
MAIL_FOLDER = '[Gmail]/All Mail'

def process_mbox_file(mbox_path: str, max_emails: Optional[int] = None) -> Iterator[Tuple]:
    """Generator function that processes an mbox file and yields email data.

    Yields:
        Tuple containing email data
    """
    logging.info('Opening mbox file: %s', mbox_path)

    mbox = mailbox.mbox(mbox_path, create=False)
    logging.info('Mbox file opened successfully')

    for i, msg in enumerate(mbox):
        if max_emails is not None and i >= max_emails:
            logging.info('Reached maximum number of emails to process: %d', max_emails)
            break

        # Extract message data
        from_addr = msg.get('From', '')
        to_addr = msg.get('To', '')
        subject = msg.get('Subject', '')
        flags = str(msg.get_flags())
        labels = str(msg.get('X-Gmail-Labels', ''))

        # Extract and convert timestamp to UTC
        date_str = msg.get('Date', '')
        timestamp = None
        if date_str:
            try:
                # parsedate_to_datetime returns a datetime with timezone info
                dt = parsedate_to_datetime(date_str)
                # Convert to UTC
                timestamp = dt.astimezone(timezone.utc)
            except (TypeError, ValueError) as e:
                logging.warning('Failed to parse date "%s" for email %d: %s', date_str, i, e)

        size_bytes = len(msg.as_bytes())  # might be a bit slow

        # Count attachments (explicit attachments only)
        attachments = 0
        if msg.is_multipart():
            for part in msg.walk():
                attachments = sum(['attachment' in x for x in part.get('Content-Disposition', '')])

        gmail_url = ''
        mid = msg.get('Message-ID')  # e.g. '<CA+abc123@example.com>'
        if mid:
            query = f'rfc822msgid:{mid}'
            gmail_url = 'https://mail.google.com/mail/u/0/#search/' + urllib.parse.quote(query)

        gm_thrid = msg.get('X-GM-THRID')
        x_message_id = msg.get('X-Message-ID')
        x_campaign_id = msg.get('X-Campaign-ID')
        x_feedback_id = msg.get('X-Feedback-ID')
        feedback_id = msg.get('Feedback-ID')

        if i % 50 == 0:  # Log progress intermittently
            logging.info('Processing email %d', i)

        yield from_addr, to_addr, subject, flags, labels, timestamp, size_bytes, attachments, gmail_url, mid, gm_thrid, x_message_id, x_campaign_id, x_feedback_id, feedback_id

def parse_addresses(addresses: str) -> list:
    """Parse email addresses from the given string into a list of email addresses.

    Handles formats like:
    - "user@example.com"
    - "Name <user@example.com>"
    - "user@example.com, Name <user2@example.com>"
    """
    if not addresses or not isinstance(addresses, str):
        return []

    # Parse to get just the email addresses
    parsed_addresses = getaddresses([addresses])

    # Extract just the email addresses and filter out empty ones
    return [email.strip() for name, email in parsed_addresses if email.strip()]


def create_email_dataframe(mbox_path: str, max_emails: Optional[int] = None) -> pd.DataFrame:
    """Create a pandas DataFrame from an mbox file.

    Args:
        mbox_path: Path to the mbox file
        max_emails: Maximum number of emails to process
    """
    email_data = process_mbox_file(mbox_path, max_emails)
    return pd.DataFrame(
        email_data,
        columns=['from_raw', 'to_raw', 'subj', 'flags', 'labels_raw', 'timestamp', 'size_bytes', 'attachment_count', 'url', 'mid', 'gm_thrid', 'x_message_id', 'x_campaign_id', 'x_feedback_id', 'feedback_id']
    )


def api_experiment():
    u, p = open('creds.txt').readlines()
    MSG_ID = '<SN7PR08MB842089069E92CACD29A7C019D338A@SN7PR08MB8420.namprd08.prod.outlook.com>'
    with MailBox(MAIL_SERVER).login(u, p, initial_folder=MAIL_FOLDER) as mailbox:
        msgs = mailbox.fetch(AND(f'HEADER "Message-ID" "{MSG_ID}"'))
        for msg in msgs:
            print('msg', msg)


def api_experiment_query(msg_ids):
    if len(msg_ids) > 500:
        raise ValueError('Too many message IDs. Just a temporary limit for testing.')
    print(f'reading {len(msg_ids)} messages')
    u, p = open('creds.txt').readlines()
    with MailBox(MAIL_SERVER).login(u, p, initial_folder=MAIL_FOLDER) as mailbox:
        # imap-tools search criteria docs: https://pypi.org/project/imap-tools/#search-criteria
        msgs = mailbox.fetch(OR(*[f'HEADER "Message-ID" "{msg_id}"' for msg_id in msg_ids]))
        for msg in msgs:
            print('*-' * 40)
            print(f'msg.uid: {msg.uid}')
            print(f'msg.subject: {msg.subject}')
            print(f'msg.from_: {msg.from_}')
            print(f'msg.to: {msg.to}')
            print(f'msg.date: {msg.date}')
            # print(f'msg.date_str: {msg.date_str}')
            # print(f'msg.flags: {msg.flags}')
            print(f'msg.headers.get("message-id"): {msg.headers.get("message-id")}')
            print(f'msg.text: {msg.text[:50]}')

def get_api_uids(msg_ids):
    if len(msg_ids) > 500:
        raise ValueError('Too many message IDs. Just a temporary limit for testing.')
    u, p = open('creds.txt').readlines()
    with MailBox(MAIL_SERVER).login(u, p, initial_folder=MAIL_FOLDER) as mailbox:
        # imap-tools search criteria docs: https://pypi.org/project/imap-tools/#search-criteria
        msgs = mailbox.fetch(OR(*[f'HEADER "Message-ID" "{msg_id}"' for msg_id in msg_ids]))
        uids = [m.uid for m in msgs]
    return uids

def move_to_trash(msg_ids):
    print(msg_ids)
    uids = get_api_uids(msg_ids)
    u, p = open('creds.txt').readlines()
    with MailBox(MAIL_SERVER).login(u, p, initial_folder=MAIL_FOLDER) as mailbox:
        uids = get_api_uids(msg_ids)
        print(uids)
        mailbox.move(uids, '[Gmail]/Trash')  # The Gmail way...
        print(f'Moved {len(uids)} emails to trash')


def process_df(df):
    # Process raw df
    df['to'] = df['to_raw'].apply(parse_addresses)
    df['from'] = df['from_raw'].apply(parse_addresses)
    assert (df['from'].apply(lambda f: len(f) <= 1).all()), "Found at least one row that has more than one from address"
    df['from'] = df['from'].apply(lambda f: '' if len(f) == 0 else f[0])
    df['labels'] = df['labels_raw'].apply(lambda label_str: [x.strip() for x in label_str.split(",")])

    # Convert UTC timestamp to Chicago timezone
    chicago_tz = ZoneInfo('America/Chicago')
    df['timestamp'] = df['timestamp'].apply(
        lambda ts: ts.astimezone(chicago_tz) if ts is not None and not pd.isna(ts) else None
    )

    return df


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python read_mbox.py <MBOX_FILE>")
        sys.exit(1)

    pd.set_option('display.max_rows', 500)
    pd.set_option('display.max_columns', 500)
    pd.set_option('display.width', 500)
    pd.set_option('display.max_colwidth', 500)

    # Create base DataFrame
    df = create_email_dataframe(sys.argv[1], max_emails=MAX_EMAILS)
    # Process dataframe
    df = process_df(df)

    logging.info('Successfully created DataFrame with %d emails', len(df))
    print(df.head())
    print(df[['subj', 'url']].head(10))

    px.bar(x=["A", "B", "C", 'Z'], y=[4, 7, 1, 5]).show()

    api_experiment()
