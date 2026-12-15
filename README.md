# What's Next

Reads your Slack, meeting notes and calendar and tells you the one thing to do next.

<p align="center">
  <a href="https://studio.imbue.com/open?kind=app&amp;git_url=https://github.com/jean-imbue/whats-next-app"><img alt="Open in Imbue Studio" height="64" src="https://img.shields.io/badge/Open%20in%20Imbue%20Studio-D8D1C0?style=for-the-badge"></a>
</p>

Or paste this into a workspace's chat:

    /install-app https://github.com/jean-imbue/whats-next-app

## Why

Asks arrive in Slack threads, DMs, meeting action items and docs, and it is easy to lose track of who is waiting on you. What's Next reads them all, drops what is already handled, and puts the single most useful thing at the top.

## How to use it

Open the app. Each time you open it (at most once an hour) it checks your sources again and updates the list:

- **The next thing** sits at the top, with up to five more under **Up next** and the rest below.
- Every to-do links back to where it came from (the Slack message, the Fellow meeting, the doc), and you can see the raw record it was built from.
- **Done** checks it off. A to-do that says "weekly" comes back the next week.
- **Break down** splits a to-do into small steps.
- **Ask for help** opens a chat already briefed on that to-do and its sources; clicking it again brings the same chat back.
- Add a to-do yourself, or a reminder in plain words ("remind me Friday to send the deck", "when Sam replies, follow up on the budget"), and paste links into it.

Before a Slack to-do is shown, the app reads the whole thread and your own recent messages and takes it off if you or someone else already handled it.

## What it needs

It runs only inside an Imbue Studio workspace: it uses the workspace's window and chat services.

- **Slack** (read): your messages, mentions and DMs from the last two weeks, and the threads behind them.
- **Google Calendar** (read events): the next three days, to judge timing. Meetings never become to-dos.
- **Google Drive** (read): the Google Docs you opened or edited in the last two weeks.
- **Notion** (read): recent meeting notes and pages linked from Slack or Fellow.
- **Fellow** (custom connection with a Fellow API key): your open action items and their meeting notes.
- **An AI model**: it uses your workspace's Claude sign-in to plan the list, double-check Slack, and break to-dos down. No API key is needed.

Any source you do not connect is skipped; the app says which one it could not reach.

### Set up for your organization

This version is set up for one company's Slack and Fellow:

- `SLACK_WORKSPACE_URL` and `FELLOW_BASE` at the top of `src/next_thing/fetch.py` name the Slack workspace and the Fellow instance. Change both to yours.
- The planning prompts in `src/next_thing/plan.py` use teammates' first names in their examples. Swap them for names from your team if you like; they only shape wording.
- Your first name, which the prompts use, comes from your Fellow profile. Without Fellow the app calls you "the user".

## Ideas for making it yours

- Add a source: Linear or GitHub issues assigned to you, or starred emails.
- Change how it ranks: put deadlines first, or weight one person's asks higher.
- Look back further than two weeks, or check on a schedule instead of when you open it.
- Send the next thing to Slack each morning.
- Group the list by project instead of a single order.

## License

MIT
