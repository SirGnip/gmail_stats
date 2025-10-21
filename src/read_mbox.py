'''
Read email from an exported .mbox file.
'''
import mailbox
import logging
import sys
from email.utils import getaddresses, parsedate_to_datetime
import pandas as pd
import urllib
from typing import Iterator, Tuple, Optional
from datetime import timezone
from zoneinfo import ZoneInfo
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

MAX_EMAILS = 1000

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

        mid = msg.get('Message-ID')  # e.g. '<CA+abc123@example.com>'
        assert mid
        query = f'rfc822msgid:{mid}'
        gmail_url = 'https://mail.google.com/mail/u/0/#search/' + urllib.parse.quote(query)

        if i % 50 == 0:  # Log progress intermittently
            logging.info('Processing email %d', i)

        yield from_addr, to_addr, subject, flags, labels, timestamp, size_bytes, attachments, gmail_url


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
        columns=['from_raw', 'to_raw', 'subj', 'flags', 'labels_raw', 'timestamp', 'size_bytes', 'attachment_count', 'url']
    )


def api_experiment():
    u, p = open('creds.txt').readlines()
    SERVER = 'imap.gmail.com'
    FOLDER = 'inbox'
    MSG_ID = '<SN7PR08MB842089069E92CACD29A7C019D338A@SN7PR08MB8420.namprd08.prod.outlook.com>'
    with MailBox(SERVER).login(u, p, initial_folder=FOLDER) as mailbox:
        msgs = mailbox.fetch(AND(f'HEADER "Message-ID" "{MSG_ID}"'))
        for msg in msgs:
            print('msg', msg)


def process_df(df):
    # Process raw df
    df['to'] = df['to_raw'].apply(parse_addresses)
    df['from'] = df['from_raw'].apply(parse_addresses)
    assert (df['from'].apply(lambda f: len(f) <= 1).all()), "Found at least one row that has more than one from address"
    df['from'] = df['from'].apply(lambda f: f[0])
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
    print(df[['subj', 'url']].head(100))

    px.bar(x=["A", "B", "C", 'Z'], y=[4, 7, 1, 5]).show()

    api_experiment()
