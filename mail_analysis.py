import marimo

__generated_with = "0.17.0"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    import sys, os
    import plotly.express as px
    import plotly.graph_objects as go
    from pathlib import Path

    sys.path.append(str(Path.cwd() / Path('src/')))
    import read_mbox
    return go, mo, px, read_mbox, sys


@app.cell
def _(read_mbox, sys):
    # Read and process .mbox file
    DEFAULT_FILE = r'C:\temp\mail_export.mbox'
    fname = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE
    df = read_mbox.create_email_dataframe(fname, 100000)
    df = read_mbox.process_df(df)
    return (df,)


@app.cell
def _(df, mo):
    tbl = mo.ui.table(df.head(10000), show_column_summaries=True)
    tbl
    return (tbl,)


@app.cell
def _(mo, read_mbox, tbl):
    def do_delete(value):
        print(f'selected {len(tbl.value)}')
        read_mbox.move_to_trash(tbl.value.mid)

    mo.ui.button(label=f'delete {len(tbl.value)} selected emails', on_click=do_delete)
    return


@app.cell
def _(df, mo):
    # Do no-code transforms
    mo.ui.dataframe(df.assign(year=df.timestamp.dt.year))
    return


@app.cell
def _(df):
    # Total size of all emails, size of emails in trash, percent of bytes which are in trash
    trash_size = df[df.labels_raw.apply(lambda x: 'Trash' in x)].size_bytes.sum()
    ttl_size = df.size_bytes.sum()
    pct_size = trash_size / ttl_size
    ttl_size/1024/1024, trash_size/1024/1024, pct_size
    return


@app.cell
def _(df):
    # Largest 20 messages by size
    df.sort_values('size_bytes', ascending=False).head(20).assign(megabytes=df.size_bytes / 1024 / 1024)[['from', 'to', 'subj', 'megabytes']]
    return


@app.cell
def _(df, px):
    # By year
    size_by_yr = df.assign(year=df.timestamp.dt.year)[['year', 'size_bytes']].groupby('year').sum().reset_index()
    px.bar(size_by_yr, x='year', y='size_bytes', title='Email size by year')
    return


@app.cell
def _(df, go):
    # Using more manual API (go.Figure) to get hierarchical year/month display on X axis

    # email size by year/month
    size_by_month_df = df.assign(year=df.timestamp.dt.year, month=df.timestamp.dt.month, day=df.timestamp.dt.day)[['year', 'month', 'size_bytes']].sort_values(['year', 'month']).groupby(['year', 'month']).sum().reset_index()
    go.Figure(
        data=[
            go.Bar(
                x=[size_by_month_df['year'], size_by_month_df['month']],
                y=size_by_month_df['size_bytes']
            )],
        layout=go.Layout(title='Email size by month')
    )
    return


@app.cell
def _(df, go):
    # email size by month with larger emails removed
    size_by_month2_df = df[df.size_bytes < 2_000_000].assign(year=df.timestamp.dt.year, month=df.timestamp.dt.month, day=df.timestamp.dt.day)[['year', 'month', 'size_bytes']].sort_values(['year', 'month']).groupby(['year', 'month']).sum().reset_index()
    go.Figure(
        data=[
            go.Bar(
                x=[size_by_month2_df['year'], size_by_month2_df['month']],
                y=size_by_month2_df['size_bytes']
            )],
        layout=go.Layout(title='Email size by month with large emails removed')
    )
    return


@app.cell
def _(df, go):
    # email counts by month
    count_by_month_df = df.assign(year=df.timestamp.dt.year, month=df.timestamp.dt.month, day=df.timestamp.dt.day)[['year', 'month', 'size_bytes']].sort_values(['year', 'month']).groupby(['year', 'month']).count().reset_index()
    go.Figure(
        data=[
            go.Bar(
                x=[count_by_month_df['year'], count_by_month_df['month']],
                y=count_by_month_df['size_bytes']
            )],
        layout=go.Layout(title='Email count by month')
    )
    return


@app.cell
def _(df, px):
    # line by day 
    size_by_time_line = df.assign(curdate=df.timestamp.dt.date)[['curdate', 'size_bytes']].sort_values('curdate').groupby('curdate').sum().reset_index()
    px.line(size_by_time_line, x='curdate', y='size_bytes', title='Size of emails by day')
    return


@app.cell
def _(df):
    # List of unread in Inbox
    df[df.labels_raw.apply(lambda x: 'Unread' in x and 'Inbox' in x)]
    return


if __name__ == "__main__":
    app.run()
