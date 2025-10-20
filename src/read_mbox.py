'''
Read email from an exported .mbox file.
'''
import mailbox
import logging
from email.utils import getaddresses
import pandas as pd
from typing import Iterator, Tuple, Optional

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO
)

MBOX_FILE = r'C:\zzz\test2.mbox'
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

        if i % 50 == 0:  # Log progress every 100 emails
            logging.info('Processing email %d', i)

        yield from_addr, to_addr, subject, flags, labels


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
        columns=['from_raw', 'to_raw', 'subj', 'flags', 'labels_raw']
    )


if __name__ == "__main__":
    # Create the base DataFrame
    df = create_email_dataframe(MBOX_FILE, max_emails=MAX_EMAILS)
    
    # Process raw df
    df['to'] = df['to_raw'].apply(parse_addresses)
    df['from'] = df['from_raw'].apply(parse_addresses)
    assert (df['from'].apply(lambda f: len(f) <= 1).all()), "Found at least one row that has more than one from address"
    df['from'] = df['from'].apply(lambda f: f[0])
    df['labels'] = df['labels_raw'].apply(lambda label_str: [x.strip() for x in label_str.split(",")])
    
    logging.info('Successfully created DataFrame with %d emails', len(df))
    print(df.head())
