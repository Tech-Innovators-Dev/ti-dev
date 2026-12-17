# Chat with data

Platform-neutral core. Load the adapter for your platform from `adapters/` first. People ask about their data in plain words, inside an app they already use, and get answers limited to what they may see.

## How it works

- **The app is the connector.** A custom-built app the company already uses is one connector that serves as data source, user list and UI. Any custom app connects the same way.
- **Permissions stay in the app.** The app holds the user list and data permissions. The Hub queries data through the app's API as the signed-in person (`auth.mode: perUser`), so the API filters results by that person's settings.
- **Embeddable widget.** A chat widget sits in the app; each conversation is a thread into a data environment.
- **Calculations stay in the data models.** The company's data transformation project (for example dbt) calculates metrics up front, and its column names and descriptions are the context for writing and explaining queries. The AI layer reads modelled data; it does not recompute business metrics from raw tables.
- **Connector instructions.** The connector carries its own custom instructions on top of the Hub's defaults.

## Answering a question

1. The widget sends the question with the signed-in person's identity.
2. The Hub builds the session's tools from what that person may reach in the app.
3. An agent on the mid tier writes a query against the modelled data, using the model descriptions as context.
4. The app's API runs it as that person and returns only rows they may see.
5. The answer cites the model and the filter it used, and offers the query behind "Show me more first".

## Open question

How the app passes the signed-in person's identity to the Hub for each conversation: a signed token from the app's own sign-in, or token exchange through the company's identity provider.

## Drafts (ideas, not decided)

- **Insights in dollars.** Scheduled insights sent into tools people already use, each stating what it is worth, for example "conversion 5% below average costs about $75,000 a year".
- **A chat bot for data.** The same flow from a team chat channel, with the shared-channel rule: a result fetched with one person's access posts to a channel only when every member could see it.
