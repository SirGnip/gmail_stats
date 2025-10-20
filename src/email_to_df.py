'''
Main implementation. Sweep an email box and get stats into a dataframe

Manage Google Account -> in search bar type in "App Password" -> select "App Password"
- delete any passwords when not using anymore
Doesn't work anymore? Manage Google Account -> Security -> 2-Step Verification -> App passwords (all the way at bottom) -> Create password

- Bulk fetch works with 23k messages with header only. Didn't try full message.
'''
import time
import pandas as pd
from imap_tools import MailBox  # https://github.com/ikvk/imap_tools

SERVER = 'imap.gmail.com'
FOLDER = 'inbox'
# FOLDER = '[Gmail]/All Mail'
HEADERS_ONLY = False
BULK_DOWNLOAD = True
DF_PATH = 'dataframe.pickle'


def scrape(usr, pw):
    header = ['idx', 'uid', 'date', 'subject', 'from', 'to', 'reply_to', 'body_len', 'size', 'rfc822_size', 'attachment_count']
    rows = []
    with MailBox(SERVER).login(usr, pw, initial_folder=FOLDER) as mailbox:
        msgs = mailbox.fetch(headers_only=HEADERS_ONLY, mark_seen=False, bulk=BULK_DOWNLOAD)
        idx = 0
        for msg in msgs:
            print(idx)
            # If you do headers_only, `msg.size` will be much smaller.
            # print(idx, msg.date, msg.subject, len(msg.text or msg.html), msg.size, msg.size_rfc822, len(msg.attachments))
            rows.append((idx, msg.uid, msg.date, msg.subject, msg.from_, msg.to, msg.reply_to, len(msg.text or msg.html), msg.size, msg.size_rfc822, len(msg.attachments)))
            if idx > 100:
                break
            idx += 1
    print(idx)
    df = pd.DataFrame(rows, columns=header)
    return df


if __name__ == '__main__':
    u, p = open('creds.txt').readlines()
    start = time.time()
    e = None
    try:
        df = scrape(u, p)
        print(f'Writing {len(df)} to {DF_PATH}')
        df.to_pickle(DF_PATH)

        pd.set_option('display.max_rows', 500)
        pd.set_option('display.max_columns', 500)
        pd.set_option('display.width', 300)

        df = pd.read_pickle(DF_PATH)
        print(df.shape)
        df.info()
    except Exception as exc:
        e = exc
        print('error', exc)
    finally:
        end = time.time()
    print('duration', end-start)
    if e is not None:
        raise e

    print(df)